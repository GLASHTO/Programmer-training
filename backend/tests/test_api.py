from app.core.database import SessionLocal
from app.models import User


def test_everything_requires_auth(client):
    for path in ("/tasks", "/teams", "/rooms", "/leaderboard/users", "/users/1/profile", "/auth/me"):
        assert client.get(f"/api/v1{path}").status_code == 401, path


def test_username_is_unique(client, player):
    r = client.post("/api/v1/auth/register", json={"username": player().name, "password": "secret1"})
    assert r.status_code == 409


def test_password_never_leaks(player):
    p = player()
    for path in ("/auth/me", f"/users/{p.id}/profile", "/leaderboard/users"):
        body = p.get(path).text
        assert "password" not in body and "argon2" not in body


def test_change_password_needs_the_old_one(client, player):
    p = player()
    bad = p.call("PUT", "/auth/password", {"old_password": "nope", "new_password": "secret2"})
    assert bad.status_code == 400
    ok = p.call("PUT", "/auth/password", {"old_password": "secret1", "new_password": "secret2"})
    assert ok.status_code == 204
    login = lambda pw: client.post("/api/v1/auth/login", json={"username": p.name, "password": pw})
    assert login("secret1").status_code == 401
    assert login("secret2").status_code == 200


def test_legacy_plaintext_password_is_upgraded(client, player, set_user):
    p = player()
    set_user(p.id, password="старый")
    r = client.post("/api/v1/auth/login", json={"username": p.name, "password": "старый"})
    assert r.status_code == 200
    with SessionLocal() as db:
        assert db.get(User, p.id).password.startswith("$argon2")


def test_disabled_user_is_locked_out(client, player, set_user):
    p = player()
    set_user(p.id, active=False)
    assert p.get("/auth/me").status_code == 401
    r = client.post("/api/v1/auth/login", json={"username": p.name, "password": "secret1"})
    assert r.status_code == 403


def test_only_admin_creates_tasks(player, set_user):
    p = player()
    task = {"title": "x", "description": "d", "expected_output": "1", "task_score": 1, "task_time": 1}
    assert p.post("/tasks", task).status_code == 403
    set_user(p.id, is_admin=True)
    assert p.post("/tasks", task).status_code == 201


def test_admin_panel_is_closed(client, player, set_user):
    p = player()
    form = {"username": p.name, "password": "secret1"}
    assert client.get("/admin/user/list", follow_redirects=False).status_code == 302
    assert client.post("/admin/login", data=form, follow_redirects=False).status_code == 400
    set_user(p.id, is_admin=True)
    assert client.post("/admin/login", data=form, follow_redirects=False).status_code == 302
    page = client.get(f"/admin/user/details/{p.id}")
    assert page.status_code == 200 and "argon2" not in page.text
    client.cookies.clear()


def test_points_awarded_once(player, make_task):
    p, task = player(), make_task(score=70)
    submit = lambda code: p.post("/games/submit", {"task_id": task, "code": code}).json()
    assert submit("wrong")["correct"] is False
    assert submit("error")["error"] == "boom"
    assert submit("42  \n\n")["awarded_points"] == 70
    again = submit("42")
    assert again["correct"] and again["already_solved"] and again["awarded_points"] == 0

    profile = p.get(f"/users/{p.id}/profile").json()
    assert (profile["score"], profile["solved_tasks"], profile["attempts"]) == (70, 1, 4)
    detail = p.get(f"/tasks/{task}").json()
    assert detail["solved"] and detail["solved_by"] == 1 and "expected_output" not in detail
    assert len(p.get(f"/tasks/{task}/submissions").json()) == 4


def test_team_lifecycle(player, make_task):
    captain, mate, task = player(), player(), make_task(score=30)
    team = captain.post("/teams", {"team_name": f"team-{captain.name}"}).json()["id"]
    assert captain.post("/teams", {"team_name": "другая"}).status_code == 400
    assert mate.post(f"/teams/{team}/join").json()["members_count"] == 2
    mate.post("/games/submit", {"task_id": task, "code": "42"})
    assert mate.get(f"/teams/{team}").json()["score"] == 30

    assert captain.post("/teams/leave").status_code == 400
    assert mate.call("DELETE", f"/teams/{team}").status_code == 403
    assert mate.call("DELETE", f"/teams/{team}/members/{captain.id}").status_code == 403
    assert captain.call("DELETE", f"/teams/{team}/members/{mate.id}").json()["members_count"] == 1
    # Раньше команду с очками и посылками удалить было нельзя: мешали внешние ключи
    assert captain.call("DELETE", f"/teams/{team}").status_code == 204
    assert captain.get("/auth/me").json()["team_id"] is None
