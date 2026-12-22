from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import DB, CurrentUser
from app.models import Submission, Task, TeamScore, User, UserScore
from app.schemas.game import RunOut, RunRequest, SubmitOut, SubmitRequest
from app.services.code_executor import ExecutionResult, SandboxUnavailable, matches, run_python

router = APIRouter(prefix="/games", tags=["Games"])


async def execute(code: str) -> ExecutionResult:
    try:
        return await run_python(code)
    except SandboxUnavailable as exc:
        print(f"Sandbox error: {exc}")
        raise HTTPException(503, "Песочница недоступна, попытка не засчитана. Попробуйте позже.")


def _add_points(db: Session, user: User, points: int) -> None:
    if user.score:
        user.score.user_score += points
    else:
        db.add(UserScore(user_id=user.id, user_score=points))

    if user.team_id:
        team_score = db.get(TeamScore, user.team_id, with_for_update=True)
        if team_score:
            team_score.team_score += points
        else:
            db.add(TeamScore(team_id=user.team_id, team_score=points))


@router.post("/run", response_model=RunOut)
async def run(data: RunRequest, _: CurrentUser):
    """Запуск без проверки и без записи попытки."""
    result = await execute(data.code)
    return RunOut(success=result.success, output=result.output, error=result.error)


@router.post("/submit", response_model=SubmitOut)
async def submit(data: SubmitRequest, db: DB, user: CurrentUser):
    task = db.get(Task, data.task_id)
    if not task:
        raise HTTPException(404, "Задача не найдена")
    user_id, expected = user.id, task.expected_output
    db.rollback()  # не держим соединение с БД, пока выполняется код

    result = await execute(data.code)
    correct = result.success and matches(result.output, expected)

    # Блокируем строку игрока, чтобы две одновременные посылки не начислили очки дважды
    user = db.query(User).filter(User.id == user_id).with_for_update().populate_existing().one()
    task = db.get(Task, data.task_id)
    if not task:
        raise HTTPException(404, "Задача не найдена")
    already_solved = (
        db.query(Submission.id)
        .filter(
            Submission.user_id == user.id,
            Submission.task_id == task.id,
            Submission.status.is_(True),
        )
        .first()
        is not None
    )
    points = task.task_score if correct and not already_solved else 0
    db.add(
        Submission(
            user_id=user.id,
            team_id=user.team_id,
            task_id=task.id,
            score=points,
            status=correct,
            code=data.code,
        )
    )
    if points:
        _add_points(db, user, points)
    db.commit()

    return SubmitOut(
        success=result.success,
        output=result.output,
        error=result.error,
        correct=correct,
        already_solved=already_solved,
        awarded_points=points,
    )
