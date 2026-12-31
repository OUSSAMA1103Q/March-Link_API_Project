"""Google OpenID Connect login routes.

The browser starts at /api/auth/google/start. Google redirects back to
/api/auth/google/callback. A verified identity never receives a MarchéLink
JWT until the account rules below succeed.
"""

from datetime import datetime
import secrets

from flask import Blueprint, jsonify, redirect, request
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from db import db
from models.oauth_login import OAuthLoginAttempt, OAuthPendingLogin
from models.user import User
from oauth_google import (
    GoogleOAuthError,
    attempt_expiry,
    authorization_url,
    exchange_code,
    frontend_redirect,
    google_oauth_configured,
    new_secret,
    pending_expiry,
    ticket_hash,
    verify_id_token,
)
from security_config import JWT_ACCESS_TOKEN_HOURS, require_app_secrets
from validation import (
    ROLE_MAX,
    ValidationError,
    json_object,
    require_email,
    require_password,
    require_string,
)

oauth_bp = Blueprint("oauth", __name__)

PUBLIC_GOOGLE_ROLES = {"buyer", "seller"}
LINK_REQUIRED = (
    "This Google account matches an existing MarchéLink account. "
    "Sign in with that account's email and password to link Google. "
    "Google login does not take over an account from the email alone."
)
ADMIN_REFUSED = "Google sign-in cannot create an admin account"


def _json_body():
    try:
        return json_object(request.get_json(silent=True)), None
    except ValidationError as exc:
        return None, (jsonify({"message": exc.message}), 400)


def _redirect_error(message):
    return redirect(frontend_redirect("/login", oauth_error=message))


def _issue_session(user):
    token = create_access_token(identity=str(user.id))
    return {
        "access_token": token,
        "expires_in_hours": JWT_ACCESS_TOKEN_HOURS,
        "user": user.to_dict(),
    }


def _create_pending(purpose, identity, user_id=None):
    ticket = new_secret(32)
    pending = OAuthPendingLogin(
        ticket_hash=ticket_hash(ticket),
        purpose=purpose,
        google_sub=identity["sub"],
        email=identity["email"],
        full_name=identity["full_name"],
        user_id=user_id,
        expires_at=pending_expiry(),
    )
    db.session.add(pending)
    db.session.commit()
    return ticket


def _load_pending(ticket, purpose):
    if not ticket or not isinstance(ticket, str):
        return None, (jsonify({"message": "Google sign-in ticket is required"}), 400)
    pending = OAuthPendingLogin.query.filter_by(ticket_hash=ticket_hash(ticket)).first()
    if not pending or pending.consumed_at is not None:
        return None, (jsonify({"message": "Google sign-in ticket is invalid or already used"}), 400)
    if pending.expires_at < datetime.utcnow():
        return None, (jsonify({"message": "Google sign-in ticket has expired"}), 400)
    if pending.purpose != purpose:
        return None, (jsonify({"message": "Google sign-in ticket cannot be used for this step"}), 400)
    return pending, None


def _consume(pending):
    pending.consumed_at = datetime.utcnow()


@oauth_bp.route("/google/start", methods=["GET"])
def google_start():
    """
    Start Google sign-in with the authorization code flow
    ---
    tags:
      - Authentication
    description: >
      Redirects the browser to Google. The request uses response_type=code,
      a random state, a nonce, and PKCE with S256. The implicit flow is not used.
    responses:
      302:
        description: Redirect to Google
      503:
        description: Google client ID or client secret is not configured
    """
    if not google_oauth_configured():
        return jsonify({"message": "Google sign-in is not configured"}), 503

    state = new_secret(24)
    nonce = new_secret(24)
    code_verifier = new_secret(48)
    attempt = OAuthLoginAttempt(
        state=state,
        nonce=nonce,
        code_verifier=code_verifier,
        expires_at=attempt_expiry(),
    )
    db.session.add(attempt)
    db.session.commit()

    try:
        uri = authorization_url(state, nonce, code_verifier)
    except GoogleOAuthError as exc:
        return jsonify({"message": exc.message}), exc.status
    return redirect(uri)


@oauth_bp.route("/google/callback", methods=["GET"])
def google_callback():
    """
    Google authorization callback
    ---
    tags:
      - Authentication
    description: >
      Validates state, exchanges the code with the stored PKCE verifier,
      and verifies the ID token. An existing password account is not signed
      in from the Google email alone.
    responses:
      302:
        description: Redirect back to the frontend
    """
    if request.args.get("error"):
        return _redirect_error("Google sign-in was cancelled or denied")

    state = (request.args.get("state") or "").strip()
    code = (request.args.get("code") or "").strip()
    if not state:
        return _redirect_error("Google sign-in state is missing")
    if not code:
        return _redirect_error("Google authorization code is missing")

    attempt = OAuthLoginAttempt.query.filter_by(state=state).first()
    if not attempt or attempt.consumed_at is not None:
        return _redirect_error("Google sign-in state is invalid")
    if attempt.expires_at < datetime.utcnow():
        return _redirect_error("Google sign-in state has expired")
    if not attempt.code_verifier:
        return _redirect_error("PKCE verifier is missing")

    attempt.consumed_at = datetime.utcnow()
    db.session.commit()

    try:
        token = exchange_code(code, attempt.code_verifier)
        identity = verify_id_token(token.get("id_token"), attempt.nonce)
    except GoogleOAuthError as exc:
        return _redirect_error(exc.message)

    linked = User.query.filter_by(google_sub=identity["sub"]).first()
    if linked:
        if not linked.is_active:
            return _redirect_error("Account is disabled")
        ticket = _create_pending("session", identity, user_id=linked.id)
        return redirect(frontend_redirect("/oauth/complete", ticket=ticket))

    existing = User.query.filter_by(email=identity["email"]).first()
    if existing:
        # Same email is not proof of ownership. Require the existing password.
        ticket = _create_pending("link", identity, user_id=existing.id)
        return redirect(frontend_redirect("/oauth/link", ticket=ticket))

    ticket = _create_pending("register", identity)
    return redirect(frontend_redirect("/oauth/role", ticket=ticket))


@oauth_bp.route("/google/session", methods=["POST"])
def google_session():
    """
    Exchange a one-time Google session ticket for a JWT
    ---
    tags:
      - Authentication
    responses:
      200:
        description: Login successful
      400:
        description: Ticket missing, invalid, or expired
    """
    try:
        require_app_secrets()
    except RuntimeError:
        return jsonify({"message": "Authentication is not configured"}), 503

    data, error = _json_body()
    if error:
        return error
    pending, error = _load_pending(data.get("ticket"), "session")
    if error:
        return error

    user = User.query.get(pending.user_id) if pending.user_id else None
    if not user or user.google_sub != pending.google_sub:
        return jsonify({"message": "Google sign-in ticket is invalid or already used"}), 400
    if not user.is_active:
        return jsonify({"message": "Account is disabled"}), 403

    _consume(pending)
    db.session.commit()
    return jsonify(_issue_session(user)), 200


@oauth_bp.route("/google/complete", methods=["POST"])
def google_complete():
    """
    Finish Google registration after choosing buyer or seller
    ---
    tags:
      - Authentication
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [ticket, role]
          properties:
            ticket:
              type: string
            role:
              type: string
              enum: [buyer, seller]
    responses:
      200:
        description: Account created and signed in
      400:
        description: Missing role, admin role, or invalid ticket
    """
    try:
        require_app_secrets()
    except RuntimeError:
        return jsonify({"message": "Authentication is not configured"}), 503

    data, error = _json_body()
    if error:
        return error
    pending, error = _load_pending(data.get("ticket"), "register")
    if error:
        return error

    try:
        role = require_string(data.get("role"), "role", ROLE_MAX).lower()
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400

    if role == "admin":
        return jsonify({"message": ADMIN_REFUSED}), 400
    if role not in PUBLIC_GOOGLE_ROLES:
        return jsonify({"message": "role must be buyer or seller"}), 400

    if User.query.filter_by(google_sub=pending.google_sub).first():
        return jsonify({"message": "This Google account is already linked"}), 400
    if User.query.filter_by(email=pending.email).first():
        return jsonify({"message": LINK_REQUIRED}), 409

    user = User(
        full_name=pending.full_name,
        email=pending.email,
        role=role,
        google_sub=pending.google_sub,
        is_active=True,
    )
    # Google-only accounts get an unknown password hash. Password login stays closed
    # until the person sets a password through a later flow, which this MVP does not add.
    user.set_password(secrets.token_urlsafe(32))

    _consume(pending)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": "Unable to complete Google registration"}), 400

    return jsonify(_issue_session(user)), 200


@oauth_bp.route("/google/link", methods=["POST"])
def google_link():
    """
    Link Google to an existing account after proving the password
    ---
    tags:
      - Authentication
    description: >
      The signed-in Google identity is linked only when the caller also
      proves the existing account password. Matching email alone is refused.
    responses:
      200:
        description: Account linked and signed in
      401:
        description: Password proof failed
      409:
        description: Account is already linked to a different Google subject
    """
    try:
        require_app_secrets()
    except RuntimeError:
        return jsonify({"message": "Authentication is not configured"}), 503

    data, error = _json_body()
    if error:
        return error
    pending, error = _load_pending(data.get("ticket"), "link")
    if error:
        return error

    try:
        email = require_email(data.get("email"))
        password = require_password(data.get("password"), enforce_min=False)
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400

    user = User.query.get(pending.user_id) if pending.user_id else None
    if not user or user.email != pending.email or email != user.email:
        return jsonify({"message": "Invalid email or password"}), 401
    if not user.check_password(password):
        return jsonify({"message": "Invalid email or password"}), 401
    if not user.is_active:
        return jsonify({"message": "Account is disabled"}), 403
    if user.google_sub and user.google_sub != pending.google_sub:
        return jsonify({"message": "This account is already linked to a different Google account"}), 409

    already = User.query.filter_by(google_sub=pending.google_sub).first()
    if already and already.id != user.id:
        return jsonify({"message": "This Google account is already linked"}), 409

    user.google_sub = pending.google_sub
    _consume(pending)
    db.session.commit()
    return jsonify(_issue_session(user)), 200
