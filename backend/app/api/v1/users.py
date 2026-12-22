from fastapi import APIRouter, HTTPException
from sqlalchemy import func

from app.api.deps import DB, CurrentUser
from app.models import Submission, Task, User, UserScore
from app.schemas.user import ProfileOut, SolvedTask

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/{user_id}/profile", response_model=ProfileOut)
def get_profile(user_id: int, db: DB, _: CurrentUser):
    user = db.get(User, user_id)
    if not user or not user.active:
        raise HTTPException(404, "Игрок не найден")

    score = user.score.user_score if user.score else 0
    ahead = (
        db.query(func.count(User.id))
        .join(UserScore, UserScore.user_id == User.id)
        .filter(User.active.is_(True), UserScore.user_score > score)
        .scalar()
    )
    solved = (
        db.query(Task.id, Task.title, Task.task_score, func.min(Submission.created_at))
        .join(Submission, Submission.task_id == Task.id)
        .filter(Submission.user_id == user_id, Submission.status.is_(True))
        .group_by(Task.id)
        .order_by(func.min(Submission.created_at).desc())
        .all()
    )
    return ProfileOut(
        id=user.id,
        username=user.username,
        team_id=user.team_id,
        team_name=user.team.team_name if user.team else None,
        score=score,
        rank=ahead + 1,
        solved_tasks=len(solved),
        total_tasks=db.query(func.count(Task.id)).scalar(),
        attempts=db.query(func.count(Submission.id)).filter(Submission.user_id == user_id).scalar(),
        solved=[
            SolvedTask(task_id=id_, title=title, task_score=points, solved_at=at)
            for id_, title, points, at in solved
        ],
    )
