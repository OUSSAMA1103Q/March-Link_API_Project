import os
import sys
import tempfile

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

_fd, _TEST_DB = tempfile.mkstemp(prefix="marchelink-test-", suffix=".db")
os.close(_fd)
os.environ["DATABASE_URL"] = "sqlite:///" + _TEST_DB
os.environ.pop("ADMIN_EMAIL", None)
os.environ.pop("ADMIN_PASSWORD", None)
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret")


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    from rate_limit import reset_rate_limits

    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest.fixture()
def app():
    from app import app as flask_app
    from db import db
    from seed_resources import seed_placeholder_resources

    flask_app.config["TESTING"] = True
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        seed_placeholder_resources()
        yield flask_app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def register_and_login(client, email, role="buyer"):
    password = "TestPass-123"
    created = client.post(
        "/api/auth/register",
        json={
            "full_name": f"{role.title()} User",
            "email": email,
            "password": password,
            "role": role,
        },
    )
    assert created.status_code == 201, created.get_json()
    logged = client.post("/api/auth/login", json={"email": email, "password": password})
    assert logged.status_code == 200, logged.get_json()
    body = logged.get_json()
    return body["access_token"], body["user"]


def seed_admin(app, email="admin.features@example.test"):
    from db import db
    from models.user import User

    with app.app_context():
        user = User(
            full_name="Feature Admin",
            email=email,
            role="admin",
            is_active=True,
        )
        user.set_password("AdminPass-123")
        db.session.add(user)
        db.session.commit()
    return email, "AdminPass-123"


def login(client, email, password):
    logged = client.post("/api/auth/login", json={"email": email, "password": password})
    assert logged.status_code == 200, logged.get_json()
    return logged.get_json()["access_token"]


def create_approved_request(client, buyer_token, admin_token, product="Tomatoes"):
    created = client.post(
        "/api/requests",
        headers=auth_header(buyer_token),
        json={
            "operation_type": "bring",
            "product_name": product,
            "quantity": 20,
            "expected_date": "2026-12-31",
        },
    )
    assert created.status_code == 201, created.get_json()
    request_id = created.get_json()["request"]["id"]
    approved = client.post(
        f"/api/admin/requests/{request_id}/approve",
        headers=auth_header(admin_token),
        json={},
    )
    assert approved.status_code == 200, approved.get_json()
    return request_id
