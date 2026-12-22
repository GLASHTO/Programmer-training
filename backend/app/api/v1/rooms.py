import asyncio
import secrets
import string

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import DB, CurrentUser, user_from_token
from app.api.v1.games import execute
from app.core.database import SessionLocal
from app.models import Room, RoomParticipant, RoomSubmission, RoomTask, Task, User
from app.models.room import RoomStatus
from app.schemas.room import RoomCreate, RoomJoin, RoomState, RoomSubmit, RoomSubmitOut, RoomSummary
from app.services.code_executor import matches
from app.services.room_service import build_state, close_if_expired, current_task, finish, now
from app.services.websocket_manager import manager

router = APIRouter(prefix="/rooms", tags=["Rooms"])

# Без похожих символов: код диктуют вслух и переписывают с доски
CODE_ALPHABET = "".join(c for c in string.ascii_uppercase + string.digits if c not in "O0I1L")
AUTH_TIMEOUT = 10


def _get_room(db: Session, room_id: int, lock: bool = False) -> Room:
    query = db.query(Room).filter(Room.id == room_id)
    if lock:
        query = query.with_for_update().populate_existing()
    room = query.first()
    if not room:
        raise HTTPException(404, "Комната не найдена")
    return room


def _participant(db: Session, room_id: int, user_id: int) -> RoomParticipant | None:
    return db.get(RoomParticipant, (room_id, user_id), populate_existing=True)


def _require_member(db: Session, room: Room, user: User) -> None:
    if room.creator_id != user.id and not _participant(db, room.id, user.id):
        raise HTTPException(403, "Вы не участвуете в этой комнате")


def _require_host(room: Room, user: User) -> None:
    if room.creator_id != user.id:
        raise HTTPException(403, "Это может сделать только организатор")


@router.post("", response_model=RoomState, status_code=status.HTTP_201_CREATED)
def create_room(data: RoomCreate, db: DB, user: CurrentUser):
    if len(set(data.task_ids)) != len(data.task_ids):
        raise HTTPException(400, "Задачи не должны повторяться")
    if db.query(Task).filter(Task.id.in_(data.task_ids)).count() != len(data.task_ids):
        raise HTTPException(400, "Некоторых задач больше нет. Обновите список.")

    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if not db.query(Room.id).filter(Room.code == code).first():
            break

    room = Room(code=code, creator_id=user.id, time_limit_seconds=data.time_limit_seconds)
    room.tasks = [RoomTask(task_id=task_id, order_index=i) for i, task_id in enumerate(data.task_ids)]
    db.add(room)
    db.commit()
    return build_state(db, room, user)


@router.get("", response_model=list[RoomSummary])
def my_rooms(db: DB, user: CurrentUser):
    joined = db.query(RoomParticipant.room_id).filter(RoomParticipant.user_id == user.id)
    rooms = (
        db.query(Room)
        .filter((Room.creator_id == user.id) | Room.id.in_(joined))
        .order_by(Room.id.desc())
        .limit(20)
        .all()
    )
    for room in rooms:
        close_if_expired(db, room)
    return [
        RoomSummary(
            id=room.id,
            code=room.code,
            status=room.status,
            is_host=room.creator_id == user.id,
            tasks_count=len(room.tasks),
            participants_count=len(room.participants),
            created_at=room.created_at,
        )
        for room in rooms
    ]


@router.post("/join", response_model=RoomState)
async def join_room(data: RoomJoin, db: DB, user: CurrentUser):
    room = db.query(Room).filter(Room.code == data.code).first()
    if not room:
        raise HTTPException(404, "Комнаты с таким кодом нет")
    if not _participant(db, room.id, user.id):
        if room.status != RoomStatus.WAITING:
            raise HTTPException(403, "Гонка уже началась, войти нельзя")
        db.add(RoomParticipant(room_id=room.id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:  # двойной клик: участник уже добавлен параллельным запросом
            db.rollback()
        db.refresh(room)
        await manager.broadcast(room.id, "changed")
    return build_state(db, room, user)


@router.get("/{room_id}", response_model=RoomState)
def get_room(room_id: int, db: DB, user: CurrentUser):
    room = _get_room(db, room_id)
    _require_member(db, room, user)
    return build_state(db, room, user)


@router.post("/{room_id}/start", response_model=RoomState)
async def start_room(room_id: int, db: DB, user: CurrentUser):
    room = _get_room(db, room_id, lock=True)
    _require_host(room, user)
    if room.status != RoomStatus.WAITING:
        raise HTTPException(400, "Гонка уже запущена")
    if not room.participants:
        raise HTTPException(400, "Дождитесь хотя бы одного участника")
    room.status = RoomStatus.ACTIVE
    room.started_at = now()
    db.commit()
    await manager.broadcast(room.id, "changed", message="Старт!")
    return build_state(db, room, user)


@router.post("/{room_id}/finish", response_model=RoomState)
async def finish_room(room_id: int, db: DB, user: CurrentUser):
    room = _get_room(db, room_id, lock=True)
    _require_host(room, user)
    if room.status != RoomStatus.FINISHED:
        finish(room)
        db.commit()
        await manager.broadcast(room.id, "changed", message="Организатор завершил гонку")
    return build_state(db, room, user)


def _active_attempt(db: Session, room: Room, user_id: int, task_id: int) -> tuple[RoomParticipant, Task]:
    """Проверяет, что участник прямо сейчас может сдавать именно эту задачу."""
    close_if_expired(db, room)
    participant = _participant(db, room.id, user_id)
    if not participant:
        raise HTTPException(403, "Вы не участвуете в этой гонке")
    if room.status != RoomStatus.ACTIVE:
        raise HTTPException(409, "Гонка сейчас не идёт")
    room_task = current_task(db, participant)
    if not room_task or room_task.task_id != task_id:
        raise HTTPException(409, "Эта задача уже сдана")
    return participant, room_task.task


@router.post("/{room_id}/submit", response_model=RoomSubmitOut)
async def submit(room_id: int, data: RoomSubmit, db: DB, user: CurrentUser):
    user_id, username = user.id, user.username
    _, task = _active_attempt(db, _get_room(db, room_id), user_id, data.task_id)
    expected = task.expected_output
    db.rollback()  # не держим соединение с БД, пока выполняется код

    result = await execute(data.code)
    correct = result.success and matches(result.output, expected)

    # Пока код выполнялся, гонка могла закончиться: перепроверяем под блокировкой комнаты
    room = _get_room(db, room_id, lock=True)
    participant, task = _active_attempt(db, room, user_id, data.task_id)
    db.add(
        RoomSubmission(
            room_id=room_id, user_id=user_id, task_id=task.id, code_snapshot=data.code, is_correct=correct
        )
    )
    points = task.task_score if correct else 0
    message = None
    if correct:
        participant.score += points
        participant.current_task_index += 1
        participant.completed_tasks_count += 1
        participant.finished_at = now()
        message = f"{username}: сдана задача «{task.title}»"
        if participant.completed_tasks_count >= len(room.tasks):
            finish(room)
            message = f"{username} на финише! Гонка завершена."
    db.commit()

    if correct:
        await manager.broadcast(room_id, "changed", message=message)
    return RoomSubmitOut(
        success=result.success,
        output=result.output,
        error=result.error,
        correct=correct,
        awarded_points=points,
    )


def _authorize_socket(token: str, room_id: int) -> int | None:
    # Отдельная короткая сессия: открытый сокет не должен занимать соединение с БД
    with SessionLocal() as db:
        user = user_from_token(token, db)
        room = db.get(Room, room_id)
        if not user or not room:
            return None
        if room.creator_id != user.id and not _participant(db, room_id, user.id):
            return None
        return user.id


@router.websocket("/{room_id}/ws")
async def room_socket(websocket: WebSocket, room_id: int):
    """Первым сообщением клиент присылает {"token": "..."}: в URL токен попал бы в логи."""
    await websocket.accept()
    try:
        hello = await asyncio.wait_for(websocket.receive_json(), AUTH_TIMEOUT)
        user_id = _authorize_socket(str(hello["token"]), room_id)
    except WebSocketDisconnect:
        return
    except (asyncio.TimeoutError, ValueError, KeyError, TypeError):
        user_id = None
    if user_id is None:
        await websocket.close(code=1008)
        return

    manager.add(room_id, user_id, websocket)
    try:
        await manager.broadcast(room_id, "changed")
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.remove(room_id, websocket)
        await manager.broadcast(room_id, "changed")
