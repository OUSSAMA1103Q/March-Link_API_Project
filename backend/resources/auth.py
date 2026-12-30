from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required

from auth_utils import get_current_user
from db import db
from models.user import User

auth_bp = Blueprint("auth", __name__)

PUBLIC_REGISTER_ROLES = {"buyer", "seller"}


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
            email:
              type: string
            phone:
              type: string
            password:
              type: string
            role:
              type: string
              enum: [buyer, seller]
              default: buyer
              description: Public registration accepts only buyer or seller. Admin is rejected.
    responses:
      201:
        description: User created
      400:
        description: Missing fields, invalid role, admin role, or email already exists
    """
    data = request.get_json() or {}

    required = ["full_name", "email", "password"]
    if not all(k in data for k in required):
        return jsonify({"message": "Missing required fields"}), 400

    role = (data.get("role") or "buyer").strip().lower()
    if role == "admin":
        return jsonify({"message": "Admin accounts cannot be created through public registration"}), 400
    if role not in PUBLIC_REGISTER_ROLES:
        return jsonify({"message": "role must be buyer or seller"}), 400

    if User.query.filter_by(email=data["email"].lower().strip()).first():
        return jsonify({"message": "Email already registered"}), 400

    user = User(
        full_name=data["full_name"],
        email=data["email"].lower().strip(),
        phone=data.get("phone"),
        role=role,
    )
    user.set_password(data["password"])

    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "User created", "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Login and receive JWT token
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
            - email
            - password
          properties:
            email:
              type: string
            password:
              type: string
    responses:
      200:
        description: Login successful
      400:
        description: Email and password required
      401:
        description: Invalid credentials
      403:
        description: Account is disabled
    """
    data = request.get_json() or {}

    if not data.get("email") or not data.get("password"):
        return jsonify({"message": "Email and password required"}), 400

    user = User.query.filter_by(email=data["email"].lower().strip()).first()

    if not user or not user.check_password(data["password"]):
        return jsonify({"message": "Invalid email or password"}), 401

    if not user.is_active:
        return jsonify({"message": "Account is disabled"}), 403

    token = create_access_token(identity=str(user.id))

    return jsonify({
        "access_token": token,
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
        description: Missing or invalid token
      404:
        description: User not found
    """
    user = get_current_user()

    if not user:
        return jsonify({"message": "User not found"}), 404

    return jsonify(user.to_dict()), 200
