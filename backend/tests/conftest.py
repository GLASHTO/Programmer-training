import os
import tempfile

# До импорта приложения: тесты никогда не должны попасть в рабочую базу
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["SECRET_KEY"] = "test-key"

import itertools

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import games
from app.core.database import SessionLocal
from app.main import app
from app.models import Task, User
from app.services.code_executor import ExecutionResult

_ids = itertools.count(1)


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def fake_sandbox(monkeypatch, request):
    """«Код» в тестах — это сразу его вывод; слово error означает падение."""
    if "real_sandbox" in request.keywords:
        return

    async def run(code):
        return ExecutionResult(False, "", "boom") if code == "error" else ExecutionResult(True, code)

    monkeypatch.setattr(games, "run_python", run)


class Player:
    def __init__(self, client):
        self.name = f"player{next(_ids)}"
        self.http = client
        data = client.post("/api/v1/auth/register", json={"username": self.name, "password": "secret1"}).json()
        self.id = data["user"]["id"]
        self.token = data["access_token"]

    def call(self, method, path, json=None):
        return self.http.request(
            method, f"/api/v1{path}", json=json, headers={"Authorization": f"Bearer {self.token}"}
        )

    def get(self, path):
        return self.call("GET", path)

    def post(self, path, json=None):
        return self.call("POST", path, json)


@pytest.fixture
def player(client):
    return lambda: Player(client)


@pytest.fixture
def make_task(client):
    def make(answer="42", score=100):
        with SessionLocal() as db:
            task = Task(title="t", description="d", expected_output=answer, task_score=score, task_time=60)
            db.add(task)
            db.commit()
            return task.id

    return make


@pytest.fixture
def set_user():
    def update(user_id, **values):
        with SessionLocal() as db:
            db.query(User).filter(User.id == user_id).update(values)
            db.commit()

    return update
