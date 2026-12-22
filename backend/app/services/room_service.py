from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Room, RoomParticipant, RoomTask, User
from app.models.room import RoomStatus
from app.schemas.game import TaskPublic
from app.schemas.room import Racer, RoomState
from app.services.websocket_manager import manager


def now() -> datetime:
    return datetime.utcnow()  # в БД время хранится как UTC без зоны


def _deadline(room: Room) -> datetime | None:
    if room.status != RoomStatus.ACTIVE or not room.time_limit_seconds or not room.started_at:
        return None
    return room.started_at + timedelta(seconds=room.time_limit_seconds)


def finish(room: Room, at: datetime | None = None) -> None:
    room.status = RoomStatus.FINISHED
    room.finished_at = at or now()


def close_if_expired(db: Session, room: Room) -> None:
    """Планировщика нет: просроченную гонку закрывает первое же обращение к ней."""
    deadline = _deadline(room)
    if deadline and now() >= deadline:
        finish(room, deadline)
        db.commit()


def current_task(db: Session, participant: RoomParticipant) -> RoomTask | None:
    return (
        db.query(RoomTask)
        .filter(
            RoomTask.room_id == participant.room_id,
            RoomTask.order_index == participant.current_task_index,
        )
        .first()
    )


def _standing(participant: RoomParticipant):
    # При равных очках выше тот, кто раньше сдал последнюю задачу (это время хранится в finished_at)
    return (
        -participant.score,
        -participant.completed_tasks_count,
        participant.finished_at or datetime.max,
        participant.joined_at,
    )


def build_state(db: Session, room: Room, user: User) -> RoomState:
    close_if_expired(db, room)
    online = manager.online(room.id)
    me = next((p for p in room.participants if p.user_id == user.id), None)
    task = current_task(db, me) if me and room.status == RoomStatus.ACTIVE else None
    deadline = _deadline(room)
    return RoomState(
        id=room.id,
        code=room.code,
        status=room.status,
        host_id=room.creator_id,
        host_name=room.creator.username,
        time_limit_seconds=room.time_limit_seconds,
        remaining_seconds=max(0.0, (deadline - now()).total_seconds()) if deadline else None,
        tasks_count=len(room.tasks),
        is_participant=me is not None,
        current_task=TaskPublic.model_validate(task.task) if task else None,
        racers=[
            Racer(
                user_id=p.user_id,
                username=p.user.username,
                score=p.score,
                completed=p.completed_tasks_count,
                online=p.user_id in online,
            )
            for p in sorted(room.participants, key=_standing)
        ],
    )
