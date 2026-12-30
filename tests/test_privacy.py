from conftest import register_and_login


GENERIC_REGISTER = "Unable to complete registration"
GENERIC_LOGIN = "Invalid email or password"


def _disable_user(app, email):
    from db import db
    from models.user import User

    with app.app_context():
        user = User.query.filter_by(email=email).first()
        user.is_active = False
        db.session.commit()


def test_duplicate_register_does_not_reveal_existing_email(client):
    payload = {
        "full_name": "Privacy Buyer",
        "email": "privacy.buyer@example.test",
        "password": "PrivacyPass-1",
        "role": "buyer",
    }
    created = client.post("/api/auth/register", json=payload)
    assert created.status_code == 201, created.get_json()

    duplicate = client.post("/api/auth/register", json=payload)
    assert duplicate.status_code == 400
    message = duplicate.get_json()["message"]
    assert message == GENERIC_REGISTER
    lowered = message.lower()
    assert "already" not in lowered
    assert "registered" not in lowered
    assert "exist" not in lowered
    assert "privacy.buyer@example.test" not in lowered


def test_new_register_still_succeeds(client):
    created = client.post(
        "/api/auth/register",
        json={
            "full_name": "Fresh Buyer",
            "email": "fresh.buyer@example.test",
            "password": "FreshPass-12",
            "role": "buyer",
        },
    )
    assert created.status_code == 201, created.get_json()
    assert created.get_json()["user"]["email"] == "fresh.buyer@example.test"


def test_disabled_login_wrong_password_stays_generic(client, app):
    register_and_login(client, "disabled.privacy@example.test")
    _disable_user(app, "disabled.privacy@example.test")

    wrong = client.post(
        "/api/auth/login",
        json={"email": "disabled.privacy@example.test", "password": "wrong-password"},
    )
    unknown = client.post(
        "/api/auth/login",
        json={"email": "nobody.privacy@example.test", "password": "wrong-password"},
    )
    assert wrong.status_code == 401
    assert unknown.status_code == 401
    assert wrong.get_json()["message"] == GENERIC_LOGIN
    assert unknown.get_json()["message"] == GENERIC_LOGIN
    combined = (wrong.get_json()["message"] + unknown.get_json()["message"]).lower()
    assert "disabled" not in combined
    assert "exist" not in combined


def test_disabled_login_correct_password_still_rejected(client, app):
    register_and_login(client, "disabled.correct@example.test")
    _disable_user(app, "disabled.correct@example.test")
    response = client.post(
        "/api/auth/login",
        json={"email": "disabled.correct@example.test", "password": "TestPass-123"},
    )
    assert response.status_code == 403
    assert response.get_json()["message"] == "Account is disabled"
