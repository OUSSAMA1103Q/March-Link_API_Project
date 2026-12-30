"""Server-side input checks. Invalid values return a message, never a 500."""

import math
import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

FULL_NAME_MAX = 120
EMAIL_MAX = 120
PHONE_MAX = 30
ROLE_MAX = 20
PASSWORD_MIN = 8
PASSWORD_MAX = 128

PRODUCT_NAME_MAX = 120
UNIT_MAX = 20
TIME_SLOT_MAX = 50
VEHICLE_PLATE_MAX = 30
VEHICLE_TYPE_MAX = 50
LOCATION_MAX = 100
HABATA_TEAM_MAX = 100
ADMIN_NOTES_MAX = 2000
REJECTION_REASON_MAX = 2000
STATUS_FILTER_MAX = 30


class ValidationError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


def json_object(data):
    """Accept a JSON object. Missing body is treated as empty."""
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValidationError("JSON body must be an object")
    return data


def require_string(value, field, max_length, *, required=True, allow_blank=False):
    if value is None:
        if required:
            raise ValidationError(f"{field} is required")
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string")
    text = value.strip()
    if not text:
        if required and not allow_blank:
            raise ValidationError(f"{field} is required")
        if not allow_blank:
            return None
        return ""
    if len(text) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters")
    return text


def optional_string(value, field, max_length):
    if value is None:
        return None
    return require_string(value, field, max_length, required=False)


def require_email(value):
    email = require_string(value, "email", EMAIL_MAX)
    email = email.lower()
    if not EMAIL_PATTERN.match(email):
        raise ValidationError("email must be a valid email address")
    return email


def require_password(value, *, enforce_min=True):
    if value is None:
        raise ValidationError("password is required")
    if not isinstance(value, str):
        raise ValidationError("password must be a string")
    if value == "":
        raise ValidationError("password is required")
    if len(value) > PASSWORD_MAX:
        raise ValidationError(f"password must be at most {PASSWORD_MAX} characters")
    if enforce_min and len(value) < PASSWORD_MIN:
        raise ValidationError(f"password must be at least {PASSWORD_MIN} characters")
    return value


def require_quantity(value):
    if isinstance(value, bool) or value is None:
        raise ValidationError("quantity must be a finite number greater than 0")
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValidationError("quantity must be a finite number greater than 0")
        try:
            number = float(text)
        except ValueError:
            raise ValidationError("quantity must be a finite number greater than 0")
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        raise ValidationError("quantity must be a finite number greater than 0")
    if not math.isfinite(number) or number <= 0:
        raise ValidationError("quantity must be a finite number greater than 0")
    return number


def require_iso_date(value, field):
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be YYYY-MM-DD")
    return value.strip()
