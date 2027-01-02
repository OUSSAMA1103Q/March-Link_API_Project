from datetime import datetime

from flask import Blueprint, jsonify, request

from assignment import (
    building_unavailable_error,
    habata_unavailable_error,
    occupy_building,
    occupy_habata,
    parse_optional_id,
    release_building,
    release_habata,
    release_request_resources,
    resolve_building,
    resolve_habata,
)
from auth_utils import admin_required, get_current_user
from db import db
from models.logistics_request import LogisticsRequest
from models.product import Product
from stock_service import StockError, apply_approve_stock, apply_close_stock, apply_complete_stock, lock_request
from holidays import check_tunisia_holiday
from notify_utils import notify_request_owner
from validation import (
    ADMIN_NOTES_MAX,
    HABATA_TEAM_MAX,
    LOCATION_MAX,
    REJECTION_REASON_MAX,
    STATUS_FILTER_MAX,
    TIME_SLOT_MAX,
    ValidationError,
    json_object,
    optional_string,
    require_iso_date,
    require_string,
)

admin_bp = Blueprint("admin", __name__)

# Assumption for this MVP: only these transitions are allowed.
# Real Bir El Kassaa review and scheduling rules still need validation.
APPROVABLE_STATUSES = {"submitted"}
REJECTABLE_STATUSES = {"submitted"}
ASSIGNABLE_STATUSES = {"approved", "scheduled"}
STARTABLE_STATUSES = {"scheduled"}
COMPLETABLE_STATUSES = {"in_progress"}
BLOCKED_PROGRESS_STATUSES = {"rejected", "cancelled"}


def _get_request_or_404(request_id, for_update=False):
    logistics_request = lock_request(request_id) if for_update else LogisticsRequest.query.get(request_id)
    if not logistics_request:
        return None, (jsonify({"message": "Request not found"}), 404)
    return logistics_request, None


def _stock_error_response(exc):
    db.session.rollback()
    payload = {"message": exc.message}
    payload.update(exc.payload)
    return jsonify(payload), exc.status


def _actor_id():
    user = get_current_user()
    return user.id if user else None


def _link_catalogue_product(logistics_request, data):
    if "product_id" not in data:
        return None
    try:
        product_id = parse_optional_id(data.get("product_id"))
    except ValueError:
        return jsonify({"message": "product_id must be an integer"}), 400
    if not product_id:
        logistics_request.product_id = None
        logistics_request.section_id = None
        return None
    product = Product.query.get(product_id)
    if not product or not product.is_active:
        return jsonify({"message": "Catalogue product not found"}), 404
    logistics_request.product_id = product.id
    logistics_request.section_id = product.section_id
    if not logistics_request.unit:
        logistics_request.unit = product.unit
    return None


def _normalized_text(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError("text fields must be strings")
    text = value.strip()
    return text or None


def _json_body(silent=False):
    try:
        raw = request.get_json(silent=silent)
        return json_object(raw), None
    except ValidationError as exc:
        return None, (jsonify({"message": exc.message}), 400)


def _schedule_conflict(logistics_request, assigned_date, assigned_time_slot, assigned_location):
    """Return another scheduled request that already holds this slot, or None.

    MVP assumption: uniqueness applies only when a location is set, and only
    among requests whose status is currently scheduled.
    """
    location = _normalized_text(assigned_location)
    if not location:
        return None

    slot = _normalized_text(assigned_time_slot)
    candidates = LogisticsRequest.query.filter(
        LogisticsRequest.id != logistics_request.id,
        LogisticsRequest.status == "scheduled",
        LogisticsRequest.assigned_date == assigned_date,
    ).all()
    for other in candidates:
        if _normalized_text(other.assigned_time_slot) == slot and _normalized_text(
            other.assigned_location
        ) == location:
            return other
    return None


def _progress_blocked_response(logistics_request, action_label):
    if logistics_request.status in BLOCKED_PROGRESS_STATUSES:
        return jsonify({
            "message": (
                "Rejected or cancelled requests cannot enter in_progress or completed"
            ),
            "status": logistics_request.status,
        }), 400
    return jsonify({
        "message": action_label,
        "status": logistics_request.status,
    }), 400


@admin_bp.route("/requests", methods=["GET"])
@admin_required
def list_all_requests():
    """
    List all logistics requests (admin only)
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: query
        name: status
        type: string
        required: false
        description: Optional status filter (submitted, approved, scheduled, rejected, ...)
    responses:
      200:
        description: All logistics requests
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
    """
    query = LogisticsRequest.query
    status = request.args.get("status")
    if status:
        try:
            status = require_string(status, "status", STATUS_FILTER_MAX)
        except ValidationError as exc:
            return jsonify({"message": exc.message}), 400
        query = query.filter_by(status=status)

    items = query.order_by(LogisticsRequest.created_at.desc()).all()
    return jsonify({
        "count": len(items),
        "requests": [item.to_dict() for item in items],
    }), 200


@admin_bp.route("/requests/<int:request_id>", methods=["GET"])
@admin_required
def get_any_request(request_id):
    """
    Get any logistics request by id (admin only)
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
    responses:
      200:
        description: Request details
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
      404:
        description: Not found
    """
    logistics_request, error = _get_request_or_404(request_id)
    if error:
        return error
    return jsonify(logistics_request.to_dict()), 200


@admin_bp.route("/requests/<int:request_id>/approve", methods=["POST"])
@admin_required
def approve_request(request_id):
    """
    Approve a submitted logistics request (admin only)
    ---
    tags:
      - Admin
    description: >
      On success, an unread notification is created for the request owner.
      An optional product_id links an active catalogue product. A catalogue
      collect request reserves available stock. If available stock is short,
      approval returns 409 and the request stays submitted.
    security:
      - Bearer: []
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
      - in: body
        name: body
        required: false
        schema:
          type: object
          properties:
            admin_notes:
              type: string
            product_id:
              type: integer
              description: Optional catalogue product to track stock for this request
    responses:
      200:
        description: Request approved
      400:
        description: Request cannot be approved from its current status
      409:
        description: Collect approval blocked because available stock is insufficient
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
      404:
        description: Not found
    """
    logistics_request, error = _get_request_or_404(request_id, for_update=True)
    if error:
        return error

    if logistics_request.status not in APPROVABLE_STATUSES:
        return jsonify({
            "message": "Only submitted requests can be approved",
            "status": logistics_request.status,
        }), 400

    data, body_error = _json_body(silent=True)
    if body_error:
        return body_error
    if "admin_notes" in data:
        try:
            logistics_request.admin_notes = optional_string(
                data.get("admin_notes"), "admin_notes", ADMIN_NOTES_MAX
            )
        except ValidationError as exc:
            return jsonify({"message": exc.message}), 400
    link_error = _link_catalogue_product(logistics_request, data)
    if link_error:
        return link_error

    try:
        apply_approve_stock(logistics_request, _actor_id())
    except StockError as exc:
        return _stock_error_response(exc)

    logistics_request.status = "approved"
    logistics_request.rejection_reason = None
    notify_request_owner(
        logistics_request,
        f"Your logistics request {logistics_request.request_code} was approved.",
    )
    db.session.commit()

    return jsonify({
        "message": "Logistics request approved",
        "request": logistics_request.to_dict(),
    }), 200


@admin_bp.route("/requests/<int:request_id>/reject", methods=["POST"])
@admin_required
def reject_request(request_id):
    """
    Reject a submitted logistics request with a reason (admin only)
    ---
    tags:
      - Admin
    description: >
      On success, an unread notification is created for the request owner.
      A held catalogue collect reservation is released once.
    security:
      - Bearer: []
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - reason
          properties:
            reason:
              type: string
              description: Rejection reason stored on the request
            admin_notes:
              type: string
    responses:
      200:
        description: Request rejected
      400:
        description: Missing reason or request cannot be rejected
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
      404:
        description: Not found
    """
    logistics_request, error = _get_request_or_404(request_id, for_update=True)
    if error:
        return error

    if logistics_request.status not in REJECTABLE_STATUSES:
        return jsonify({
            "message": "Only submitted requests can be rejected",
            "status": logistics_request.status,
        }), 400

    data, body_error = _json_body()
    if body_error:
        return body_error
    try:
        if "reason" not in data or data.get("reason") in (None, ""):
            return jsonify({"message": "Rejection reason is required"}), 400
        reason = require_string(data.get("reason"), "reason", REJECTION_REASON_MAX)
        admin_notes = None
        if "admin_notes" in data:
            admin_notes = optional_string(
                data.get("admin_notes"), "admin_notes", ADMIN_NOTES_MAX
            )
    except ValidationError as exc:
        if "reason" in data and not isinstance(data.get("reason"), str):
            return jsonify({"message": exc.message}), 400
        if str(exc.message).startswith("reason"):
            return jsonify({"message": "Rejection reason is required"}), 400
        return jsonify({"message": exc.message}), 400

    logistics_request.rejection_reason = reason
    if "admin_notes" in data:
        logistics_request.admin_notes = admin_notes
    try:
        apply_close_stock(
            logistics_request,
            _actor_id(),
            "Collect reject released reserved stock",
        )
    except StockError as exc:
        return _stock_error_response(exc)
    logistics_request.status = "rejected"
    notify_request_owner(
        logistics_request,
        (
            f"Your logistics request {logistics_request.request_code} was rejected. "
            f"Reason: {reason}"
        ),
    )
    db.session.commit()

    return jsonify({
        "message": "Logistics request rejected",
        "request": logistics_request.to_dict(),
    }), 200


@admin_bp.route("/requests/<int:request_id>/assign", methods=["POST"])
@admin_required
def assign_request(request_id):
    """
    Assign schedule and resources to an approved request (admin only)
    ---
    tags:
      - Admin
    description: >
      On success, status becomes scheduled and an unread notification is
      created for the request owner. Re-assigning an already scheduled
      request also creates another notification.
      MVP assumption: two scheduled requests cannot share the same
      assigned_date, assigned_time_slot, and assigned_location when a
      location is set. That conflict returns 409.
      Compatibility: assigned_location and assigned_habata_team may still
      be sent as free text, matching existing Postman checks.
      Catalog assignment: send building_id and/or habata_id. A building
      must be available and is held exclusively until the request is
      completed or reassigned. A habata team must be on duty. Workload
      counts scheduled and in-progress jobs. A null max_concurrent_jobs
      does not invent a one-job cap. An unavailable building, an off-duty
      habata team, or a habata team at its configured cap returns 409.
      Buyers and sellers cannot choose a building.
      If the assigned date is a Tunisian public holiday, the response
      still succeeds and includes a warning that names the holiday.
      Scheduling is not blocked, and the warning does not claim the
      market is closed. If the holiday calendar cannot be loaded, the
      assign still succeeds and the response includes a clear message.
    security:
      - Bearer: []
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - assigned_date
            - assigned_time_slot
          properties:
            assigned_date:
              type: string
              format: date
              description: Assigned arrival date (YYYY-MM-DD)
            assigned_time_slot:
              type: string
              description: Assigned time slot
            assigned_location:
              type: string
              description: Location or container. Free text remains accepted.
            assigned_habata_team:
              type: string
              description: Handling team (habata) name. Free text remains accepted.
            building_id:
              type: integer
              description: Placeholder building id from the catalog
            habata_id:
              type: integer
              description: Fake habata team id from the catalog
            admin_notes:
              type: string
    responses:
      200:
        description: Schedule and resources assigned; status becomes scheduled
      400:
        description: Validation error or request cannot be scheduled
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
      404:
        description: Not found
      409:
        description: Date/time/location conflict, unavailable building, off-duty habata team, or habata team at its configured cap
    """
    logistics_request, error = _get_request_or_404(request_id)
    if error:
        return error

    if logistics_request.status == "rejected":
        return jsonify({
            "message": "Rejected requests cannot be scheduled",
            "status": logistics_request.status,
        }), 400

    if logistics_request.status not in ASSIGNABLE_STATUSES:
        return jsonify({
            "message": "Only approved requests can be scheduled",
            "status": logistics_request.status,
        }), 400

    data, body_error = _json_body()
    if body_error:
        return body_error
    assigned_date_raw = data.get("assigned_date")
    try:
        assigned_time_slot = _normalized_text(data.get("assigned_time_slot"))
    except ValidationError:
        return jsonify({"message": "assigned_time_slot must be a string"}), 400

    if not assigned_date_raw or not assigned_time_slot:
        return jsonify({
            "message": "assigned_date and assigned_time_slot are required to schedule a request",
        }), 400

    try:
        assigned_date_raw = require_iso_date(assigned_date_raw, "assigned_date")
        assigned_time_slot = require_string(
            assigned_time_slot, "assigned_time_slot", TIME_SLOT_MAX
        )
        assigned_date = datetime.strptime(assigned_date_raw, "%Y-%m-%d").date()
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    except ValueError:
        return jsonify({"message": "assigned_date must be YYYY-MM-DD"}), 400

    try:
        building_id = parse_optional_id(data.get("building_id")) if "building_id" in data else None
        habata_id = parse_optional_id(data.get("habata_id")) if "habata_id" in data else None
    except ValueError:
        return jsonify({"message": "building_id and habata_id must be integers"}), 400

    building = None
    habata = None
    if "building_id" in data:
        building, building_error = resolve_building(building_id)
        if building_error:
            return jsonify(building_error[0]), building_error[1]
        if building is None:
            return jsonify({"message": "building_id is required when provided"}), 400
        unavailable = building_unavailable_error(building, logistics_request)
        if unavailable:
            return jsonify(unavailable[0]), unavailable[1]

    if "habata_id" in data:
        habata, habata_error = resolve_habata(habata_id)
        if habata_error:
            return jsonify(habata_error[0]), habata_error[1]
        if habata is None:
            return jsonify({"message": "habata_id is required when provided"}), 400
        unavailable = habata_unavailable_error(habata, logistics_request)
        if unavailable:
            return jsonify(unavailable[0]), unavailable[1]

    try:
        if building:
            assigned_location = f"Placeholder {building.building}"
        elif "assigned_location" in data:
            assigned_location = optional_string(
                data.get("assigned_location"), "assigned_location", LOCATION_MAX
            )
        else:
            assigned_location = _normalized_text(logistics_request.assigned_location)
        assigned_habata_team = None
        if "assigned_habata_team" in data and not habata:
            assigned_habata_team = optional_string(
                data.get("assigned_habata_team"), "assigned_habata_team", HABATA_TEAM_MAX
            )
        admin_notes = None
        if "admin_notes" in data:
            admin_notes = optional_string(
                data.get("admin_notes"), "admin_notes", ADMIN_NOTES_MAX
            )
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400

    conflict = _schedule_conflict(
        logistics_request, assigned_date, assigned_time_slot, assigned_location
    )
    if conflict:
        return jsonify({
            "message": (
                "Another scheduled request already uses this date, time slot, and location"
            ),
            "conflict_request_id": conflict.id,
            "assigned_date": assigned_date.isoformat(),
            "assigned_time_slot": assigned_time_slot,
            "assigned_location": assigned_location,
        }), 409

    previous_building_id = logistics_request.assigned_building_id
    previous_habata_id = logistics_request.assigned_habata_id

    logistics_request.assigned_date = assigned_date
    logistics_request.assigned_time_slot = assigned_time_slot
    if building:
        if previous_building_id and previous_building_id != building.id:
            release_building(previous_building_id)
        logistics_request.assigned_building_id = building.id
        logistics_request.assigned_location = assigned_location
        occupy_building(building)
    elif "assigned_location" in data:
        logistics_request.assigned_location = assigned_location
    if habata:
        if previous_habata_id and previous_habata_id != habata.id:
            release_habata(previous_habata_id)
        logistics_request.assigned_habata_id = habata.id
        logistics_request.assigned_habata_team = habata.name
        occupy_habata(habata)
    elif "assigned_habata_team" in data:
        logistics_request.assigned_habata_team = assigned_habata_team
    if "admin_notes" in data:
        logistics_request.admin_notes = admin_notes

    logistics_request.status = "scheduled"
    schedule_bits = [
        f"date {assigned_date.isoformat()}",
        f"time slot {assigned_time_slot}",
    ]
    if logistics_request.assigned_location:
        schedule_bits.append(f"location {logistics_request.assigned_location}")
    if logistics_request.assigned_building_id and building:
        schedule_bits.append(f"building {building.building}")
    if logistics_request.assigned_habata_team:
        schedule_bits.append(f"habata team {logistics_request.assigned_habata_team}")
    if habata:
        schedule_bits.append(f"habata phone {habata.phone}")
    notify_request_owner(
        logistics_request,
        (
            f"Your logistics request {logistics_request.request_code} was scheduled "
            f"({', '.join(schedule_bits)})."
        ),
    )
    db.session.commit()

    holiday = check_tunisia_holiday(assigned_date)
    payload = {
        "message": "Logistics request scheduled",
        "request": logistics_request.to_dict(),
        "holiday_warning": holiday,
    }
    if holiday.get("is_public_holiday") and holiday.get("message"):
        payload["warning"] = holiday["message"]
    elif holiday.get("available") is False and holiday.get("message"):
        payload["warning"] = holiday["message"]
    return jsonify(payload), 200


@admin_bp.route("/requests/<int:request_id>/start", methods=["POST"])
@admin_required
def start_request(request_id):
    """
    Move a scheduled logistics request to in_progress (admin only)
    ---
    tags:
      - Admin
    description: >
      MVP assumption: only an admin can move a scheduled request to
      in_progress. A buyer or seller cannot. A rejected or cancelled
      request cannot enter in_progress. On success, an unread notification
      is created for the request owner.
    security:
      - Bearer: []
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
    responses:
      200:
        description: Request moved to in_progress
      400:
        description: Request cannot enter in_progress from its current status
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
      404:
        description: Not found
    """
    logistics_request, error = _get_request_or_404(request_id)
    if error:
        return error

    if logistics_request.status not in STARTABLE_STATUSES:
        return _progress_blocked_response(
            logistics_request,
            "Only scheduled requests can be moved to in_progress",
        )

    logistics_request.status = "in_progress"
    notify_request_owner(
        logistics_request,
        f"Your logistics request {logistics_request.request_code} is now in progress.",
    )
    db.session.commit()

    return jsonify({
        "message": "Logistics request is now in progress",
        "request": logistics_request.to_dict(),
    }), 200


@admin_bp.route("/requests/<int:request_id>/complete", methods=["POST"])
@admin_required
def complete_request(request_id):
    """
    Move an in_progress logistics request to completed (admin only)
    ---
    tags:
      - Admin
    description: >
      MVP assumption: only an admin can move an in_progress request to
      completed, and only after it was scheduled and started. A buyer or
      seller cannot. A rejected or cancelled request cannot enter
      completed. On success, an unread notification is created for the
      request owner. If this request held a catalog building, that
      building becomes available again. Habata workload falls because the
      request is no longer scheduled or in progress. Catalogue-linked
      bring requests increase stock. Catalogue-linked collect requests
      consume the reservation made at approval.
    security:
      - Bearer: []
    parameters:
      - in: path
        name: request_id
        type: integer
        required: true
    responses:
      200:
        description: Request moved to completed
      400:
        description: Request cannot enter completed from its current status
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
      404:
        description: Not found
    """
    logistics_request, error = _get_request_or_404(request_id, for_update=True)
    if error:
        return error

    if logistics_request.status not in COMPLETABLE_STATUSES:
        return _progress_blocked_response(
            logistics_request,
            "Only in_progress requests can be moved to completed",
        )

    try:
        apply_complete_stock(logistics_request, _actor_id())
    except StockError as exc:
        return _stock_error_response(exc)

    logistics_request.status = "completed"
    release_request_resources(logistics_request)
    notify_request_owner(
        logistics_request,
        f"Your logistics request {logistics_request.request_code} was completed.",
    )
    db.session.commit()

    return jsonify({
        "message": "Logistics request completed",
        "request": logistics_request.to_dict(),
    }), 200
