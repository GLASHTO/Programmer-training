from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .common import Code, UTCDateTime


class TaskCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    description: Annotated[str, StringConstraints(min_length=1)]
    expected_output: str
    task_score: int = Field(ge=0)
    task_time: int = Field(ge=0, description="Ориентировочное время в секундах")


class TaskPublic(BaseModel):
    """Задача без эталонного ответа: его клиенту не отдаём."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    task_score: int
    task_time: int


class TaskListItem(TaskPublic):
    solved: bool
    attempted: bool
    solved_by: int


class TaskDetail(TaskListItem):
    next_task_id: int | None


class TaskAdminOut(TaskPublic):
    expected_output: str


class RunRequest(BaseModel):
    code: Code


class RunOut(BaseModel):
    success: bool
    output: str
    error: str | None


class SubmitRequest(RunRequest):
    task_id: int


class SubmitOut(RunOut):
    correct: bool
    already_solved: bool
    awarded_points: int


class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: bool
    score: int
    code: str
    created_at: UTCDateTime | None


class TeamCreate(BaseModel):
    team_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)]


class TeamListItem(BaseModel):
    id: int
    team_name: str
    owner_id: int | None
    members_count: int
    score: int


class TeamMember(BaseModel):
    id: int
    username: str
    score: int


class TeamDetail(TeamListItem):
    members: list[TeamMember]


class UserRank(BaseModel):
    rank: int
    user_id: int
    username: str
    team_name: str | None
    score: int


class TeamRank(BaseModel):
    rank: int
    team_id: int
    team_name: str
    members_count: int
    score: int
