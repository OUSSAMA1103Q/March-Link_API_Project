"""Runtime security settings for secrets, JWT lifetime, and CORS.

The API refuses to start when SECRET_KEY or JWT_SECRET_KEY is missing, blank,
or still set to a known development default. Access tokens expire after a
fixed number of hours.
"""

import os
from datetime import timedelta

# Known development fallbacks that must never be used at runtime.
_UNSAFE_SECRETS = frozenset({"dev-secret", "jwt-secret"})

JWT_ACCESS_TOKEN_HOURS = 8
JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=JWT_ACCESS_TOKEN_HOURS)

DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:8080",
    "http://localhost:8080",
)


class InsecureSecretError(RuntimeError):
    """Raised when a required secret is missing, blank, or a known default."""


def _clean_secret(value):
    if value is None:
        return ""
    return str(value).strip()


def require_secret(name):
    """Return a usable secret or raise InsecureSecretError.

    The error names the variable. It does not echo the value.
    """
    raw = os.getenv(name)
    value = _clean_secret(raw)
    if not value:
        raise InsecureSecretError(
            f"{name} must be set to a non-empty value before the API can start."
        )
    if value in _UNSAFE_SECRETS:
        raise InsecureSecretError(
            f"{name} is set to a known development default and cannot be used."
        )
    return value


def require_app_secrets():
    """Load SECRET_KEY and JWT_SECRET_KEY or refuse to continue."""
    return require_secret("SECRET_KEY"), require_secret("JWT_SECRET_KEY")


def cors_origins():
    """Local frontend origins plus optional CORS_ORIGINS for a later host.

    CORS_ORIGINS is a comma-separated list. A wildcard is ignored so the API
    never falls back to allowing every origin.
    """
    origins = list(DEFAULT_CORS_ORIGINS)
    extra = os.getenv("CORS_ORIGINS") or ""
    for item in extra.split(","):
        origin = item.strip().rstrip("/")
        if not origin or origin == "*":
            continue
        if origin not in origins:
            origins.append(origin)
    return origins
