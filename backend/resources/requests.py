from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from datetime import datetime
import uuid

from auth_utils import get_current_user
from db import db
from models.logistics_request import LogisticsRequest
from notify_utils import notify_request_owner

requests_bp = Blueprint("requests", __name__)


def generate_request_code():
    return f"ML-{datetime.utcnow().strftime('%y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


@requests_bp.route("", methods=["POST"])
@jwt_required()
def create_request():
    """
    Create a new logistics request
    ---
    tags:
      - Logistics Requests
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - operation_type
            - product_name
            - quantity
            - expected_date
          properties:
            operation_type:
              type: string
              enum: [bring, collect]
            product_name:
              type: string
            quantity:
              type: number
            unit:
              type: string
            expected_date:
              type: string
              format: date
            preferred_time_slot:
              type: string
            vehicle_plate:
              type: string
            vehicle_type:
              type: string
    responses:
      201:
        description: Request created
      400:
        description: Validation error
      401:
        description: Missing or invalid token
      404:
        description: User not found
    """
    data = request.get_json() or {}
    user = get_current_user()
    if not user:
        return jsonify({"message": "User not found"}), 404
    user_id = user.id

    required = ["operation_type", "product_name", "quantity", "expected_date"]
    if not all(k in data for k in required):
        return jsonify({"message": "Missing required fields"}), 400

    if data["operation_type"] not in ["bring", "collect"]:
        return jsonify({"message": "operation_type must be 'bring' or 'collect'"}), 400

    try:
        expected_date = datetime.strptime(data["expected_date"], "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"message": "expected_date must be YYYY-MM-DD"}), 400

    logistics_request = LogisticsRequest(
        request_code=generate_request_code(),
        user_id=user_id,
        operation_type=data["operation_type"],
        product_name=data["product_name"],
        quantity=float(data["quantity"]),
        unit=data.get("unit", "kg"),
        expected_date=expected_date,
        preferred_time_slot=data.get("preferred_time_slot"),
        vehicle_plate=data.get("vehicle_plate"),
        vehicle_type=data.get("vehicle_type"),
        status="submitted",
    )

    db.session.add(logistics_request)
    db.session.commit()

    return jsonify({
        "message": "Logistics request created",
        "request": logistics_request.to_dict()
    }), 201


@requests_bp.route("", methods=["GET"])
@jwt_required()
def list_my_requests():
    """
    List logistics requests of the current user
    ---
    tags:
      - Logistics Requests
    security:
      - Bearer: []
    responses:
      200:
        description: List of requests
      401:
        description: Missing or invalid token
      404:
        description: User not found
    """
    user = get_current_user()
    if not user:
        return jsonify({"message": "User not found"}), 404
    requests = LogisticsRequest.query.filter_by(user_id=user.id).order_by(LogisticsRequest.created_at.desc()).all()

    return jsonify({
        "count": len(requests),
        "requests": [r.to_dict() for r in requests]
    }), 200


@requests_bp.route("/<int:request_id>", methods=["GET"])
@jwt_required()
def get_request(request_id):
    """
    Get a single logistics request
    ---
    tags:
      - Logistics Requests
    security:
      - Bearer: []
    description: Owners can read their own request. Admins can read any request.
    responses:
      200:
        description: Request details
      401:
        description: Missing or invalid token
      404:
        description: Not found
    """
    user = get_current_user()
    if not user:
        return jsonify({"message": "User not found"}), 404

    logistics_request = LogisticsRequest.query.get(request_id)
    if not logistics_request:
        return jsonify({"message": "Request not found"}), 404
    if user.role != "admin" and logistics_request.user_id != user.id:
        return jsonify({"message": "Request not found"}), 404

    return jsonify(logistics_request.to_dict()), 200


@requests_bp.route("/<int:request_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_request(request_id):
    """
    Cancel a submitted logistics request
    ---
    tags:
      - Logistics Requests
    security:
      - Bearer: []
    description: >
      MVP assumption: only the request owner can cancel, and only while
      the request is still submitted. Another user's request is treated
      as not found. On success, status becomes cancelled and an unread
      notification is created for the owner.
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
    responses:
      200:
        description: Request cancelled
      400:
        description: Request is no longer submitted and cannot be cancelled
      401:
        description: Missing or invalid token
      404:
        description: Request not found, or it belongs to another user
    """
    user = get_current_user()
    if not user:
        return jsonify({"message": "User not found"}), 404

    logistics_request = LogisticsRequest.query.get(request_id)
    if not logistics_request or logistics_request.user_id != user.id:
        return jsonify({"message": "Request not found"}), 404

    if logistics_request.status != "submitted":
        return jsonify({
            "message": "Only submitted requests can be cancelled",
            "status": logistics_request.status,
        }), 400

    logistics_request.status = "cancelled"
    notify_request_owner(
        logistics_request,
        f"Your logistics request {logistics_request.request_code} was cancelled.",
    )
    db.session.commit()

    return jsonify({
        "message": "Logistics request cancelled",
        "request": logistics_request.to_dict(),
    }), 200
