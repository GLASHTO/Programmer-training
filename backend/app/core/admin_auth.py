from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import create_access_token, decode_access_token, verify_password
from app.models import User


class AdminAuth(AuthenticationBackend):
    """Вход в /admin: только активные пользователи с флагом is_admin."""

    async def login(self, request: Request) -> bool:
        form = await request.form()
        with SessionLocal() as db:
            user = db.query(User).filter(User.username == form.get("username")).first()
            if not user or not user.is_admin or not user.active:
                return False
            if not verify_password(str(form.get("password", "")), user.password):
                return False
            request.session["token"] = create_access_token(user.id)
        return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        user_id = decode_access_token(request.session.get("token") or "")
        if user_id is None:
            return False
        with SessionLocal() as db:
            user = db.get(User, user_id)
            return bool(user and user.is_admin and user.active)


authentication_backend = AdminAuth(secret_key=settings.SECRET_KEY)
