from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func

from app.api.deps import DB, CurrentUser
from app.models import Team, TeamScore, User, UserScore
from app.schemas.game import TeamRank, UserRank

router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])

Limit = Annotated[int, Query(ge=1, le=200)]


def _with_ranks(rows) -> list[tuple[int, object]]:
    """Равные очки — равное место, как и в профиле: 1, 2, 2, 4."""
    ranked, rank, previous = [], 0, None
    for position, row in enumerate(rows, start=1):
        if row.score != previous:
            rank, previous = position, row.score
        ranked.append((rank, row))
    return ranked


@router.get("/users", response_model=list[UserRank])
def users_leaderboard(db: DB, _: CurrentUser, limit: Limit = 50):
    score = func.coalesce(UserScore.user_score, 0)
    rows = (
        db.query(User.id.label("user_id"), User.username, Team.team_name, score.label("score"))
        .outerjoin(UserScore, UserScore.user_id == User.id)
        .outerjoin(Team, Team.id == User.team_id)
        .filter(User.active.is_(True))
        .order_by(score.desc(), User.id)
        .limit(limit)
        .all()
    )
    return [UserRank(rank=rank, **row._mapping) for rank, row in _with_ranks(rows)]


@router.get("/teams", response_model=list[TeamRank])
def teams_leaderboard(db: DB, _: CurrentUser, limit: Limit = 50):
    score = func.coalesce(TeamScore.team_score, 0)
    members = db.query(func.count(User.id)).filter(User.team_id == Team.id).scalar_subquery()
    rows = (
        db.query(
            Team.id.label("team_id"),
            Team.team_name,
            members.label("members_count"),
            score.label("score"),
        )
        .outerjoin(TeamScore, TeamScore.team_id == Team.id)
        .order_by(score.desc(), Team.id)
        .limit(limit)
        .all()
    )
    return [TeamRank(rank=rank, **row._mapping) for rank, row in _with_ranks(rows)]
