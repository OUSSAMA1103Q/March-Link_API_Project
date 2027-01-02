"""Catalogue, stock, intelligence, and habata workload endpoints."""

import json
import uuid
from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError

from assignment import habata_catalog_dict, parse_optional_id
from auth_utils import admin_required, get_current_user, require_active_user
from db import db
from intelligence import market_totals, product_intelligence, shortage_alerts
from models.building import Building
from models.habata import Habata
from models.logistics_request import LogisticsRequest
from models.market_section import MarketSection
from models.product import CatalogUnit, Product
from models.stock import StockBalance, StockMovement
from pagination import page_payload, parse_pagination
from stock_service import StockError, apply_admin_adjustment
from validation import (
    PRODUCT_NAME_MAX,
    UNIT_MAX,
    ValidationError,
    json_object,
    optional_string,
    require_iso_date,
    require_quantity,
    require_string,
)

inventory_bp = Blueprint("inventory", __name__)

SECTION_CODE_MAX = 40
SECTION_NAME_MAX = 120
PRODUCT_CODE_MAX = 40
RULES_JSON_MAX = 4000
ADJUST_NOTES_MAX = 500


def _json_body():
    try:
        return json_object(request.get_json(silent=True)), None
    except ValidationError as exc:
        return None, (jsonify({"message": exc.message}), 400)


def _optional_int(args, name):
    raw = args.get(name)
    if raw in (None, ""):
        return None
    try:
        return parse_optional_id(raw)
    except ValueError:
        raise ValidationError(f"{name} must be an integer")


def _optional_date(args, name):
    raw = args.get(name)
    if not raw:
        return None
    return datetime.strptime(require_iso_date(raw, name), "%Y-%m-%d").date()


def _rules_object(value):
    if value is None:
        return {}
    if isinstance(value, dict):
        encoded = json.dumps(value)
        if len(encoded) > RULES_JSON_MAX:
            raise ValidationError(f"rules must be at most {RULES_JSON_MAX} characters")
        return value
    raise ValidationError("rules must be an object")


@inventory_bp.route("/products", methods=["GET"])
@jwt_required()
def list_products_for_users():
    """
    List active catalogue products without stock figures
    ---
    tags:
      - Catalogue
    security:
      - Bearer: []
    description: >
      Buyers and sellers can read product names, units, and sections so they
      can link a request to the catalogue. Stock quantities stay admin-only.
    responses:
      200:
        description: Active catalogue products
      401:
        description: Missing or invalid token
      403:
        description: Account is disabled
    """
    user, error = require_active_user()
    if error:
        return error
    items = Product.query.filter_by(is_active=True).order_by(Product.name.asc()).all()
    return jsonify({
        "count": len(items),
        "products": [item.to_dict() for item in items],
    }), 200


@inventory_bp.route("/sections", methods=["GET"])
@jwt_required()
def list_sections_for_users():
    """
    List active market sections without stock figures
    ---
    tags:
      - Catalogue
    security:
      - Bearer: []
    responses:
      200:
        description: Active sections
    """
    user, error = require_active_user()
    if error:
        return error
    items = MarketSection.query.filter_by(is_active=True).order_by(MarketSection.name.asc()).all()
    return jsonify({
        "count": len(items),
        "sections": [item.to_dict() for item in items],
        "assumption": (
            "Section names are configurable catalogue labels. Hours, cold storage, "
            "and capacity are not confirmed Bir El Kassaa rules."
        ),
    }), 200


@inventory_bp.route("/admin/sections", methods=["GET"])
@admin_required
def admin_list_sections():
    """
    List market sections (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      200:
        description: All sections
      403:
        description: Admin access required
    """
    items = MarketSection.query.order_by(MarketSection.name.asc()).all()
    return jsonify({"count": len(items), "sections": [item.to_dict() for item in items]}), 200


@inventory_bp.route("/admin/sections", methods=["POST"])
@admin_required
def admin_create_section():
    """
    Create a market section (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      201:
        description: Section created
      400:
        description: Validation error
      403:
        description: Admin access required
    """
    data, error = _json_body()
    if error:
        return error
    try:
        code = require_string(data.get("code"), "code", SECTION_CODE_MAX).lower()
        name = require_string(data.get("name"), "name", SECTION_NAME_MAX)
        description = optional_string(data.get("description"), "description", 2000)
        rules = _rules_object(data.get("rules"))
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    section = MarketSection(
        code=code,
        name=name,
        description=description,
        rules_json=json.dumps(rules),
        is_active=True,
    )
    db.session.add(section)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": "A section with this code already exists"}), 409
    return jsonify({"message": "Section created", "section": section.to_dict()}), 201


@inventory_bp.route("/admin/sections/<int:section_id>", methods=["PATCH"])
@admin_required
def admin_update_section(section_id):
    """
    Update a market section and its configurable rules (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      200:
        description: Section updated
      404:
        description: Not found
    """
    section = MarketSection.query.get(section_id)
    if not section:
        return jsonify({"message": "Section not found"}), 404
    data, error = _json_body()
    if error:
        return error
    try:
        if "name" in data:
            section.name = require_string(data.get("name"), "name", SECTION_NAME_MAX)
        if "description" in data:
            section.description = optional_string(data.get("description"), "description", 2000)
        if "rules" in data:
            section.rules_json = json.dumps(_rules_object(data.get("rules")))
        if "is_active" in data:
            if not isinstance(data.get("is_active"), bool):
                raise ValidationError("is_active must be a boolean")
            section.is_active = data.get("is_active")
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    db.session.commit()
    return jsonify({"message": "Section updated", "section": section.to_dict()}), 200


@inventory_bp.route("/admin/units", methods=["GET"])
@admin_required
def admin_list_units():
    """
    List catalogue units (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      200:
        description: Units
    """
    items = CatalogUnit.query.order_by(CatalogUnit.code.asc()).all()
    return jsonify({"count": len(items), "units": [item.to_dict() for item in items]}), 200


@inventory_bp.route("/admin/units", methods=["POST"])
@admin_required
def admin_create_unit():
    """
    Add a catalogue unit (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      201:
        description: Unit created
    """
    data, error = _json_body()
    if error:
        return error
    try:
        code = require_string(data.get("code"), "code", UNIT_MAX).lower()
        label = require_string(data.get("label") or code, "label", 40)
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    unit = CatalogUnit(code=code, label=label, is_active=True)
    db.session.add(unit)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": "A unit with this code already exists"}), 409
    return jsonify({"message": "Unit created", "unit": unit.to_dict()}), 201


@inventory_bp.route("/admin/products", methods=["GET"])
@admin_required
def admin_list_products():
    """
    List catalogue products (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    parameters:
      - in: query
        name: section_id
        type: integer
      - in: query
        name: page
        type: integer
      - in: query
        name: per_page
        type: integer
    responses:
      200:
        description: Products
    """
    query = Product.query
    try:
        section_id = _optional_int(request.args, "section_id")
        page, per_page = parse_pagination(request.args)
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    if section_id:
        query = query.filter_by(section_id=section_id)
    total = query.count()
    items = (
        query.order_by(Product.name.asc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    payload = page_payload(items, total, page, per_page)
    payload["products"] = [item.to_dict() for item in items]
    return jsonify(payload), 200


@inventory_bp.route("/admin/products", methods=["POST"])
@admin_required
def admin_create_product():
    """
    Create a catalogue product (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      201:
        description: Product created
    """
    data, error = _json_body()
    if error:
        return error
    try:
        code = require_string(data.get("code"), "code", PRODUCT_CODE_MAX).lower()
        name = require_string(data.get("name"), "name", PRODUCT_NAME_MAX)
        unit = require_string(data.get("unit") or "kg", "unit", UNIT_MAX).lower()
        section_id = parse_optional_id(data.get("section_id"))
        if not section_id:
            raise ValueError("section_id")
    except ValueError:
        return jsonify({"message": "section_id must be an integer"}), 400
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    section = MarketSection.query.get(section_id)
    if not section:
        return jsonify({"message": "Section not found"}), 404
    product = Product(
        code=code,
        name=name,
        unit=unit,
        section_id=section.id,
        is_active=True,
    )
    db.session.add(product)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": "A product with this code already exists"}), 409
    return jsonify({"message": "Product created", "product": product.to_dict()}), 201


@inventory_bp.route("/admin/products/<int:product_id>", methods=["PATCH"])
@admin_required
def admin_update_product(product_id):
    """
    Update a catalogue product (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    responses:
      200:
        description: Product updated
    """
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"message": "Product not found"}), 404
    data, error = _json_body()
    if error:
        return error
    try:
        if "name" in data:
            product.name = require_string(data.get("name"), "name", PRODUCT_NAME_MAX)
        if "unit" in data:
            product.unit = require_string(data.get("unit"), "unit", UNIT_MAX).lower()
        if "section_id" in data:
            section_id = parse_optional_id(data.get("section_id"))
            section = MarketSection.query.get(section_id) if section_id else None
            if not section:
                return jsonify({"message": "Section not found"}), 404
            product.section_id = section.id
        if "is_active" in data:
            if not isinstance(data.get("is_active"), bool):
                raise ValidationError("is_active must be a boolean")
            product.is_active = data.get("is_active")
    except ValueError:
        return jsonify({"message": "section_id must be an integer"}), 400
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    db.session.commit()
    return jsonify({"message": "Product updated", "product": product.to_dict()}), 200


def _aggregate_stock(level, product_id, building_id, section_id):
    balances = StockBalance.query.all()
    rows = []
    if level == "building":
        for balance in balances:
            if product_id and balance.product_id != product_id:
                continue
            if building_id is not None and balance.building_id != building_id:
                continue
            product = balance.product
            if section_id and product and product.section_id != section_id:
                continue
            rows.append(balance.to_dict())
        return rows

    grouped = {}
    for balance in balances:
        product = balance.product
        if not product:
            continue
        if product_id and product.id != product_id:
            continue
        if section_id and product.section_id != section_id:
            continue
        if building_id is not None and balance.building_id != building_id:
            continue
        if level == "product":
            key = product.id
            label = {
                "product_id": product.id,
                "product_name": product.name,
                "product_code": product.code,
                "unit": product.unit,
                "section_id": product.section_id,
            }
        elif level == "section":
            key = product.section_id
            label = {
                "section_id": product.section_id,
                "section_name": product.section.name if product.section else None,
            }
        else:
            key = "market"
            label = {"level": "market"}
        bucket = grouped.setdefault(
            key,
            {**label, "physical_qty": 0.0, "reserved_qty": 0.0, "available_qty": 0.0},
        )
        bucket["physical_qty"] += float(balance.physical_qty or 0)
        bucket["reserved_qty"] += float(balance.reserved_qty or 0)
        bucket["available_qty"] = bucket["physical_qty"] - bucket["reserved_qty"]
    return list(grouped.values())


@inventory_bp.route("/admin/stock", methods=["GET"])
@admin_required
def admin_stock():
    """
    List stock at product, building, section, or market level (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    parameters:
      - in: query
        name: level
        type: string
        enum: [product, building, section, market]
      - in: query
        name: product_id
        type: integer
      - in: query
        name: building_id
        type: integer
      - in: query
        name: section_id
        type: integer
      - in: query
        name: page
        type: integer
      - in: query
        name: per_page
        type: integer
    responses:
      200:
        description: Stock figures with physical, reserved, available, and expected incoming
      403:
        description: Admin access required
    """
    level = (request.args.get("level") or "product").strip().lower()
    if level not in {"product", "building", "section", "market"}:
        return jsonify({"message": "level must be product, building, section, or market"}), 400
    try:
        product_id = _optional_int(request.args, "product_id")
        building_id = _optional_int(request.args, "building_id")
        section_id = _optional_int(request.args, "section_id")
        page, per_page = parse_pagination(request.args)
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400

    rows = _aggregate_stock(level, product_id, building_id, section_id)
    expected = {}
    expected_query = LogisticsRequest.query.filter(
        LogisticsRequest.product_id.isnot(None),
        LogisticsRequest.operation_type == "bring",
        LogisticsRequest.status.in_(["approved", "scheduled", "in_progress"]),
    )
    for item in expected_query.all():
        expected[item.product_id] = expected.get(item.product_id, 0.0) + float(item.quantity or 0)

    if level == "product":
        for row in rows:
            row["expected_incoming"] = expected.get(row["product_id"], 0.0)
        known = {row["product_id"] for row in rows}
        products = Product.query.all()
        for product in products:
            if product.id in known:
                continue
            if product_id and product.id != product_id:
                continue
            if section_id and product.section_id != section_id:
                continue
            rows.append({
                "product_id": product.id,
                "product_name": product.name,
                "product_code": product.code,
                "unit": product.unit,
                "section_id": product.section_id,
                "physical_qty": 0.0,
                "reserved_qty": 0.0,
                "available_qty": 0.0,
                "expected_incoming": expected.get(product.id, 0.0),
            })
    elif level == "market" and rows:
        rows[0]["expected_incoming"] = sum(expected.values())
    elif level == "market" and not rows:
        rows = [{
            "level": "market",
            "physical_qty": 0.0,
            "reserved_qty": 0.0,
            "available_qty": 0.0,
            "expected_incoming": sum(expected.values()),
        }]

    total = len(rows)
    start = (page - 1) * per_page
    page_rows = rows[start:start + per_page]
    payload = page_payload(page_rows, total, page, per_page)
    payload["level"] = level
    payload["stock"] = page_rows
    payload["assumption"] = (
        "Expected incoming is the quantity of catalogue bring requests that are "
        "approved, scheduled, or in progress. It is not a confirmed market forecast."
    )
    return jsonify(payload), 200


@inventory_bp.route("/admin/stock/adjust", methods=["POST"])
@admin_required
def admin_adjust_stock():
    """
    Adjust physical stock for a catalogue product (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    description: >
      Adds or removes physical stock. The result cannot be negative and cannot
      fall below reserved quantity. Repeating the same idempotency_key is a no-op.
    responses:
      200:
        description: Adjustment recorded
      409:
        description: Adjustment would create negative stock
    """
    data, error = _json_body()
    if error:
        return error
    try:
        product_id = parse_optional_id(data.get("product_id"))
        building_id = parse_optional_id(data.get("building_id")) if data.get("building_id") not in (None, "") else None
        quantity_delta = require_quantity(abs(float(data.get("quantity_delta"))))
        raw_delta = float(data.get("quantity_delta"))
        notes = optional_string(data.get("notes"), "notes", ADJUST_NOTES_MAX)
        key = optional_string(data.get("idempotency_key"), "idempotency_key", 80)
    except (TypeError, ValueError):
        return jsonify({"message": "product_id, building_id, and quantity_delta must be valid numbers"}), 400
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    if not product_id:
        return jsonify({"message": "product_id is required"}), 400
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"message": "Product not found"}), 404
    if building_id:
        building = Building.query.get(building_id)
        if not building:
            return jsonify({"message": "Building not found"}), 404
    actor = get_current_user()
    if not key:
        key = f"adjust:{uuid.uuid4().hex}"
    try:
        movement = apply_admin_adjustment(
            product,
            building_id,
            raw_delta if raw_delta < 0 else quantity_delta,
            actor.id if actor else None,
            notes or "Admin stock adjustment",
            key,
        )
        db.session.commit()
    except StockError as exc:
        db.session.rollback()
        payload = {"message": exc.message}
        payload.update(exc.payload)
        return jsonify(payload), exc.status
    return jsonify({
        "message": "Stock adjusted",
        "movement": movement.to_dict() if movement else None,
    }), 200


@inventory_bp.route("/admin/stock/movements", methods=["GET"])
@admin_required
def admin_stock_movements():
    """
    List stock movement history with filters and pagination (admin only)
    ---
    tags:
      - Stock and catalogue
    security:
      - Bearer: []
    parameters:
      - in: query
        name: product_id
        type: integer
      - in: query
        name: building_id
        type: integer
      - in: query
        name: section_id
        type: integer
      - in: query
        name: request_id
        type: integer
      - in: query
        name: movement_type
        type: string
        description: reserve, release, inbound, outbound, or adjust
      - in: query
        name: date_from
        type: string
        description: YYYY-MM-DD
      - in: query
        name: date_to
        type: string
        description: YYYY-MM-DD
      - in: query
        name: page
        type: integer
      - in: query
        name: per_page
        type: integer
    responses:
      200:
        description: Movement history
      403:
        description: Admin access required
    """
    query = StockMovement.query
    try:
        product_id = _optional_int(request.args, "product_id")
        building_id = _optional_int(request.args, "building_id")
        section_id = _optional_int(request.args, "section_id")
        request_id = _optional_int(request.args, "request_id")
        page, per_page = parse_pagination(request.args)
        date_from = _optional_date(request.args, "date_from")
        date_to = _optional_date(request.args, "date_to")
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    except ValueError:
        return jsonify({"message": "date filters must be YYYY-MM-DD"}), 400

    movement_type = request.args.get("movement_type")
    if product_id:
        query = query.filter_by(product_id=product_id)
    if building_id:
        query = query.filter_by(building_id=building_id)
    if section_id:
        query = query.filter_by(section_id=section_id)
    if request_id:
        query = query.filter_by(request_id=request_id)
    if movement_type:
        query = query.filter_by(movement_type=movement_type)
    if date_from:
        query = query.filter(StockMovement.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.filter(StockMovement.created_at <= datetime.combine(date_to, datetime.max.time()))

    total = query.count()
    items = (
        query.order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    payload = page_payload(items, total, page, per_page)
    payload["movements"] = [item.to_dict() for item in items]
    return jsonify(payload), 200


def _intelligence_filters():
    section_id = _optional_int(request.args, "section_id")
    product_id = _optional_int(request.args, "product_id")
    building_id = _optional_int(request.args, "building_id")
    date_from = _optional_date(request.args, "date_from")
    date_to = _optional_date(request.args, "date_to")
    return {
        "section_id": section_id,
        "product_id": product_id,
        "building_id": building_id,
        "date_from": date_from,
        "date_to": date_to,
    }


@inventory_bp.route("/admin/intelligence", methods=["GET"])
@admin_required
def admin_intelligence():
    """
    Admin supply, demand, and shortage figures (admin only)
    ---
    tags:
      - Admin intelligence
    security:
      - Bearer: []
    parameters:
      - in: query
        name: section_id
        type: integer
      - in: query
        name: product_id
        type: integer
      - in: query
        name: building_id
        type: integer
      - in: query
        name: date_from
        type: string
        description: YYYY-MM-DD
      - in: query
        name: date_to
        type: string
        description: YYYY-MM-DD
      - in: query
        name: page
        type: integer
      - in: query
        name: per_page
        type: integer
    responses:
      200:
        description: Per-product intelligence
      403:
        description: Admin access required
    """
    try:
        filters = _intelligence_filters()
        page, per_page = parse_pagination(request.args)
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    except ValueError:
        return jsonify({"message": "date filters must be YYYY-MM-DD"}), 400
    rows = product_intelligence(**filters)
    totals = market_totals(rows)
    start = (page - 1) * per_page
    page_rows = rows[start:start + per_page]
    payload = page_payload(page_rows, len(rows), page, per_page)
    payload["products"] = page_rows
    payload["totals"] = totals
    payload["assumption"] = (
        "Shortage is max(0, open collect demand - available - expected supply). "
        "This formula is a student planning view, not a confirmed market rule."
    )
    return jsonify(payload), 200


@inventory_bp.route("/admin/intelligence/alerts", methods=["GET"])
@admin_required
def admin_shortage_alerts():
    """
    List shortage alerts (admin only)
    ---
    tags:
      - Admin intelligence
    security:
      - Bearer: []
    parameters:
      - in: query
        name: section_id
        type: integer
      - in: query
        name: product_id
        type: integer
      - in: query
        name: building_id
        type: integer
      - in: query
        name: date_from
        type: string
        description: YYYY-MM-DD
      - in: query
        name: date_to
        type: string
        description: YYYY-MM-DD
    responses:
      200:
        description: Products whose shortage is greater than zero
    """
    try:
        filters = _intelligence_filters()
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    except ValueError:
        return jsonify({"message": "date filters must be YYYY-MM-DD"}), 400
    alerts = shortage_alerts(**filters)
    return jsonify({"count": len(alerts), "alerts": alerts}), 200


@inventory_bp.route("/admin/overview", methods=["GET"])
@admin_required
def admin_overview():
    """
    Admin overview figures from live request and stock data
    ---
    tags:
      - Admin intelligence
    security:
      - Bearer: []
    description: >
      Returns request counts, stock totals, shortage alerts, and habata
      workload. The today field uses the UTC date.
    responses:
      200:
        description: Request counts, stock totals, and shortage alerts
    """
    requests = LogisticsRequest.query.all()
    counts = {}
    for item in requests:
        counts[item.status] = counts.get(item.status, 0) + 1
    today = datetime.utcnow().date()
    today_board = [
        item for item in requests
        if item.assigned_date == today and item.status in {"scheduled", "in_progress"}
    ]
    intel = product_intelligence()
    habata = [habata_catalog_dict(row) for row in Habata.query.order_by(Habata.name.asc()).all()]
    return jsonify({
        "request_counts": counts,
        "request_total": len(requests),
        "today": today.isoformat(),
        "today_scheduled_or_in_progress": len(today_board),
        "today_in_progress": sum(1 for item in today_board if item.status == "in_progress"),
        "stock": market_totals(intel),
        "alerts": [row for row in intel if row["shortage_alert"]],
        "habata": habata,
        "products": intel,
    }), 200


@inventory_bp.route("/admin/board", methods=["GET"])
@admin_required
def admin_board():
    """
    Daily board figures for one assigned date (admin only)
    ---
    tags:
      - Admin intelligence
    security:
      - Bearer: []
    parameters:
      - in: query
        name: date
        type: string
        required: true
    responses:
      200:
        description: Requests, counts, habata workload, and stock movements for the date
    """
    raw = request.args.get("date")
    try:
        board_date = datetime.strptime(require_iso_date(raw, "date"), "%Y-%m-%d").date()
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    except (TypeError, ValueError):
        return jsonify({"message": "date must be YYYY-MM-DD"}), 400

    items = LogisticsRequest.query.filter_by(assigned_date=board_date).order_by(
        LogisticsRequest.assigned_time_slot.asc()
    ).all()
    counts = {"scheduled": 0, "in_progress": 0, "completed": 0}
    for item in items:
        if item.status in counts:
            counts[item.status] += 1
    start = datetime.combine(board_date, datetime.min.time())
    end = datetime.combine(board_date, datetime.max.time())
    movements = (
        StockMovement.query.filter(
            StockMovement.created_at >= start,
            StockMovement.created_at <= end,
        )
        .order_by(StockMovement.created_at.desc())
        .all()
    )
    habata = [habata_catalog_dict(row) for row in Habata.query.order_by(Habata.name.asc()).all()]
    return jsonify({
        "date": board_date.isoformat(),
        "count": len(items),
        "counts": counts,
        "requests": [item.to_dict() for item in items],
        "habata": habata,
        "movements": [item.to_dict() for item in movements],
        "movement_count": len(movements),
    }), 200


@inventory_bp.route("/admin/habata", methods=["GET"])
@admin_required
def admin_habata_workload():
    """
    Habata availability and workload (admin only)
    ---
    tags:
      - Buildings and habata
    security:
      - Bearer: []
    description: >
      Workload is the number of scheduled or in-progress requests assigned to
      the team. max_concurrent_jobs is optional. A null cap means this API does
      not invent a one-job-per-slot rule or a fixed team count.
    responses:
      200:
        description: Habata teams with workload
    """
    items = Habata.query.order_by(Habata.name.asc()).all()
    return jsonify({
        "count": len(items),
        "habata": [habata_catalog_dict(item) for item in items],
        "assumption": (
            "Habata capacity is configurable per team. A null max_concurrent_jobs "
            "does not impose a one-job limit. Market staffing is not confirmed."
        ),
    }), 200


@inventory_bp.route("/admin/habata/<int:habata_id>", methods=["PATCH"])
@admin_required
def admin_update_habata(habata_id):
    """
    Update habata on-duty flag or concurrent-job cap (admin only)
    ---
    tags:
      - Buildings and habata
    security:
      - Bearer: []
    responses:
      200:
        description: Habata updated
    """
    habata = Habata.query.get(habata_id)
    if not habata:
        return jsonify({"message": "Habata team not found"}), 404
    data, error = _json_body()
    if error:
        return error
    try:
        if "available" in data:
            if not isinstance(data.get("available"), bool):
                raise ValidationError("available must be a boolean")
            habata.available = data.get("available")
        if "max_concurrent_jobs" in data:
            value = data.get("max_concurrent_jobs")
            if value in (None, ""):
                habata.max_concurrent_jobs = None
            else:
                parsed = int(value)
                if parsed < 1:
                    raise ValidationError("max_concurrent_jobs must be at least 1 or null")
                habata.max_concurrent_jobs = parsed
    except (TypeError, ValueError):
        return jsonify({"message": "max_concurrent_jobs must be an integer or null"}), 400
    except ValidationError as exc:
        return jsonify({"message": exc.message}), 400
    db.session.commit()
    return jsonify({"message": "Habata updated", "habata": habata_catalog_dict(habata)}), 200


@inventory_bp.route("/admin/buildings/<int:building_id>", methods=["PATCH"])
@admin_required
def admin_update_building_section(building_id):
    """
    Associate a placeholder building with a market section (admin only)
    ---
    tags:
      - Buildings and habata
    security:
      - Bearer: []
    responses:
      200:
        description: Building updated
    """
    building = Building.query.get(building_id)
    if not building:
        return jsonify({"message": "Building not found"}), 404
    data, error = _json_body()
    if error:
        return error
    if "section_id" in data:
        if data.get("section_id") in (None, ""):
            building.section_id = None
        else:
            try:
                section_id = parse_optional_id(data.get("section_id"))
            except ValueError:
                return jsonify({"message": "section_id must be an integer"}), 400
            section = MarketSection.query.get(section_id)
            if not section:
                return jsonify({"message": "Section not found"}), 404
            building.section_id = section.id
    db.session.commit()
    return jsonify({"message": "Building updated", "building": building.to_dict()}), 200
