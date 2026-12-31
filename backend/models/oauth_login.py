from datetime import datetime

from db import db


class OAuthLoginAttempt(db.Model):
    """One in-progress Google authorization request.

    The state, nonce, and PKCE verifier stay on the server. The browser only
    carries the state back from Google.
    """

    __tablename__ = "oauth_login_attempts"

    id = db.Column(db.Integer, primary_key=True)
    state = db.Column(db.String(128), unique=True, nullable=False, index=True)
    nonce = db.Column(db.String(128), nullable=False)
    code_verifier = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    consumed_at = db.Column(db.DateTime)


class OAuthPendingLogin(db.Model):
    """Verified Google identity waiting for a role choice or account link.

    The raw ticket is returned to the browser once. Only its hash is stored.
    """

    __tablename__ = "oauth_pending_logins"

    id = db.Column(db.Integer, primary_key=True)
    ticket_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    purpose = db.Column(db.String(20), nullable=False)  # register, link, session
    google_sub = db.Column(db.String(255), nullable=False, index=True)
    email = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    consumed_at = db.Column(db.DateTime)
