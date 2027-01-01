"""PostgreSQL concurrency checks. SQLite cannot prove row-lock claims."""

import os
import threading

import pytest
from sqlalchemy import create_engine, text

POSTGRES_URL = os.environ.get(
    "POSTGRES_TEST_URL",
    "postgresql+psycopg2://marchelink:local-test-pass@127.0.0.1:5432/marchelink_test",
)


def _postgres_available():
    try:
        engine = create_engine(POSTGRES_URL)
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _postgres_available(),
    reason="PostgreSQL is required for concurrency tests",
)


@pytest.fixture()
def pg_app(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL.replace("postgresql+psycopg2://", "postgresql://"))
    monkeypatch.setenv("SECRET_KEY", "test-secret-pg")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-pg")
    from app import create_app
    from db import db
    from seed_resources import seed_placeholder_resources

    flask_app = create_app()
    flask_app.config["TESTING"] = True
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = POSTGRES_URL
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()
        db.create_all()
        seed_placeholder_resources()
        yield flask_app
        db.session.remove()
        db.drop_all()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _register(client, email, role="buyer"):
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
    assert logged.status_code == 200
    return logged.get_json()["access_token"]


def _admin(client, app):
    from db import db
    from models.user import User

    with app.app_context():
        user = User(full_name="PG Admin", email="admin.pg@example.test", role="admin", is_active=True)
        user.set_password("AdminPass-123")
        db.session.add(user)
        db.session.commit()
    logged = client.post(
        "/api/auth/login",
        json={"email": "admin.pg@example.test", "password": "AdminPass-123"},
    )
    return logged.get_json()["access_token"]


def test_postgres_row_locks_prevent_double_collect_reservation(pg_app):
    client = pg_app.test_client()
    admin_token = _admin(client, pg_app)
    buyer_token = _register(client, "buyer.pgstock@example.test")
    sections = client.get("/api/admin/sections", headers=_auth(admin_token)).get_json()["sections"]
    section_id = next(item["id"] for item in sections if item["code"] == "fruit-vegetables")
    product = client.post(
        "/api/admin/products",
        headers=_auth(admin_token),
        json={"code": "pg-tomatoes", "name": "PG Tomatoes", "unit": "kg", "section_id": section_id},
    ).get_json()["product"]
    adjusted = client.post(
        "/api/admin/stock/adjust",
        headers=_auth(admin_token),
        json={"product_id": product["id"], "quantity_delta": 10, "idempotency_key": "pg-open"},
    )
    assert adjusted.status_code == 200, adjusted.get_json()

    request_ids = []
    for _ in range(2):
        created = client.post(
            "/api/requests",
            headers=_auth(buyer_token),
            json={
                "operation_type": "collect",
                "product_id": product["id"],
                "quantity": 8,
                "expected_date": "2026-12-31",
            },
        )
        assert created.status_code == 201, created.get_json()
        request_ids.append(created.get_json()["request"]["id"])

    results = [None, None]
    barrier = threading.Barrier(2)

    def approve(index):
        with pg_app.app_context():
            thread_client = pg_app.test_client()
            barrier.wait()
            results[index] = thread_client.post(
                f"/api/admin/requests/{request_ids[index]}/approve",
                headers=_auth(admin_token),
                json={},
            )

    threads = [threading.Thread(target=approve, args=(0,)), threading.Thread(target=approve, args=(1,))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    statuses = sorted(response.status_code for response in results)
    assert statuses == [200, 409], [response.get_json() for response in results]

    stock = client.get(
        f"/api/admin/stock?level=product&product_id={product['id']}",
        headers=_auth(admin_token),
    ).get_json()["stock"][0]
    assert stock["physical_qty"] == 10
    assert stock["reserved_qty"] == 8
    assert stock["available_qty"] == 2
    assert stock["reserved_qty"] <= stock["physical_qty"]


def test_postgres_concurrent_bring_complete_is_idempotent(pg_app):
    client = pg_app.test_client()
    admin_token = _admin(client, pg_app)
    buyer_token = _register(client, "buyer.pgbring@example.test")
    sections = client.get("/api/admin/sections", headers=_auth(admin_token)).get_json()["sections"]
    section_id = next(item["id"] for item in sections if item["code"] == "fruit-vegetables")
    product = client.post(
        "/api/admin/products",
        headers=_auth(admin_token),
        json={"code": "pg-lemons", "name": "PG Lemons", "unit": "kg", "section_id": section_id},
    ).get_json()["product"]
    created = client.post(
        "/api/requests",
        headers=_auth(buyer_token),
        json={
            "operation_type": "bring",
            "product_id": product["id"],
            "quantity": 5,
            "expected_date": "2026-12-31",
        },
    )
    request_id = created.get_json()["request"]["id"]
    assert client.post(
        f"/api/admin/requests/{request_id}/approve",
        headers=_auth(admin_token),
        json={},
    ).status_code == 200
    assert client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=_auth(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "assigned_location": "PG-bay",
        },
    ).status_code == 200
    assert client.post(
        f"/api/admin/requests/{request_id}/start",
        headers=_auth(admin_token),
        json={},
    ).status_code == 200

    results = [None, None]
    barrier = threading.Barrier(2)

    def complete(index):
        with pg_app.app_context():
            thread_client = pg_app.test_client()
            barrier.wait()
            results[index] = thread_client.post(
                f"/api/admin/requests/{request_id}/complete",
                headers=_auth(admin_token),
                json={},
            )

    threads = [threading.Thread(target=complete, args=(0,)), threading.Thread(target=complete, args=(1,))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    codes = [response.status_code for response in results]
    assert 200 in codes
    assert all(code in {200, 400} for code in codes)
    stock = client.get(
        f"/api/admin/stock?level=product&product_id={product['id']}",
        headers=_auth(admin_token),
    ).get_json()["stock"][0]
    assert stock["physical_qty"] == 5
