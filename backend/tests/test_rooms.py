from datetime import timedelta

import pytest
from starlette.websockets import WebSocketDisconnect

from app.core.database import SessionLocal
from app.models import Room
from app.services.room_service import now


@pytest.fixture
def race(player, make_task):
    host, runner = player(), player()
    tasks = [make_task("1", 10), make_task("2", 20)]
    room = host.post("/rooms", {"task_ids": tasks, "time_limit_seconds": 600}).json()
    assert runner.post("/rooms/join", {"code": room["code"].lower()}).status_code == 200
    return host, runner, tasks, room["id"]


def test_full_race(race, player):
    host, runner, tasks, room = race
    submit = lambda task, code: runner.post(f"/rooms/{room}/submit", {"task_id": task, "code": code})

    assert runner.get(f"/rooms/{room}").json()["current_task"] is None
    assert submit(tasks[0], "1").status_code == 409  # до старта сдавать нельзя
    assert runner.post(f"/rooms/{room}/start").status_code == 403
    state = host.post(f"/rooms/{room}/start").json()
    assert state["status"] == "active" and 595 < state["remaining_seconds"] <= 600
    late = player().post("/rooms/join", {"code": state["code"]})
    assert late.status_code == 403

    assert submit(tasks[1], "2").status_code == 409  # задачи идут по порядку
    assert submit(tasks[0], "нет").json()["correct"] is False
    assert submit(tasks[0], "1").json()["awarded_points"] == 10
    assert submit(tasks[0], "1").status_code == 409  # повторно очки не дают
    assert submit(tasks[1], "2").json()["correct"] is True

    final = host.get(f"/rooms/{room}").json()
    assert final["status"] == "finished"
    assert (final["racers"][0]["score"], final["racers"][0]["completed"]) == (30, 2)


def test_time_limit_is_enforced(race):
    host, runner, tasks, room = race
    host.post(f"/rooms/{room}/start")
    with SessionLocal() as db:
        db.get(Room, room).started_at = now() - timedelta(seconds=601)
        db.commit()
    assert runner.post(f"/rooms/{room}/submit", {"task_id": tasks[0], "code": "1"}).status_code == 409
    assert runner.get(f"/rooms/{room}").json()["status"] == "finished"


def test_outsiders_see_nothing(race, player):
    room = race[3]
    assert player().get(f"/rooms/{room}").status_code == 403


def test_cannot_start_empty_room(player, make_task):
    host = player()
    room = host.post("/rooms", {"task_ids": [make_task()]}).json()
    assert host.post(f"/rooms/{room['id']}/start").status_code == 400


def test_socket(client, race):
    host, runner, _, room = race
    url = f"/api/v1/rooms/{room}/ws"
    with client.websocket_connect(url) as ws:
        ws.send_json({"token": "bad"})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()
    with client.websocket_connect(url) as ws:
        ws.send_json({"token": runner.token})
        assert ws.receive_json()["event"] == "changed"
        assert host.get(f"/rooms/{room}").json()["racers"][0]["online"] is True
        host.post(f"/rooms/{room}/start")
        assert ws.receive_json()["message"] == "Старт!"
