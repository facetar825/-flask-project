from datetime import date, timedelta

import pytest
from flask_migrate import downgrade, upgrade
from sqlalchemy import inspect

from app.extensions import db
from app.models import Task, User
from conftest import login, register


def task_data(**changes):
    data = {"title": "Подготовить доклад", "description": "Прочитать материал", "status": "todo", "priority": "normal", "due_date": ""}
    data.update(changes)
    return data


def test_registration_login_logout(client, app):
    assert "Аккаунт создан" in register(client).text
    with app.app_context():
        user = db.session.scalar(db.select(User))
        assert user.password_hash != "password123"
        assert user.check_password("password123")
    assert "Мои задачи" in login(client).text
    assert client.post("/auth/logout").status_code == 302
    assert client.get("/").status_code == 302


def test_duplicate_username(client):
    register(client)
    assert "уже занят" in register(client, "STUDENT").text


@pytest.mark.parametrize("data", [
    {"username": "ab", "password": "password123", "confirm": "password123"},
    {"username": "bad space", "password": "password123", "confirm": "password123"},
    {"username": "student", "password": "short", "confirm": "short"},
    {"username": "student", "password": "password123", "confirm": "different"},
])
def test_invalid_registration(client, app, data):
    client.post("/auth/register", data=data)
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(User.id))) == 0


def test_wrong_password(client):
    register(client)
    result = client.post("/auth/login", data={"username": "student", "password": "wrong"})
    assert "Неверный логин или пароль" in result.text
    assert client.get("/").status_code == 302


def test_crud(signed_in, app):
    assert signed_in.post("/tasks/new", data=task_data()).status_code == 302
    assert "Подготовить доклад" in signed_in.get("/").text
    assert signed_in.post("/tasks/1/edit", data=task_data(title="Готовый доклад", status="done")).status_code == 302
    with app.app_context():
        assert db.session.get(Task, 1).status == "done"
    assert signed_in.get("/tasks/1/delete").status_code == 200
    with app.app_context():
        assert db.session.get(Task, 1) is not None
    assert signed_in.post("/tasks/1/delete").status_code == 302
    assert signed_in.get("/tasks/1/edit").status_code == 404


@pytest.mark.parametrize("changes", [{"title": "   "}, {"title": "x" * 121}, {"description": "x" * 2001},
    {"status": "fake"}, {"priority": "fake"}, {"due_date": "2026-02-30"}])
def test_invalid_task(signed_in, app, changes):
    assert signed_in.post("/tasks/new", data=task_data(**changes)).status_code == 200
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Task.id))) == 0


def test_other_user_cannot_access_tasks(signed_in, app):
    signed_in.post("/tasks/new", data=task_data())
    signed_in.post("/auth/logout")
    register(signed_in, "second")
    login(signed_in, "second")
    assert "Подготовить доклад" not in signed_in.get("/").text
    for path in ["/tasks/1/edit", "/tasks/1/delete"]:
        assert signed_in.get(path).status_code == 403
        assert signed_in.post(path, data=task_data()).status_code == 403
    with app.app_context():
        assert db.session.get(Task, 1).title == "Подготовить доклад"


def test_search_filters_and_overdue(signed_in):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    signed_in.post("/tasks/new", data=task_data(title="Алгебра", due_date=yesterday))
    signed_in.post("/tasks/new", data=task_data(title="Физика", status="done", due_date=yesterday))
    result = signed_in.get("/?overdue=1").text
    assert "Алгебра" in result and "Физика" not in result
    assert "Алгебра" not in signed_in.get("/?status=done").text
    assert "Физика" not in signed_in.get("/?q=Алгебра").text
    assert signed_in.get("/?status=wrong").status_code == 400


def test_overdue_boundary():
    assert not Task(due_date=date.today(), status="todo").is_overdue
    assert not Task(due_date=None, status="todo").is_overdue
    assert not Task(due_date=date.today()-timedelta(days=1), status="done").is_overdue
    assert Task(due_date=date.today()-timedelta(days=1), status="doing").is_overdue


def test_html_is_escaped(signed_in):
    signed_in.post("/tasks/new", data=task_data(title="<script>alert(1)</script>"))
    html = signed_in.get("/").text
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_csrf_required(client, app):
    app.config["WTF_CSRF_ENABLED"] = True
    assert client.post("/auth/login", data={"username": "student", "password": "password123"}).status_code == 400


def test_error_pages(client, app):
    app.config["PROPAGATE_EXCEPTIONS"] = False
    @app.get("/test-error")
    def fail():
        raise RuntimeError("Private diagnostic")
    assert client.get("/missing").status_code == 404
    assert client.get("/auth/logout").status_code == 405
    response = client.get("/test-error")
    assert response.status_code == 500
    assert "Private diagnostic" not in response.text


def test_migrations_roundtrip(app):
    with app.app_context():
        assert {"user", "task"} <= set(inspect(db.engine).get_table_names())
        downgrade(revision="base")
        assert "task" not in inspect(db.engine).get_table_names()
        upgrade()
        assert "task" in inspect(db.engine).get_table_names()


def test_health(client):
    assert client.get("/health").json == {"status": "ok"}


@pytest.mark.parametrize("path", ["/", "/tasks/new", "/tasks/1/edit", "/tasks/1/delete"])
def test_anonymous_redirect(client, path):
    assert client.get(path).status_code == 302
    assert client.post(path, data=task_data()).status_code in (302, 405)
