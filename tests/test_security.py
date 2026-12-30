import json
import os
import subprocess
import sys
from datetime import timedelta

from conftest import auth_header, login, register_and_login, seed_admin
from rate_limit import LOGIN_LIMIT, REGISTER_LIMIT


BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _disable_user(app, email):
    from db import db
    from models.user import User

    with app.app_context():
        user = User.query.filter_by(email=email).first()
        user.is_active = False
        db.session.commit()


def test_startup_refuses_missing_blank_and_default_secrets(tmp_path):
    cases = [
        {},
        {"SECRET_KEY": "   ", "JWT_SECRET_KEY": "local-jwt-secret-value"},
        {"SECRET_KEY": "local-secret-value", "JWT_SECRET_KEY": ""},
        {"SECRET_KEY": "dev-secret", "JWT_SECRET_KEY": "local-jwt-secret-value"},
        {"SECRET_KEY": "local-secret-value", "JWT_SECRET_KEY": "jwt-secret"},
    ]
    for extra in cases:
        env = os.environ.copy()
        env.pop("SECRET_KEY", None)
        env.pop("JWT_SECRET_KEY", None)
        env.update(extra)
        env["DATABASE_URL"] = "sqlite:///" + str(tmp_path / "refuse.db")
        env["PYTHONPATH"] = BACKEND
        result = subprocess.run(
            [sys.executable, "-c", "import app"],
            cwd=str(tmp_path),
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0, extra
        combined = (result.stdout or "") + (result.stderr or "")
        assert "SECRET_KEY" in combined or "JWT_SECRET_KEY" in combined


def test_login_token_has_finite_expiry(client, app):
    token, _user = register_and_login(client, "expiry.buyer@example.test")
    from flask_jwt_extended import decode_token

    with app.app_context():
        payload = decode_token(token)
    assert "exp" in payload
    assert payload["exp"] > payload["iat"]
    lifetime = payload["exp"] - payload["iat"]
    assert lifetime == int(timedelta(hours=8).total_seconds())


def test_expired_token_is_rejected(client, app):
    _token, user = register_and_login(client, "expired.buyer@example.test")
    from flask_jwt_extended import create_access_token

    with app.app_context():
        expired = create_access_token(
            identity=str(user["id"]),
            expires_delta=timedelta(seconds=-1),
        )
    response = client.get("/api/auth/me", headers=auth_header(expired))
    assert response.status_code == 401


def test_cors_allows_local_frontend_and_blocks_other_origins(client):
    allowed = client.get("/", headers={"Origin": "http://127.0.0.1:8080"})
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://127.0.0.1:8080"

    localhost = client.get("/", headers={"Origin": "http://localhost:8080"})
    assert localhost.headers.get("Access-Control-Allow-Origin") == "http://localhost:8080"

    blocked = client.get("/", headers={"Origin": "https://evil.example"})
    assert blocked.headers.get("Access-Control-Allow-Origin") != "https://evil.example"
    assert blocked.headers.get("Access-Control-Allow-Origin") != "*"


def test_login_and_register_are_rate_limited(client):
    for index in range(REGISTER_LIMIT):
        response = client.post(
            "/api/auth/register",
            json={"email": f"missing.{index}@example.test"},
        )
        assert response.status_code == 400
    blocked_register = client.post(
        "/api/auth/register",
        json={"email": "missing.blocked@example.test"},
    )
    assert blocked_register.status_code == 429

    for _ in range(LOGIN_LIMIT):
        response = client.post(
            "/api/auth/login",
            json={"email": "nobody@example.test", "password": "wrong-password"},
        )
        assert response.status_code == 401
    blocked_login = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.test", "password": "wrong-password"},
    )
    assert blocked_login.status_code == 429


def test_disabled_account_is_rejected_on_authenticated_routes(client, app):
    admin_email, admin_password = seed_admin(app, "admin.disabled@example.test")
    admin_token = login(client, admin_email, admin_password)
    buyer_token, buyer = register_and_login(client, "buyer.disabled@example.test")

    created = client.post(
        "/api/requests",
        headers=auth_header(buyer_token),
        json={
            "operation_type": "bring",
            "product_name": "Tomatoes",
            "quantity": 12,
            "expected_date": "2026-12-31",
        },
    )
    assert created.status_code == 201
    request_id = created.get_json()["request"]["id"]

    notes = client.get("/api/notifications", headers=auth_header(buyer_token))
    assert notes.status_code == 200

    _disable_user(app, "buyer.disabled@example.test")
    _disable_user(app, admin_email)

    buyer_paths = [
        ("GET", "/api/auth/me", None),
        ("GET", "/api/requests", None),
        ("GET", f"/api/requests/{request_id}", None),
        ("POST", f"/api/requests/{request_id}/cancel", {}),
        ("POST", "/api/requests", {
            "operation_type": "bring",
            "product_name": "Onions",
            "quantity": 3,
            "expected_date": "2026-12-31",
        }),
        ("GET", "/api/notifications", None),
        ("GET", "/api/buildings", None),
        ("GET", f"/api/requests/{request_id}/weather", None),
        ("GET", "/api/weather?date=2026-12-31", None),
    ]
    for method, path, body in buyer_paths:
        response = client.open(
            path,
            method=method,
            headers=auth_header(buyer_token),
            json=body,
        )
        assert response.status_code == 403, (path, response.get_json())
        assert response.get_json()["message"] == "Account is disabled"

    admin_paths = [
        ("GET", "/api/auth/me", None),
        ("GET", "/api/admin/requests", None),
        ("GET", "/api/habata", None),
        ("GET", "/api/admin/buildings", None),
        ("GET", "/api/admin/holidays?date=2026-12-31", None),
    ]
    for method, path, body in admin_paths:
        response = client.open(
            path,
            method=method,
            headers=auth_header(admin_token),
            json=body,
        )
        assert response.status_code == 403, (path, response.get_json())
        assert response.get_json()["message"] == "Account is disabled"


def test_admin_seed_does_not_promote_buyer_or_replace_password(client, app, monkeypatch):
    created = client.post(
        "/api/auth/register",
        json={
            "full_name": "Existing Buyer",
            "email": "taken.admin@example.test",
            "password": "BuyerPass-123",
            "role": "buyer",
        },
    )
    assert created.status_code == 201

    monkeypatch.setenv("ADMIN_EMAIL", "taken.admin@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPass-999")
    monkeypatch.setenv("ADMIN_FULL_NAME", "Hijack Admin")

    from seed_admin import seed_admin_from_env
    from models.user import User

    with app.app_context():
        try:
            seed_admin_from_env()
            raised = False
        except RuntimeError:
            raised = True
        assert raised
        user = User.query.filter_by(email="taken.admin@example.test").first()
        assert user.role == "buyer"
        assert user.full_name == "Existing Buyer"
        assert user.check_password("BuyerPass-123")
        assert not user.check_password("AdminPass-999")

    still_buyer = client.post(
        "/api/auth/login",
        json={"email": "taken.admin@example.test", "password": "BuyerPass-123"},
    )
    assert still_buyer.status_code == 200
    assert still_buyer.get_json()["user"]["role"] == "buyer"


def test_admin_seed_can_update_existing_admin(app, monkeypatch):
    seed_admin(app, "keep.admin@example.test")
    monkeypatch.setenv("ADMIN_EMAIL", "keep.admin@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "UpdatedAdmin-1")
    monkeypatch.setenv("ADMIN_FULL_NAME", "Updated Admin")

    from seed_admin import seed_admin_from_env
    from models.user import User

    with app.app_context():
        user, created = seed_admin_from_env()
        assert created is False
        stored = User.query.filter_by(email="keep.admin@example.test").first()
        assert stored.role == "admin"
        assert stored.full_name == "Updated Admin"
        assert stored.check_password("UpdatedAdmin-1")


def test_register_validation_returns_400(client):
    short = client.post(
        "/api/auth/register",
        json={
            "full_name": "Short Pass",
            "email": "short.pass@example.test",
            "password": "1234567",
            "role": "buyer",
        },
    )
    assert short.status_code == 400

    bad_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Bad Email",
            "email": "not-an-email",
            "password": "LongEnough-1",
            "role": "buyer",
        },
    )
    assert bad_email.status_code == 400

    long_name = client.post(
        "/api/auth/register",
        json={
            "full_name": "N" * 121,
            "email": "long.name@example.test",
            "password": "LongEnough-1",
            "role": "buyer",
        },
    )
    assert long_name.status_code == 400

    typed = client.post(
        "/api/auth/register",
        json={
            "full_name": 12,
            "email": "typed@example.test",
            "password": "LongEnough-1",
            "role": "buyer",
        },
    )
    assert typed.status_code == 400

    missing = client.post(
        "/api/auth/register",
        json={"email": "missing.fields@example.test"},
    )
    assert missing.status_code == 400
    assert missing.get_json()["message"] == "Missing required fields"

    admin = client.post(
        "/api/auth/register",
        json={
            "full_name": "Public Admin",
            "email": "public.admin@example.test",
            "password": "LongEnough-1",
            "role": "admin",
        },
    )
    assert admin.status_code == 400
    assert "Admin" in admin.get_json()["message"]


def test_request_validation_returns_400_not_500(client):
    token, _user = register_and_login(client, "validate.buyer@example.test")
    headers = auth_header(token)

    zero = client.post(
        "/api/requests",
        headers=headers,
        json={
            "operation_type": "bring",
            "product_name": "Tomatoes",
            "quantity": 0,
            "expected_date": "2026-12-31",
        },
    )
    assert zero.status_code == 400

    negative = client.post(
        "/api/requests",
        headers=headers,
        json={
            "operation_type": "bring",
            "product_name": "Tomatoes",
            "quantity": -4,
            "expected_date": "2026-12-31",
        },
    )
    assert negative.status_code == 400

    nan_response = client.post(
        "/api/requests",
        headers=headers,
        data=json.dumps({
            "operation_type": "bring",
            "product_name": "Tomatoes",
            "quantity": float("nan"),
            "expected_date": "2026-12-31",
        }),
        content_type="application/json",
    )
    assert nan_response.status_code == 400

    typed = client.post(
        "/api/requests",
        headers=headers,
        json={
            "operation_type": "bring",
            "product_name": 99,
            "quantity": 10,
            "expected_date": "2026-12-31",
        },
    )
    assert typed.status_code == 400

    long_product = client.post(
        "/api/requests",
        headers=headers,
        json={
            "operation_type": "bring",
            "product_name": "P" * 121,
            "quantity": 10,
            "expected_date": "2026-12-31",
        },
    )
    assert long_product.status_code == 400

    bad_date = client.post(
        "/api/requests",
        headers=headers,
        json={
            "operation_type": "bring",
            "product_name": "Tomatoes",
            "quantity": 10,
            "expected_date": 20261231,
        },
    )
    assert bad_date.status_code == 400


def test_admin_reason_type_returns_400(client, app):
    admin_email, admin_password = seed_admin(app, "admin.validate@example.test")
    admin_token = login(client, admin_email, admin_password)
    buyer_token, _buyer = register_and_login(client, "buyer.validate@example.test")
    created = client.post(
        "/api/requests",
        headers=auth_header(buyer_token),
        json={
            "operation_type": "collect",
            "product_name": "Peppers",
            "quantity": 5,
            "expected_date": "2026-12-31",
        },
    )
    request_id = created.get_json()["request"]["id"]
    rejected = client.post(
        f"/api/admin/requests/{request_id}/reject",
        headers=auth_header(admin_token),
        json={"reason": 12},
    )
    assert rejected.status_code == 400


def test_cross_user_request_and_notification_stay_hidden(client, app):
    admin_email, admin_password = seed_admin(app, "admin.iso@example.test")
    admin_token = login(client, admin_email, admin_password)
    buyer_token, _buyer = register_and_login(client, "buyer.iso@example.test")
    seller_token, _seller = register_and_login(
        client, "seller.iso@example.test", role="seller"
    )
    created = client.post(
        "/api/requests",
        headers=auth_header(buyer_token),
        json={
            "operation_type": "bring",
            "product_name": "Tomatoes",
            "quantity": 8,
            "expected_date": "2026-12-31",
        },
    )
    request_id = created.get_json()["request"]["id"]
    hidden = client.get(
        f"/api/requests/{request_id}", headers=auth_header(seller_token)
    )
    assert hidden.status_code == 404

    approved = client.post(
        f"/api/admin/requests/{request_id}/approve",
        headers=auth_header(admin_token),
        json={},
    )
    assert approved.status_code == 200
    buyer_notes = client.get("/api/notifications", headers=auth_header(buyer_token))
    note_id = buyer_notes.get_json()["notifications"][0]["id"]
    stolen = client.post(
        f"/api/notifications/{note_id}/read",
        headers=auth_header(seller_token),
        json={},
    )
    assert stolen.status_code == 404


def test_passwords_are_hashed(client, app):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Hash User",
            "email": "hash.user@example.test",
            "password": "HashPass-123",
            "role": "buyer",
        },
    )
    from models.user import User

    with app.app_context():
        user = User.query.filter_by(email="hash.user@example.test").first()
        assert user.password_hash != "HashPass-123"
        assert user.check_password("HashPass-123")


def test_python_app_does_not_enable_debug():
    source = open(os.path.join(BACKEND, "app.py"), encoding="utf-8").read()
    assert "debug=True" not in source
    assert "debug=False" in source


def test_admin_role_comes_from_database(client, app):
    buyer_token, _buyer = register_and_login(client, "buyer.role@example.test")
    forbidden = client.get("/api/admin/requests", headers=auth_header(buyer_token))
    assert forbidden.status_code == 403
