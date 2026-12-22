from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import DB, CurrentUser
from app.core.security import create_access_token, hash_password, is_hashed, verify_password
from app.models import User
from app.schemas.user import PasswordChange, TokenOut, UserCreate, UserLogin, UserOut

router = APIRouter(prefix="/auth", tags=["Auth"])


def _token_for(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DB):
    user = User(username=data.username, password=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Это имя уже занято")
    return _token_for(user)


@router.post("/login", response_model=TokenOut)
def login(data: UserLogin, db: DB):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверное имя пользователя или пароль")
    if not user.active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Аккаунт отключён")
    if not is_hashed(user.password):
        user.password = hash_password(data.password)
        db.commit()
    return _token_for(user)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.put("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(data: PasswordChange, db: DB, user: CurrentUser):
    if not verify_password(data.old_password, user.password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Текущий пароль указан неверно")
    if data.old_password == data.new_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Новый пароль совпадает с текущим")
    user.password = hash_password(data.new_password)
    db.commit()
