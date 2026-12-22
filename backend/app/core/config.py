import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _load_secret_key() -> str:
    """SECRET_KEY берём из окружения, а если его нет — один раз генерируем и храним локально.

    Ключ в исходниках позволил бы любому подделать токен, поэтому дефолта в коде нет.
    """
    if key := os.getenv("SECRET_KEY"):
        return key

    key_file = BASE_DIR / ".secret_key"
    if key_file.exists():
        return key_file.read_text().strip()

    key = secrets.token_urlsafe(48)
    key_file.touch(mode=0o600)
    key_file.write_text(key)
    return key


class Settings:
    PROJECT_NAME: str = "Code Battle Arena"
    PROJECT_VERSION: str = "2.0.0"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:your_password@localhost:5432/game_db",
    )

    SECRET_KEY: str = _load_secret_key()
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24))

    # Через прокси Vite CORS не нужен; список — для клиентов, которые ходят в API напрямую
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
        if origin.strip()
    ]

    SANDBOX_IMAGE: str = os.getenv("SANDBOX_IMAGE", "sandbox-python")
    SANDBOX_TIMEOUT: int = int(os.getenv("SANDBOX_TIMEOUT", 5))
    SANDBOX_CONCURRENCY: int = int(os.getenv("SANDBOX_CONCURRENCY", 4))


settings = Settings()
