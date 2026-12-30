from datetime import datetime

from flask import Blueprint, jsonify, request

from auth_utils import admin_required
from holidays import check_tunisia_holiday

holidays_bp = Blueprint("holidays", __name__)


@holidays_bp.route("/holidays", methods=["GET"])
@admin_required
def holiday_warning():
    """
    Warn when a date is a Tunisian public holiday (admin only)
    ---
    tags:
      - Holidays
    security:
      - Bearer: []
    description: >
      Calls the public Nager.Date calendar for Tunisia. No API key is used.
      A holiday date returns a warning that names the holiday. Scheduling
      is not blocked. This does not claim that the market is closed.
      If the holiday API fails, the response stays successful and includes
      a clear message so the admin can still schedule.
    parameters:
      - in: query
        name: date
        type: string
        required: true
        description: YYYY-MM-DD
    responses:
      200:
        description: Holiday warning, no holiday, or a clear calendar failure message
      400:
        description: Missing or invalid date
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
    """
    raw = (request.args.get("date") or "").strip()
    if not raw:
        return jsonify({"message": "date is required as YYYY-MM-DD"}), 400
    try:
        target = datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"message": "date must be YYYY-MM-DD"}), 400
    return jsonify(check_tunisia_holiday(target)), 200
