import time
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

from authlib.jose import JsonWebKey, jwt

from conftest import auth_header, register_and_login

CLIENT_ID = "test-google-client-id.apps.googleusercontent.com"
CLIENT_SECRET = "test-google-client-secret"
REDIRECT_URI = "http://127.0.0.1:5000/api/auth/google/callback"


def _rsa_pair():
    key = JsonWebKey.generate_key("RSA", 2048, is_private=True)
    public = key.as_dict(is_private=False)
    public["use"] = "sig"
    public["alg"] = "RS256"
    return key, {"keys": [public]}


def _id_token(private_key, claims):
    kid = private_key.as_dict(is_private=False).get("kid")
    header = {"alg": "RS256"}
    if kid:
        header["kid"] = kid
    token = jwt.encode(header, claims, private_key)
    if isinstance(token, bytes):
        return token.decode("ascii")
    return token


def _claims(**overrides):
    now = int(time.time())
    payload = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": "google-sub-123",
        "email": "google.user@example.test",
        "email_verified": True,
        "name": "Google User",
        "nonce": "nonce-value",
        "iat": now,
        "exp": now + 3600,
    }
    payload.update(overrides)
    return payload


def _configure(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", CLIENT_ID)
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", CLIENT_SECRET)
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", REDIRECT_URI)
    monkeypatch.setenv("FRONTEND_URL", "http://127.0.0.1:8080")


def _start(client):
    response = client.get("/api/auth/google/start", follow_redirects=False)
    assert response.status_code == 302, response.get_data(as_text=True)
    location = response.headers["Location"]
    parsed = urlparse(location)
    query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
    return location, query


def _attempt(app, state):
    from models.oauth_login import OAuthLoginAttempt

    with app.app_context():
        row = OAuthLoginAttempt.query.filter_by(state=state).first()
        assert row is not None
        return {
            "state": row.state,
            "nonce": row.nonce,
            "code_verifier": row.code_verifier,
        }


def _mock_google(monkeypatch, id_token):
    monkeypatch.setattr(
        "resources.oauth.exchange_code",
        lambda code, code_verifier: {"id_token": id_token},
    )


def _callback(client, state, code="auth-code"):
    return client.get(
        f"/api/auth/google/callback?code={code}&state={state}",
        follow_redirects=False,
    )


def _ticket_from_redirect(response):
    assert response.status_code == 302
    location = response.headers["Location"]
    parsed = urlparse(location)
    fragment = parsed.fragment or ""
    query = fragment.split("?", 1)[1] if "?" in fragment else ""
    values = {key: items[0] for key, items in parse_qs(query).items()}
    return location, values


def test_google_start_uses_code_pkce_and_state(client, monkeypatch):
    _configure(monkeypatch)
    location, query = _start(client)
    assert location.startswith("https://accounts.google.com/o/oauth2/v2/auth")
    assert query["response_type"] == "code"
    assert query["client_id"] == CLIENT_ID
    assert query["redirect_uri"] == REDIRECT_URI
    assert query["code_challenge_method"] == "S256"
    assert query["code_challenge"]
    assert query["state"]
    assert query["nonce"]
    assert "openid" in query["scope"]
    assert "token" not in query["response_type"]
    assert CLIENT_SECRET not in location


def test_google_start_requires_configuration(client, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET", raising=False)
    response = client.get("/api/auth/google/start")
    assert response.status_code == 503
    assert response.get_json()["message"] == "Google sign-in is not configured"


def test_rejected_state_does_not_sign_in(client, app, monkeypatch):
    _configure(monkeypatch)
    _location, query = _start(client)
    called = {"exchange": False}

    def fail_exchange(code, code_verifier):
        called["exchange"] = True
        raise AssertionError("token exchange must not run for a bad state")

    monkeypatch.setattr("resources.oauth.exchange_code", fail_exchange)
    response = _callback(client, "not-the-stored-state")
    location, values = _ticket_from_redirect(response)
    assert "oauth_error=" in location
    assert "state is invalid" in values.get("oauth_error", "")
    assert called["exchange"] is False
    assert "ticket" not in values

    missing = client.get("/api/auth/google/callback?code=auth-code", follow_redirects=False)
    missing_location, missing_values = _ticket_from_redirect(missing)
    assert "state is missing" in missing_values.get("oauth_error", "")
    assert query["state"]


def test_missing_pkce_verifier_is_rejected(client, app, monkeypatch):
    _configure(monkeypatch)
    _location, query = _start(client)
    from db import db
    from models.oauth_login import OAuthLoginAttempt

    with app.app_context():
        attempt = OAuthLoginAttempt.query.filter_by(state=query["state"]).first()
        attempt.code_verifier = ""
        db.session.commit()

    called = {"exchange": False}

    def fail_exchange(code, code_verifier):
        called["exchange"] = True
        raise AssertionError("token exchange must not run without PKCE")

    monkeypatch.setattr("resources.oauth.exchange_code", fail_exchange)
    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    assert "PKCE verifier is missing" in values.get("oauth_error", "")
    assert called["exchange"] is False


def test_invalid_id_token_is_rejected(client, app, monkeypatch):
    _configure(monkeypatch)
    private_key, jwks = _rsa_pair()
    other_key, _other_jwks = _rsa_pair()
    _location, query = _start(client)
    attempt = _attempt(app, query["state"])

    bad_signature = _id_token(other_key, _claims(nonce=attempt["nonce"]))
    monkeypatch.setattr("oauth_google.fetch_jwks", lambda: jwks)
    _mock_google(monkeypatch, bad_signature)
    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    assert "ID token is invalid" in values.get("oauth_error", "")

    # A fresh start is required because the previous state was consumed.
    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    wrong_audience = _id_token(
        private_key, _claims(nonce=attempt["nonce"], aud="someone-else")
    )
    _mock_google(monkeypatch, wrong_audience)
    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    assert "ID token is invalid" in values.get("oauth_error", "")

    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    expired = _id_token(
        private_key,
        _claims(nonce=attempt["nonce"], exp=int(time.time()) - 120, iat=int(time.time()) - 180),
    )
    _mock_google(monkeypatch, expired)
    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    assert "ID token is invalid" in values.get("oauth_error", "")

    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    wrong_nonce = _id_token(private_key, _claims(nonce="different-nonce"))
    _mock_google(monkeypatch, wrong_nonce)
    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    assert "nonce" in values.get("oauth_error", "")


def test_new_google_user_must_choose_buyer_or_seller(client, app, monkeypatch):
    _configure(monkeypatch)
    private_key, jwks = _rsa_pair()
    monkeypatch.setattr("oauth_google.fetch_jwks", lambda: jwks)
    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    token = _id_token(private_key, _claims(nonce=attempt["nonce"]))
    _mock_google(monkeypatch, token)

    response = _callback(client, query["state"])
    location, values = _ticket_from_redirect(response)
    assert "/oauth/role" in location
    ticket = values["ticket"]

    from models.user import User

    with app.app_context():
        assert User.query.filter_by(email="google.user@example.test").first() is None

    refused = client.post(
        "/api/auth/google/complete",
        json={"ticket": ticket, "role": "admin"},
    )
    assert refused.status_code == 400
    assert "admin" in refused.get_json()["message"].lower()

    with app.app_context():
        assert User.query.filter_by(email="google.user@example.test").first() is None
        assert User.query.filter_by(role="admin").count() == 0

    created = client.post(
        "/api/auth/google/complete",
        json={"ticket": ticket, "role": "seller"},
    )
    assert created.status_code == 200, created.get_json()
    body = created.get_json()
    assert body["user"]["role"] == "seller"
    assert body["user"]["email"] == "google.user@example.test"
    me = client.get("/api/auth/me", headers=auth_header(body["access_token"]))
    assert me.status_code == 200
    assert me.get_json()["role"] == "seller"


def test_google_cannot_create_admin_even_if_role_is_forced(client, app, monkeypatch):
    _configure(monkeypatch)
    private_key, jwks = _rsa_pair()
    monkeypatch.setattr("oauth_google.fetch_jwks", lambda: jwks)
    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    token = _id_token(
        private_key,
        _claims(nonce=attempt["nonce"], email="admin.google@example.test", sub="admin-sub"),
    )
    _mock_google(monkeypatch, token)
    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    ticket = values["ticket"]

    for role in ("admin", "Admin", "ADMIN"):
        refused = client.post(
            "/api/auth/google/complete",
            json={"ticket": ticket, "role": role},
        )
        assert refused.status_code == 400

    from models.user import User

    with app.app_context():
        assert User.query.filter_by(email="admin.google@example.test").first() is None


def test_existing_password_account_is_not_taken_over_by_email(client, app, monkeypatch):
    _configure(monkeypatch)
    register_and_login(client, "owner@example.test", role="buyer")
    private_key, jwks = _rsa_pair()
    monkeypatch.setattr("oauth_google.fetch_jwks", lambda: jwks)
    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    token = _id_token(
        private_key,
        _claims(
            nonce=attempt["nonce"],
            email="owner@example.test",
            sub="attacker-google-sub",
            name="Other Person",
        ),
    )
    _mock_google(monkeypatch, token)

    response = _callback(client, query["state"])
    location, values = _ticket_from_redirect(response)
    assert "/oauth/link" in location
    assert "ticket" in values

    from models.user import User

    with app.app_context():
        user = User.query.filter_by(email="owner@example.test").first()
        assert user.google_sub is None
        assert user.role == "buyer"

    ticket = values["ticket"]
    no_password = client.post("/api/auth/google/link", json={"ticket": ticket})
    assert no_password.status_code == 400

    wrong = client.post(
        "/api/auth/google/link",
        json={"ticket": ticket, "email": "owner@example.test", "password": "wrong-password"},
    )
    assert wrong.status_code == 401

    session_try = client.post("/api/auth/google/session", json={"ticket": ticket})
    assert session_try.status_code == 400

    with app.app_context():
        user = User.query.filter_by(email="owner@example.test").first()
        assert user.google_sub is None

    linked = client.post(
        "/api/auth/google/link",
        json={"ticket": ticket, "email": "owner@example.test", "password": "TestPass-123"},
    )
    assert linked.status_code == 200, linked.get_json()
    assert linked.get_json()["user"]["email"] == "owner@example.test"

    with app.app_context():
        user = User.query.filter_by(email="owner@example.test").first()
        assert user.google_sub == "attacker-google-sub"


def test_linked_google_user_can_sign_in_again(client, app, monkeypatch):
    _configure(monkeypatch)
    private_key, jwks = _rsa_pair()
    monkeypatch.setattr("oauth_google.fetch_jwks", lambda: jwks)

    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    token = _id_token(
        private_key,
        _claims(nonce=attempt["nonce"], email="repeat.google@example.test", sub="repeat-sub"),
    )
    _mock_google(monkeypatch, token)
    first = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(first)
    created = client.post(
        "/api/auth/google/complete",
        json={"ticket": values["ticket"], "role": "buyer"},
    )
    assert created.status_code == 200, created.get_json()

    _location, query = _start(client)
    attempt = _attempt(app, query["state"])
    token = _id_token(
        private_key,
        _claims(nonce=attempt["nonce"], email="repeat.google@example.test", sub="repeat-sub"),
    )
    _mock_google(monkeypatch, token)
    again = _callback(client, query["state"])
    location, values = _ticket_from_redirect(again)
    assert "/oauth/complete" in location
    session = client.post("/api/auth/google/session", json={"ticket": values["ticket"]})
    assert session.status_code == 200, session.get_json()
    assert session.get_json()["user"]["role"] == "buyer"


def test_password_login_still_works_beside_google(client):
    token, user = register_and_login(client, "password.only@example.test", role="buyer")
    assert user["role"] == "buyer"
    me = client.get("/api/auth/me", headers=auth_header(token))
    assert me.status_code == 200


def test_expired_oauth_state_is_rejected(client, app, monkeypatch):
    _configure(monkeypatch)
    _location, query = _start(client)
    from db import db
    from models.oauth_login import OAuthLoginAttempt

    with app.app_context():
        attempt = OAuthLoginAttempt.query.filter_by(state=query["state"]).first()
        attempt.expires_at = datetime.utcnow() - timedelta(minutes=1)
        db.session.commit()

    response = _callback(client, query["state"])
    _location, values = _ticket_from_redirect(response)
    assert "expired" in values.get("oauth_error", "")
