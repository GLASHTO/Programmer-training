from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.room import RoomStatus

from .common import Code, UTCDateTime
from .game import RunOut, TaskPublic


class RoomCreate(BaseModel):
    task_ids: list[int] = Field(min_length=1, max_length=30)
    time_limit_seconds: int = Field(0, ge=0, le=24 * 3600, description="0 — без ограничения")


class RoomJoin(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=10)]


class RoomSummary(BaseModel):
    id: int
    code: str
    status: RoomStatus
    is_host: bool
    tasks_count: int
    participants_count: int
    created_at: UTCDateTime


class Racer(BaseModel):
    user_id: int
    username: str
    score: int
    completed: int
    online: bool


class RoomState(BaseModel):
    id: int
    code: str
    status: RoomStatus
    host_id: int
    host_name: str
    time_limit_seconds: int
    remaining_seconds: float | None  # None — гонка не идёт или без лимита
    tasks_count: int
    is_participant: bool
    current_task: TaskPublic | None  # только участнику и только во время гонки
    racers: list[Racer]  # уже отсортированы по местам


class RoomSubmit(BaseModel):
    task_id: int
    code: Code


class RoomSubmitOut(RunOut):
    correct: bool
    awarded_points: int
