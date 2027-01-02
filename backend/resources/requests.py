from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from datetime import datetime
import uuid

from auth_utils import require_active_user
from db import db
from assignment import parse_optional_id
from models.logistics_request import LogisticsRequest
from models.product import Product
from notify_utils import notify_request_owner
from stock_service import StockError, apply_close_stock
from validation import (
    PRODUCT_NAME_MAX,
    TIME_SLOT_MAX,
    UNIT_MAX,
    VEHICLE_PLATE_MAX,
    VEHICLE_TYPE_MAX,
    ValidationError,
    json_object,
    optional_string,
    require_iso_date,
    require_quantity,
    require_string,
)

requests_bp = Blueprint("requests", __name__)


def generate_request_code():
    return f"ML-{datetime.utcnow().strftime('%y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def _json_body():
    try:
        return json_object(request.get_json(silent=True)), None
    except ValidationError as exc:
        return None, (jsonify({"message": exc.message}), 400)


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
            - quantity
            - expected_date
          properties:
            operation_type:
              type: string
              enum: [bring, collect]
            product_id:
              type: integer
              description: Optional catalogue product. Stock is tracked only when this is set. product_name may be omitted when product_id is set.
            product_name:
              type: string
              maxLength: 120
              description: Required unless product_id names an active catalogue product.
            quantity:
              type: number
              description: Finite number greater than 0
            unit:
              type: string
              maxLength: 20
            expected_date:
              type: string
              format: date
            preferred_time_slot:
              type: string
              maxLength: 50
            vehicle_plate:
              type: string
              maxLength: 30
            vehicle_type:
              type: string
              maxLength: 50
    responses:
      201:
        description: Request created
      400:
        description: Validation error
      401:
        description: Missing or invalid token
      403:
        description: Account is disabled
      404:
        description: User not found
    """
    user, error = require_active_user()
    if error:
        return error
    user_id = user.id

    data, body_error = _json_body()
    if body_error:
        return body_error

    required = ["operation_type", "quantity", "expected_date"]
    if not all(k in data for k in required):
        return jsonify({"message": "Missing required fields"}), 400
    if "product_name" not in data and "product_id" not in data:
        return jsonify({"message": "Missing required fields"}), 400

    catalogue_product = None
    try:
        operation_type = require_string(data.get("operation_type"), "operation_type", 20)
        product_id = parse_optional_id(data.get("product_id")) if "product_id" in data else None
        if product_id:
            catalogue_product = Product.query.get(product_id)
            if not catalogue_product or not catalogue_product.is_active:
                return jsonify({"message": "Catalogue product not found"}), 404
        if catalogue_product and "product_name" not in data:
            product_name = catalogue_product.name
        else:
            product_name = require_string(data.get("product_name"), "product_name", PRODUCT_NAME_MAX)
        quantity = require_quantity(data.get("quantity"))
        expected_date_raw = require_iso_date(data.get("expected_date"), "expected_date")
        unit = optional_string(data.get("unit"), "unit", UNIT_MAX) if "unit" in data else None
        if unit is None:
            unit = catalogue_product.unit if catalogue_product else "kg"
    except ValueError:
        return jsonify({"message": "product_id must be an integer"}), 400
    except ValidationError as extra_exc:
        return jsonify({"message": extra_exc.message}), 400

    try:
        preferred_time_slot = optional_string(
            data.get("preferred_time_slot"), "preferred_time_slot", TIME_SLOT_MAX
        )
        vehicle_plate = optional_string(data.get("vehicle_plate"), "vehicle_plate", VEHICLE_PLATE_MAX)
        vehicle_type = optional_string(data.get("vehicle_type"), "vehicle_type", VEHICLE_TYPE_MAX)
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400

    if operation_type not in ["bring", "collect"]:
        return jsonify({"message": "operation_type must be 'bring' or 'collect'"}), 400

    try:
        expected_date = datetime.strptime(expected_date_raw, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"message": "expected_date must be YYYY-MM-DD"}), 400

    logistics_request = LogisticsRequest(
        request_code=generate_request_code(),
        user_id=user_id,
        operation_type=operation_type,
        product_name=product_name,
        quantity=quantity,
        unit=unit,
        expected_date=expected_date,
        preferred_time_slot=preferred_time_slot,
        vehicle_plate=vehicle_plate,
        vehicle_type=vehicle_type,
        product_id=catalogue_product.id if catalogue_product else None,
        section_id=catalogue_product.section_id if catalogue_product else None,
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
      403:
        description: Account is disabled
      404:
        description: User not found
    """
    user, error = require_active_user()
    if error:
        return error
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
      403:
        description: Account is disabled
      404:
        description: Not found
    """
    user, error = require_active_user()
    if error:
        return error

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
      notification is created for the owner. A held catalogue collect
      reservation is released once.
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
      403:
        description: Account is disabled
      404:
        description: Request not found, or it belongs to another user
    """
    user, error = require_active_user()
    if error:
        return error

    logistics_request = LogisticsRequest.query.get(request_id)
    if not logistics_request or logistics_request.user_id != user.id:
        return jsonify({"message": "Request not found"}), 404

    if logistics_request.status != "submitted":
        return jsonify({
            "message": "Only submitted requests can be cancelled",
            "status": logistics_request.status,
        }), 400

    try:
        apply_close_stock(
            logistics_request,
            user.id,
            "Collect cancel released reserved stock",
        )
    except StockError as exc:
        db.session.rollback()
        payload = {"message": exc.message}
        payload.update(exc.payload)
        return jsonify(payload), exc.status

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
