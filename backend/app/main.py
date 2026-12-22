from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqladmin import Admin, ModelView

from app.api.v1.router import router as api_router
from app.core.admin_auth import authentication_backend
from app.core.config import settings
from app.core.database import Base, engine
from app.models import Room, Submission, Task, Team, User, UserScore

# Для учебного проекта таблицы проще создавать при запуске
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.PROJECT_NAME, version=settings.PROJECT_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

admin = Admin(app, engine, title=settings.PROJECT_NAME, authentication_backend=authentication_backend)


class UserAdmin(ModelView, model=User):
    name, name_plural = "Пользователь", "Пользователи"
    icon = "fa-solid fa-user"
    column_list = [User.id, User.username, User.active, User.is_admin]
    column_searchable_list = [User.username]
    # Пароль здесь не показываем и не правим: форма сохранила бы его без хэширования
    column_details_list = [User.id, User.username, User.active, User.is_admin, User.team_id]
    form_columns = [User.username, User.active, User.is_admin]
    column_export_list = column_details_list
    can_create = False


class TaskAdmin(ModelView, model=Task):
    name, name_plural = "Задача", "Задачи"
    icon = "fa-solid fa-list-check"
    column_list = [Task.id, Task.title, Task.task_score, Task.task_time]
    form_columns = [Task.title, Task.description, Task.expected_output, Task.task_score, Task.task_time]


class TeamAdmin(ModelView, model=Team):
    name, name_plural = "Команда", "Команды"
    icon = "fa-solid fa-people-group"
    column_list = [Team.id, Team.team_name, Team.owner_id]
    form_columns = [Team.team_name]
    can_create = False
    can_delete = False


class RoomAdmin(ModelView, model=Room):
    name, name_plural = "Комната", "Комнаты"
    icon = "fa-solid fa-flag-checkered"
    column_list = [Room.id, Room.code, Room.status, Room.created_at]
    can_create = False
    can_edit = False


class SubmissionAdmin(ModelView, model=Submission):
    name, name_plural = "Решение", "Решения"
    icon = "fa-solid fa-code"
    column_list = [Submission.id, Submission.user_id, Submission.task_id, Submission.status, Submission.created_at]
    column_sortable_list = [Submission.created_at]
    can_create = False
    can_edit = False


class ScoreAdmin(ModelView, model=UserScore):
    name, name_plural = "Личный счёт", "Личные счета"
    icon = "fa-solid fa-star"
    column_list = [UserScore.user_id, UserScore.user_score]
    can_create = False
    can_delete = False


for view in (UserAdmin, TaskAdmin, TeamAdmin, RoomAdmin, SubmissionAdmin, ScoreAdmin):
    admin.add_view(view)

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def health_check():
    return {"status": "ok"}
