"""Create or update a local admin account from environment variables.

ADMIN_EMAIL and ADMIN_PASSWORD must be set. No default password is stored in source.
The seed may create an account only when the email is unused, and may update an
account only when that email already belongs to an admin. It will not promote a
buyer or seller, and it will not replace that person's password.
"""

import os

from db import db
from models.user import User
from validation import EMAIL_MAX, FULL_NAME_MAX, ValidationError, require_email


def seed_admin_from_env():
    email_raw = (os.getenv("ADMIN_EMAIL") or "").strip()
    password = os.getenv("ADMIN_PASSWORD") or ""
    full_name = (os.getenv("ADMIN_FULL_NAME") or "Local Admin").strip() or "Local Admin"

    if not email_raw or not password:
        raise RuntimeError(
            "Set ADMIN_EMAIL and ADMIN_PASSWORD in the environment before seeding an admin."
        )

    try:
        email = require_email(email_raw)
    except ValidationError as exc:
        raise RuntimeError(str(exc.message)) from exc

    if len(email) > EMAIL_MAX:
        raise RuntimeError("ADMIN_EMAIL is too long.")

    if len(full_name) > FULL_NAME_MAX:
        full_name = full_name[:FULL_NAME_MAX]

    if len(password) < 8:
        raise RuntimeError("ADMIN_PASSWORD must be at least 8 characters.")

    user = User.query.filter_by(email=email).first()
    created = False
    if user:
        if user.role != "admin":
            raise RuntimeError(
                "ADMIN_EMAIL already belongs to a buyer or seller account. "
                "The seed will not change that account's role or password."
            )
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
