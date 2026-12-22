from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import DB, CurrentUser
from app.models import Submission, Team, User
from app.schemas.game import TeamCreate, TeamDetail, TeamListItem, TeamMember

router = APIRouter(prefix="/teams", tags=["Teams"])


def _get_team(db: Session, team_id: int) -> Team:
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "Команда не найдена")
    return team


def _summary(team: Team) -> dict:
    return {
        "id": team.id,
        "team_name": team.team_name,
        "owner_id": team.owner_id,
        "members_count": len(team.members),
        "score": team.score.team_score if team.score else 0,
    }


def _detail(team: Team) -> TeamDetail:
    members = [
        TeamMember(id=m.id, username=m.username, score=m.score.user_score if m.score else 0)
        for m in team.members
    ]
    members.sort(key=lambda m: (-m.score, m.username))
    return TeamDetail(**_summary(team), members=members)


def _require_no_team(user: User) -> None:
    if user.team_id is not None:
        raise HTTPException(400, "Вы уже в команде. Сначала выйдите из неё.")


@router.get("", response_model=list[TeamListItem])
def list_teams(db: DB, _: CurrentUser):
    return [_summary(team) for team in db.query(Team).order_by(Team.id).all()]


@router.post("", response_model=TeamDetail, status_code=status.HTTP_201_CREATED)
def create_team(data: TeamCreate, db: DB, user: CurrentUser):
    _require_no_team(user)
    if db.query(Team).filter(Team.team_name == data.team_name).first():
        raise HTTPException(409, "Команда с таким названием уже есть")
    team = Team(team_name=data.team_name, owner_id=user.id)
    db.add(team)
    db.flush()
    user.team_id = team.id
    db.commit()
    return _detail(team)


@router.post("/leave", status_code=status.HTTP_204_NO_CONTENT)
def leave_team(db: DB, user: CurrentUser):
    if user.team_id is None:
        raise HTTPException(400, "Вы не состоите в команде")
    if user.team.owner_id == user.id:
        raise HTTPException(400, "Капитан не может выйти. Можно только распустить команду.")
    user.team_id = None
    db.commit()


@router.get("/{team_id}", response_model=TeamDetail)
def get_team(team_id: int, db: DB, _: CurrentUser):
    return _detail(_get_team(db, team_id))


@router.post("/{team_id}/join", response_model=TeamDetail)
def join_team(team_id: int, db: DB, user: CurrentUser):
    _require_no_team(user)
    team = _get_team(db, team_id)
    user.team_id = team.id
    db.commit()
    db.refresh(team)
    return _detail(team)


@router.delete("/{team_id}/members/{user_id}", response_model=TeamDetail)
def remove_member(team_id: int, user_id: int, db: DB, user: CurrentUser):
    team = _get_team(db, team_id)
    if team.owner_id != user.id:
        raise HTTPException(403, "Исключать участников может только капитан")
    if user_id == user.id:
        raise HTTPException(400, "Капитан не может исключить себя")
    member = db.get(User, user_id)
    if not member or member.team_id != team.id:
        raise HTTPException(404, "Этого игрока нет в команде")
    member.team_id = None
    db.commit()
    db.refresh(team)
    return _detail(team)


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: int, db: DB, user: CurrentUser):
    team = _get_team(db, team_id)
    if team.owner_id != user.id:
        raise HTTPException(403, "Распустить команду может только капитан")
    # Отвязываем всё, что ссылается на команду, иначе удаление упрётся во внешние ключи
    db.query(User).filter(User.team_id == team.id).update({User.team_id: None})
    db.query(Submission).filter(Submission.team_id == team.id).update({Submission.team_id: None})
    if team.score:
        db.delete(team.score)
        db.flush()
    db.expire_all()
    db.delete(team)
    db.commit()
