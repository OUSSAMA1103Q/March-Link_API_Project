"""In-memory rate limits for login and register.

Limits are per client IP and per endpoint. They are high enough for one
Postman collection run, and low enough to slow rapid password guessing.

The counters live in process memory. A local `flask run` process shares
one set of counters. Vercel can run several instances, and each instance
keeps its own counters, so the limit is not shared across the deployment.
The current schema has no login-attempt table that can store these
counters without a new table, so this file is left unchanged for hosting.
"""

from collections import defaultdict, deque
from threading import Lock
from time import time

from flask import jsonify, request

LOGIN_LIMIT = 20
REGISTER_LIMIT = 20
WINDOW_SECONDS = 15 * 60

_hits = defaultdict(deque)
_lock = Lock()


def reset_rate_limits():
    """Clear recorded attempts. Used by tests."""
    with _lock:
        _hits.clear()


def _client_ip():
    return request.remote_addr or "unknown"


def allow_request(bucket, limit, window_seconds=WINDOW_SECONDS):
    """Return True when this client may proceed, otherwise False."""
    now = time()
    key = (bucket, _client_ip())
    with _lock:
        stamps = _hits[key]
        cutoff = now - window_seconds
        while stamps and stamps[0] <= cutoff:
            stamps.popleft()
        if len(stamps) >= limit:
            return False
        stamps.append(now)
        return True


def rate_limit_response():
    return jsonify({
        "message": "Too many attempts. Wait a few minutes and try again.",
    }), 429


def enforce_login_limit():
    if not allow_request("login", LOGIN_LIMIT):
        return rate_limit_response()
    return None


def enforce_register_limit():
    if not allow_request("register", REGISTER_LIMIT):
        return rate_limit_response()
    return None
