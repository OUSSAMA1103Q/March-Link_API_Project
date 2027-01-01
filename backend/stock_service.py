"""Stock movements for catalogue-linked logistics requests.

Assumptions used here, not confirmed Bir El Kassaa rules:
- Stock changes only when a request has a catalogue product_id.
- Bring completion increases physical stock at the assigned building, or at
  the unassigned market location when no building was assigned.
- Collect approval reserves available stock. Collect completion decreases
  physical and reserved stock. Reject or cancel releases a held reservation
  once.
- Insufficient available stock blocks collect approval.
- Repeating the same movement is a no-op because each movement has a unique
  idempotency key.
"""

from datetime import datetime

from sqlalchemy.exc import IntegrityError

from db import db
from models.building import Building
from models.logistics_request import LogisticsRequest
from models.product import Product
from models.stock import (
    StockBalance,
    StockMovement,
    StockReservation,
    StockReservationLine,
)
from qty import QTY_EPS, as_qty, clamp_qty, qty_lt, qty_neg


class StockError(Exception):
    def __init__(self, message, status=409, payload=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.payload = payload or {}


def location_key(product_id, building_id):
    return f"{int(product_id)}:{int(building_id) if building_id else 0}"


def lock_request(request_id):
    query = LogisticsRequest.query.filter_by(id=request_id)
    if _supports_row_locks():
        query = query.with_for_update()
    return query.first()


def _supports_row_locks():
    bind = db.session.get_bind()
    return bind is not None and bind.dialect.name == "postgresql"


def _lock_balances(product_id):
    query = StockBalance.query.filter_by(product_id=product_id).order_by(StockBalance.id.asc())
    if _supports_row_locks():
        query = query.with_for_update()
    return query.all()


def _get_or_create_balance(product_id, building_id):
    key = location_key(product_id, building_id)
    query = StockBalance.query.filter_by(location_key=key)
    if _supports_row_locks():
        query = query.with_for_update()
    balance = query.first()
    if balance:
        return balance
    balance = StockBalance(
        product_id=product_id,
        building_id=building_id,
        location_key=key,
        physical_qty=0.0,
        reserved_qty=0.0,
    )
    nested = db.session.begin_nested()
    try:
        db.session.add(balance)
        db.session.flush()
        nested.commit()
    except IntegrityError:
        nested.rollback()
        query = StockBalance.query.filter_by(location_key=key)
        if _supports_row_locks():
            query = query.with_for_update()
        balance = query.first()
        if not balance:
            raise StockError("Could not lock stock balance", 409)
    return balance


def _existing_movement(key):
    return StockMovement.query.filter_by(idempotency_key=key).first()


def _section_id_for(product, building_id):
    if product and product.section_id:
        return product.section_id
    if building_id:
        building = Building.query.get(building_id)
        if building:
            return building.section_id
    return None


def _assert_non_negative(balance):
    if qty_neg(balance.physical_qty) or qty_neg(balance.reserved_qty):
        raise StockError("Stock cannot become negative", 409)
    if qty_lt(balance.physical_qty, balance.reserved_qty):
        raise StockError("Reserved stock cannot exceed physical stock", 409)
    balance.physical_qty = clamp_qty(balance.physical_qty)
    balance.reserved_qty = clamp_qty(balance.reserved_qty)


def _record_movement(
    *,
    key,
    product,
    balance,
    request_id,
    actor_user_id,
    movement_type,
    quantity,
    physical_before,
    reserved_before,
    notes=None,
):
    movement = StockMovement(
        idempotency_key=key,
        product_id=product.id,
        building_id=balance.building_id,
        section_id=_section_id_for(product, balance.building_id),
        request_id=request_id,
        actor_user_id=actor_user_id,
        movement_type=movement_type,
        quantity=quantity,
        physical_before=physical_before,
        physical_after=balance.physical_qty,
        reserved_before=reserved_before,
        reserved_after=balance.reserved_qty,
        notes=notes,
        created_at=datetime.utcnow(),
    )
    db.session.add(movement)
    return movement


def _product_for(logistics_request):
    if not logistics_request.product_id:
        return None
    product = Product.query.get(logistics_request.product_id)
    if not product:
        raise StockError("Catalogue product not found", 400)
    return product


def apply_collect_reserve(logistics_request, actor_user_id):
    """Reserve stock for an approved collect request. Idempotent."""
    product = _product_for(logistics_request)
    if not product or logistics_request.operation_type != "collect":
        return None

    key = f"request:{logistics_request.id}:collect_reserve"
    if _existing_movement(key) or (
        logistics_request.stock_state in {"reserved", "issued"}
    ):
        logistics_request.stock_state = logistics_request.stock_state or "reserved"
        return StockReservation.query.filter_by(request_id=logistics_request.id).first()

    quantity = as_qty(logistics_request.quantity)
    _lock_balances(product.id)
    _get_or_create_balance(product.id, None)
    balances = _lock_balances(product.id)
    available = sum(max(0.0, row.available_qty()) for row in balances)
    if qty_lt(available, quantity):
        raise StockError(
            "Insufficient available stock to approve this collect request",
            409,
            {
                "product_id": product.id,
                "requested": quantity,
                "available": available,
            },
        )

    preferred_id = logistics_request.assigned_building_id
    ordered = sorted(
        balances,
        key=lambda row: (
            0 if preferred_id and row.building_id == preferred_id else 1,
            0 if row.building_id is None else 1,
            -row.available_qty(),
            row.id,
        ),
    )
    remaining = quantity
    reservation = StockReservation(
        request_id=logistics_request.id,
        product_id=product.id,
        quantity=quantity,
        status="held",
    )
    db.session.add(reservation)
    db.session.flush()

    first_line = True
    for balance in ordered:
        if remaining <= QTY_EPS:
            break
        take = min(max(0.0, balance.available_qty()), remaining)
        if take <= QTY_EPS:
            continue
        physical_before = as_qty(balance.physical_qty)
        reserved_before = as_qty(balance.reserved_qty)
        balance.reserved_qty = reserved_before + take
        _assert_non_negative(balance)
        line_key = key if first_line else f"{key}:b{balance.id}"
        first_line = False
        _record_movement(
            key=line_key,
            product=product,
            balance=balance,
            request_id=logistics_request.id,
            actor_user_id=actor_user_id,
            movement_type="reserve",
            quantity=take,
            physical_before=physical_before,
            reserved_before=reserved_before,
            notes="Collect approval reserved stock",
        )
        db.session.add(
            StockReservationLine(
                reservation_id=reservation.id,
                balance_id=balance.id,
                quantity=take,
            )
        )
        remaining -= take

    if remaining > QTY_EPS:
        raise StockError("Insufficient available stock to approve this collect request", 409)

    logistics_request.stock_state = "reserved"
    return reservation


def apply_collect_release(logistics_request, actor_user_id, reason):
    """Release a held collect reservation once."""
    product = _product_for(logistics_request)
    if not product or logistics_request.operation_type != "collect":
        return None

    key = f"request:{logistics_request.id}:collect_release"
    reservation = StockReservation.query.filter_by(request_id=logistics_request.id).first()
    if _existing_movement(key) or not reservation or reservation.status != "held":
        if reservation and reservation.status == "released":
            logistics_request.stock_state = "released"
        return reservation

    _lock_balances(product.id)
    reservation = StockReservation.query.filter_by(request_id=logistics_request.id).first()
    if not reservation or reservation.status != "held":
        return reservation

    first_line = True
    for line in reservation.lines:
        balance_query = StockBalance.query.filter_by(id=line.balance_id)
        if _supports_row_locks():
            balance_query = balance_query.with_for_update()
        balance = balance_query.first()
        if not balance:
            continue
        physical_before = as_qty(balance.physical_qty)
        reserved_before = as_qty(balance.reserved_qty)
        balance.reserved_qty = reserved_before - as_qty(line.quantity)
        _assert_non_negative(balance)
        line_key = key if first_line else f"{key}:b{balance.id}"
        first_line = False
        _record_movement(
            key=line_key,
            product=product,
            balance=balance,
            request_id=logistics_request.id,
            actor_user_id=actor_user_id,
            movement_type="release",
            quantity=as_qty(line.quantity),
            physical_before=physical_before,
            reserved_before=reserved_before,
            notes=reason,
        )

    reservation.status = "released"
    logistics_request.stock_state = "released"
    return reservation


def apply_bring_complete(logistics_request, actor_user_id):
    product = _product_for(logistics_request)
    if not product or logistics_request.operation_type != "bring":
        return None

    key = f"request:{logistics_request.id}:bring_complete"
    if _existing_movement(key) or logistics_request.stock_state == "received":
        logistics_request.stock_state = "received"
        return _existing_movement(key)

    _lock_balances(product.id)
    balance = _get_or_create_balance(product.id, logistics_request.assigned_building_id)
    physical_before = as_qty(balance.physical_qty)
    reserved_before = as_qty(balance.reserved_qty)
    quantity = as_qty(logistics_request.quantity)
    balance.physical_qty = physical_before + quantity
    _assert_non_negative(balance)
    movement = _record_movement(
        key=key,
        product=product,
        balance=balance,
        request_id=logistics_request.id,
        actor_user_id=actor_user_id,
        movement_type="inbound",
        quantity=quantity,
        physical_before=physical_before,
        reserved_before=reserved_before,
        notes="Bring completion increased stock",
    )
    logistics_request.stock_state = "received"
    return movement


def apply_collect_complete(logistics_request, actor_user_id):
    product = _product_for(logistics_request)
    if not product or logistics_request.operation_type != "collect":
        return None

    key = f"request:{logistics_request.id}:collect_complete"
    if _existing_movement(key) or logistics_request.stock_state == "issued":
        logistics_request.stock_state = "issued"
        return _existing_movement(key)

    reservation = StockReservation.query.filter_by(request_id=logistics_request.id).first()
    if not reservation or reservation.status != "held":
        apply_collect_reserve(logistics_request, actor_user_id)
        reservation = StockReservation.query.filter_by(request_id=logistics_request.id).first()
    if not reservation or reservation.status != "held":
        raise StockError("Collect request has no held stock reservation", 409)

    _lock_balances(product.id)
    first_line = True
    for line in reservation.lines:
        balance_query = StockBalance.query.filter_by(id=line.balance_id)
        if _supports_row_locks():
            balance_query = balance_query.with_for_update()
        balance = balance_query.first()
        if not balance:
            raise StockError("Reserved stock location is missing", 409)
        physical_before = as_qty(balance.physical_qty)
        reserved_before = as_qty(balance.reserved_qty)
        take = as_qty(line.quantity)
        balance.physical_qty = physical_before - take
        balance.reserved_qty = reserved_before - take
        _assert_non_negative(balance)
        line_key = key if first_line else f"{key}:b{balance.id}"
        first_line = False
        _record_movement(
            key=line_key,
            product=product,
            balance=balance,
            request_id=logistics_request.id,
            actor_user_id=actor_user_id,
            movement_type="outbound",
            quantity=take,
            physical_before=physical_before,
            reserved_before=reserved_before,
            notes="Collect completion decreased stock",
        )

    reservation.status = "consumed"
    logistics_request.stock_state = "issued"
    return reservation


def apply_admin_adjustment(product, building_id, quantity_delta, actor_user_id, notes, idempotency_key):
    quantity_delta = as_qty(quantity_delta)
    if abs(quantity_delta) <= QTY_EPS:
        raise StockError("quantity_delta must be a non-zero number", 400)
    if _existing_movement(idempotency_key):
        return _existing_movement(idempotency_key)

    _lock_balances(product.id)
    balance = _get_or_create_balance(product.id, building_id)
    physical_before = as_qty(balance.physical_qty)
    reserved_before = as_qty(balance.reserved_qty)
    balance.physical_qty = physical_before + quantity_delta
    _assert_non_negative(balance)
    return _record_movement(
        key=idempotency_key,
        product=product,
        balance=balance,
        request_id=None,
        actor_user_id=actor_user_id,
        movement_type="adjust",
        quantity=quantity_delta,
        physical_before=physical_before,
        reserved_before=reserved_before,
        notes=notes,
    )


def apply_approve_stock(logistics_request, actor_user_id):
    if logistics_request.operation_type == "collect":
        return apply_collect_reserve(logistics_request, actor_user_id)
    return None


def apply_complete_stock(logistics_request, actor_user_id):
    if logistics_request.operation_type == "bring":
        return apply_bring_complete(logistics_request, actor_user_id)
    if logistics_request.operation_type == "collect":
        return apply_collect_complete(logistics_request, actor_user_id)
    return None


def apply_close_stock(logistics_request, actor_user_id, reason):
    return apply_collect_release(logistics_request, actor_user_id, reason)
