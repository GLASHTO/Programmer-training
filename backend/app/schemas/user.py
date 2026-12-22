from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from .common import UTCDateTime

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=24, pattern=r"^[\w.\-]+$"),
]
Password = Annotated[str, StringConstraints(min_length=6, max_length=128)]


class UserCreate(BaseModel):
    username: Username
    password: Password


class UserLogin(BaseModel):
    # Без ограничений: старые аккаунты могли регистрироваться по другим правилам
    username: str
    password: str


class PasswordChange(BaseModel):
    old_password: str
    new_password: Password


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    team_id: int | None
    is_admin: bool | None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SolvedTask(BaseModel):
    task_id: int
    title: str
    task_score: int
    solved_at: UTCDateTime | None


class ProfileOut(BaseModel):
    id: int
    username: str
    team_id: int | None
    team_name: str | None
    score: int
    rank: int
    solved_tasks: int
    total_tasks: int
    attempts: int
    solved: list[SolvedTask]
