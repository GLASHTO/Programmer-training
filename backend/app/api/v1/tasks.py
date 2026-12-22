from fastapi import APIRouter, HTTPException, status
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.api.deps import DB, AdminUser, CurrentUser
from app.models import Submission, Task, User
from app.schemas.game import SubmissionOut, TaskAdminOut, TaskCreate, TaskDetail, TaskListItem, TaskPublic

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def _list_for(db: Session, user: User) -> list[TaskListItem]:
    solver = case((Submission.status.is_(True), Submission.user_id))
    mine = Submission.user_id == user.id
    rows = (
        db.query(
            Task,
            func.count(solver.distinct()),
            func.count(case((mine, 1))),
            func.count(case((mine & Submission.status.is_(True), 1))),
        )
        .outerjoin(Submission, Submission.task_id == Task.id)
        .group_by(Task.id)
        .order_by(Task.id)
        .all()
    )
    return [
        TaskListItem(
            **TaskPublic.model_validate(task).model_dump(),
            solved_by=solved_by,
            attempted=my_attempts > 0,
            solved=my_solved > 0,
        )
        for task, solved_by, my_attempts, my_solved in rows
    ]


@router.get("", response_model=list[TaskListItem])
def list_tasks(db: DB, user: CurrentUser):
    return _list_for(db, user)


@router.get("/{task_id}", response_model=TaskDetail)
def get_task(task_id: int, db: DB, user: CurrentUser):
    tasks = _list_for(db, user)
    task = next((t for t in tasks if t.id == task_id), None)
    if task is None:
        raise HTTPException(404, "Задача не найдена")
    # Следующая нерешённая: сначала дальше по списку, потом с начала
    unsolved = [t.id for t in tasks if not t.solved and t.id != task_id]
    next_id = next((i for i in unsolved if i > task_id), unsolved[0] if unsolved else None)
    return TaskDetail(**task.model_dump(), next_task_id=next_id)


@router.get("/{task_id}/submissions", response_model=list[SubmissionOut])
def my_submissions(task_id: int, db: DB, user: CurrentUser):
    return (
        db.query(Submission)
        .filter(Submission.task_id == task_id, Submission.user_id == user.id)
        .order_by(Submission.id.desc())
        .limit(20)
        .all()
    )


@router.post("", response_model=TaskAdminOut, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, db: DB, _: AdminUser):
    task = Task(**data.model_dump())
    db.add(task)
    db.commit()
    return task
