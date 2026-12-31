"""Google OpenID Connect helpers for the authorization-code flow.

Google is the OAuth 2.0 authorization server (RFC 6749). This module starts
the authorization request with state and PKCE, exchanges the code on the
server, and verifies the ID token. It does not use the implicit flow.
"""

import base64
import hashlib
import os
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
from authlib.integrations.requests_client import OAuth2Session
from authlib.jose import JsonWebKey, jwt
from authlib.jose.errors import JoseError

GOOGLE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
GOOGLE_SCOPES = "openid email profile"

DEFAULT_REDIRECT_URI = "http://127.0.0.1:5000/api/auth/google/callback"
DEFAULT_FRONTEND_URL = "http://127.0.0.1:8080"

ATTEMPT_TTL = timedelta(minutes=10)
PENDING_TTL = timedelta(minutes=10)

_jwks_cache = {"expires_at": None, "keys": None}


class GoogleOAuthError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def google_client_id():
    return (os.getenv("GOOGLE_CLIENT_ID") or "").strip()


def google_client_secret():
    return (os.getenv("GOOGLE_CLIENT_SECRET") or "").strip()


def google_oauth_configured():
    return bool(google_client_id() and google_client_secret())


def redirect_uri():
    value = (os.getenv("GOOGLE_REDIRECT_URI") or "").strip()
    return value or DEFAULT_REDIRECT_URI


def frontend_url():
    value = (os.getenv("FRONTEND_URL") or "").strip().rstrip("/")
    return value or DEFAULT_FRONTEND_URL


def new_secret(length=32):
    return secrets.token_urlsafe(length)


def pkce_challenge(code_verifier):
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def ticket_hash(ticket):
    return hashlib.sha256(ticket.encode("utf-8")).hexdigest()


def authorization_url(state, nonce, code_verifier):
    """Build the Google authorization request (RFC 6749 section 4.1.1)."""
    if not google_oauth_configured():
        raise GoogleOAuthError("Google sign-in is not configured", 503)
    if not code_verifier:
        raise GoogleOAuthError("PKCE verifier is missing", 400)

    client = OAuth2Session(
        google_client_id(),
        google_client_secret(),
        scope=GOOGLE_SCOPES,
        redirect_uri=redirect_uri(),
        code_challenge_method="S256",
    )
    uri, _returned_state = client.create_authorization_url(
        GOOGLE_AUTHORIZATION_ENDPOINT,
        state=state,
        code_verifier=code_verifier,
        nonce=nonce,
        response_type="code",
    )
    return uri


def exchange_code(code, code_verifier):
    """Exchange the authorization code, sending the PKCE verifier."""
    if not code_verifier:
        raise GoogleOAuthError("PKCE verifier is missing", 400)
    if not google_oauth_configured():
        raise GoogleOAuthError("Google sign-in is not configured", 503)

    client = OAuth2Session(
        google_client_id(),
        google_client_secret(),
        scope=GOOGLE_SCOPES,
        redirect_uri=redirect_uri(),
        code_challenge_method="S256",
    )
    try:
        token = client.fetch_token(
            GOOGLE_TOKEN_ENDPOINT,
            grant_type="authorization_code",
            code=code,
            code_verifier=code_verifier,
        )
    except Exception as exc:
        raise GoogleOAuthError("Google token exchange failed", 401) from exc
    if not token or not token.get("id_token"):
        raise GoogleOAuthError("Google did not return an ID token", 401)
    return token


def fetch_jwks():
    now = datetime.utcnow()
    cached_until = _jwks_cache["expires_at"]
    if _jwks_cache["keys"] is not None and cached_until and cached_until > now:
        return _jwks_cache["keys"]
    try:
        response = requests.get(GOOGLE_JWKS_URI, timeout=10)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        raise GoogleOAuthError("Could not load Google signing keys", 503) from exc
    keys = payload.get("keys") if isinstance(payload, dict) else None
    if not keys:
        raise GoogleOAuthError("Google signing keys were empty", 503)
    _jwks_cache["keys"] = payload
    _jwks_cache["expires_at"] = now + timedelta(hours=1)
    return payload


def _email_verified(value):
    if value is True:
        return True
    if isinstance(value, str) and value.strip().lower() == "true":
        return True
    return False


def verify_id_token(id_token, nonce, jwks=None):
    """Verify a Google ID token and return the identity claims.

    Checks signature, issuer, audience, expiry, issued-at, subject, and nonce.
    """
    if not id_token or not isinstance(id_token, str):
        raise GoogleOAuthError("ID token is missing", 401)
    if not nonce:
        raise GoogleOAuthError("Nonce is missing", 401)

    key_set = JsonWebKey.import_key_set(jwks or fetch_jwks())
    claims_options = {
        "iss": {"essential": True, "values": list(GOOGLE_ISSUERS)},
        "aud": {"essential": True, "value": google_client_id()},
        "exp": {"essential": True},
        "iat": {"essential": True},
        "sub": {"essential": True},
    }
    try:
        claims = jwt.decode(id_token, key_set, claims_options=claims_options)
        claims.validate(leeway=60)
    except JoseError as exc:
        raise GoogleOAuthError("ID token is invalid", 401) from exc
    except Exception as exc:
        raise GoogleOAuthError("ID token is invalid", 401) from exc

    token_nonce = claims.get("nonce")
    if not token_nonce:
        raise GoogleOAuthError("ID token nonce does not match", 401)
    token_nonce = str(token_nonce)
    expected_nonce = str(nonce)
    if len(token_nonce) != len(expected_nonce) or not secrets.compare_digest(
        token_nonce, expected_nonce
    ):
        raise GoogleOAuthError("ID token nonce does not match", 401)

    subject = claims.get("sub")
    email = claims.get("email")
    if not subject or not isinstance(subject, str):
        raise GoogleOAuthError("ID token is missing a subject", 401)
    if not email or not isinstance(email, str):
        raise GoogleOAuthError("Google did not return an email", 401)
    if not _email_verified(claims.get("email_verified")):
        raise GoogleOAuthError("Google email is not verified", 401)

    full_name = claims.get("name") or email.split("@")[0]
    if not isinstance(full_name, str) or not full_name.strip():
        full_name = email.split("@")[0]

    return {
        "sub": subject.strip(),
        "email": email.strip().lower(),
        "full_name": full_name.strip()[:120],
        "email_verified": True,
    }


def frontend_redirect(path, **params):
    query = urlencode({key: value for key, value in params.items() if value is not None})
    target = f"{frontend_url()}/#{path}"
    if query:
        target = f"{target}?{query}"
    return target


def attempt_expiry():
    return datetime.utcnow() + ATTEMPT_TTL


def pending_expiry():
    return datetime.utcnow() + PENDING_TTL
