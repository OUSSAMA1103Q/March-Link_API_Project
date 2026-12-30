from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required
from sqlalchemy.exc import IntegrityError

from auth_utils import require_active_user
from db import db
from models.user import User
from rate_limit import enforce_login_limit, enforce_register_limit
from security_config import JWT_ACCESS_TOKEN_HOURS, require_app_secrets
from validation import (
    FULL_NAME_MAX,
    PHONE_MAX,
    ROLE_MAX,
    ValidationError,
    json_object,
    optional_string,
    require_email,
    require_password,
    require_string,
)

auth_bp = Blueprint("auth", __name__)

PUBLIC_REGISTER_ROLES = {"buyer", "seller"}
# Generic on purpose: do not reveal whether the email is already registered.
REGISTER_UNAVAILABLE = "Unable to complete registration"


def _json_body():
    try:
        return json_object(request.get_json(silent=True)), None
    except ValidationError as exc:
        return None, (jsonify({"message": exc.message}), 400)


@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Register a new buyer or seller account
    ---
    tags:
      - Authentication
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - full_name
            - email
            - password
          properties:
            full_name:
              type: string
              maxLength: 120
            email:
              type: string
              maxLength: 120
            phone:
              type: string
              maxLength: 30
            password:
              type: string
              minLength: 8
              maxLength: 128
            role:
              type: string
              enum: [buyer, seller]
              default: buyer
              description: Public registration accepts only buyer or seller. Admin is rejected.
    responses:
      201:
        description: User created
      400:
        description: Missing or invalid fields, invalid role, admin role, or registration could not be completed
      429:
        description: Too many register attempts from this client
    """
    limited = enforce_register_limit()
    if limited:
        return limited

    data, error = _json_body()
    if error:
        return error

    required = ["full_name", "email", "password"]
    if not all(k in data for k in required):
        return jsonify({"message": "Missing required fields"}), 400

    try:
        full_name = require_string(data.get("full_name"), "full_name", FULL_NAME_MAX)
        email = require_email(data.get("email"))
        password = require_password(data.get("password"))
        phone = optional_string(data.get("phone"), "phone", PHONE_MAX)
        role_raw = data.get("role")
        if role_raw is None or role_raw == "":
            role = "buyer"
        else:
            role = require_string(role_raw, "role", ROLE_MAX).lower()
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400

    if role == "admin":
        return jsonify({"message": "Admin accounts cannot be created through public registration"}), 400
    if role not in PUBLIC_REGISTER_ROLES:
        return jsonify({"message": "role must be buyer or seller"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"message": REGISTER_UNAVAILABLE}), 400

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        role=role,
    )
    user.set_password(password)

    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": REGISTER_UNAVAILABLE}), 400

    return jsonify({"message": "User created", "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Login and receive JWT token
    ---
    tags:
      - Authentication
    description: >
      Returns a JWT access token that expires after 8 hours.
      Login is limited to 20 attempts per IP per 15 minutes.
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
            password:
              type: string
    responses:
      200:
        description: Login successful. The access token expires after 8 hours.
      400:
        description: Email and password required, or invalid field types
      401:
        description: Invalid credentials
      403:
        description: Account is disabled
      429:
        description: Too many login attempts from this client
      503:
        description: Authentication secrets are not configured
    """
    limited = enforce_login_limit()
    if limited:
        return limited

    try:
        require_app_secrets()
    except RuntimeError:
        return jsonify({"message": "Authentication is not configured"}), 503

    data, error = _json_body()
    if error:
        return error

    email_raw = data.get("email")
    password = data.get("password")
    if email_raw in (None, "") or password in (None, ""):
        return jsonify({"message": "Email and password required"}), 400
    if not isinstance(email_raw, str):
        return jsonify({"message": "email must be a string"}), 400
    if not isinstance(password, str):
        return jsonify({"message": "password must be a string"}), 400

    email = email_raw.lower().strip()
    if not email:
        return jsonify({"message": "Email and password required"}), 400

    user = User.query.filter_by(email=email).first()

    # Check the password before is_active so a wrong password cannot reveal
    # that the account exists or is disabled.
    if not user or not user.check_password(password):
        return jsonify({"message": "Invalid email or password"}), 401

    if not user.is_active:
        return jsonify({"message": "Account is disabled"}), 403

    token = create_access_token(identity=str(user.id))

    return jsonify({
        "access_token": token,
        "expires_in_hours": JWT_ACCESS_TOKEN_HOURS,
        "user": user.to_dict()
    }), 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    """
    Get current user information
    ---
    tags:
      - Authentication
    security:
      - Bearer: []
    responses:
      200:
        description: Current user
      401:
        description: Missing, invalid, or expired token
      403:
        description: Account is disabled
      404:
        description: User not found
    """
    user, error = require_active_user()
    if error:
        return error

    return jsonify(user.to_dict()), 200
