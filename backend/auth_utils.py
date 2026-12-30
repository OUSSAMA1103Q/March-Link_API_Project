from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from models.user import User


def get_current_user():
    """Load the authenticated user. JWT identity is stored as a string."""
    identity = get_jwt_identity()
    if identity is None:
        return None
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None
    return User.query.get(user_id)


def require_active_user():
    """Return the current user, or a JSON error for missing/disabled accounts."""
    user = get_current_user()
    if not user:
        return None, (jsonify({"message": "User not found"}), 404)
    if not user.is_active:
        return None, (jsonify({"message": "Account is disabled"}), 403)
    return user, None


def admin_required(fn):
    """Require a valid JWT and the admin role. Other roles receive 403."""

    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user, error = require_active_user()
        if error:
            return error
        if user.role != "admin":
            return jsonify({"message": "Admin access required"}), 403
        return fn(*args, **kwargs)

    return wrapper
