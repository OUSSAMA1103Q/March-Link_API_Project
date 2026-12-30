from datetime import datetime

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from auth_utils import require_active_user
from models.logistics_request import LogisticsRequest
from weather import fetch_daily_forecast

weather_bp = Blueprint("weather", __name__)


@weather_bp.route("/requests/<int:request_id>/weather", methods=["GET"])
@jwt_required()
def request_weather(request_id):
    """
    Forecast for a logistics request scheduled date
    ---
    tags:
      - Weather
    security:
      - Bearer: []
    description: >
      The request owner and an admin can read this forecast. The backend
      calls Open-Meteo with a timeout. No API key is used. If the call
      fails or the date is outside the forecast range, the response stays
      successful and includes available false plus a clear message.
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
    responses:
      200:
        description: Forecast, or a clear unavailable message
      400:
        description: The request has no scheduled date yet
      401:
        description: Missing or invalid token
      403:
        description: Account is disabled
      404:
        description: Request not found
    """
    user, error = require_active_user()
    if error:
        return error

    logistics_request = LogisticsRequest.query.get(request_id)
    if not logistics_request:
        return jsonify({"message": "Request not found"}), 404
    if user.role != "admin" and logistics_request.user_id != user.id:
        return jsonify({"message": "Request not found"}), 404

    target = logistics_request.assigned_date or logistics_request.expected_date
    if not target:
        return jsonify({"message": "This request has no date for a forecast"}), 400

    result = fetch_daily_forecast(target)
    result["request_id"] = logistics_request.id
    result["date_source"] = (
        "assigned_date" if logistics_request.assigned_date else "expected_date"
    )
    return jsonify(result), 200


@weather_bp.route("/weather", methods=["GET"])
@jwt_required()
def weather_for_date():
    """
    Forecast for one date at the approximate Bir El Kassaa center
    ---
    tags:
      - Weather
    security:
      - Bearer: []
    parameters:
      - in: query
        name: date
        type: string
        required: true
        description: YYYY-MM-DD
    responses:
      200:
        description: Forecast, or a clear unavailable message
      400:
        description: Missing or invalid date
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

    from flask import request

    raw = (request.args.get("date") or "").strip()
    if not raw:
        return jsonify({"message": "date is required as YYYY-MM-DD"}), 400
    try:
        target = datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"message": "date must be YYYY-MM-DD"}), 400

    return jsonify(fetch_daily_forecast(target)), 200
