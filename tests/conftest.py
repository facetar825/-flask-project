import pytest
from flask_migrate import upgrade

from app import create_app
from app.extensions import db


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "test-only-key",
                      "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": "sqlite:///" + (tmp_path / "test.db").as_posix()})
    with app.app_context():
        upgrade()
    yield app
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, name="student"):
    return client.post("/auth/register", data={"username": name, "password": "password123", "confirm": "password123"}, follow_redirects=True)


def login(client, name="student"):
    return client.post("/auth/login", data={"username": name, "password": "password123"}, follow_redirects=True)


@pytest.fixture
def signed_in(client):
    register(client)
    login(client)
    return client
