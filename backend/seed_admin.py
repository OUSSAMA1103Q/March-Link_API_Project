"""Create or update a local admin account from environment variables.

ADMIN_EMAIL and ADMIN_PASSWORD must be set. No default password is stored in source.
"""

import os

from db import db
from models.user import User


def seed_admin_from_env():
    email = (os.getenv("ADMIN_EMAIL") or "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD") or ""
    full_name = (os.getenv("ADMIN_FULL_NAME") or "Local Admin").strip() or "Local Admin"

    if not email or not password:
        raise RuntimeError(
            "Set ADMIN_EMAIL and ADMIN_PASSWORD in the environment before seeding an admin."
        )

    if len(password) < 8:
        raise RuntimeError("ADMIN_PASSWORD must be at least 8 characters.")

    user = User.query.filter_by(email=email).first()
    created = False
    if user:
        user.full_name = full_name
        user.role = "admin"
        user.is_active = True
        user.set_password(password)
    else:
        user = User(
            full_name=full_name,
            email=email,
            role="admin",
            is_active=True,
        )
        user.set_password(password)
        db.session.add(user)
        created = True

    db.session.commit()
    return user, created
