from datetime import datetime

from db import db


class StockBalance(db.Model):
    """Physical and reserved quantity for one product at one building.

    building_id is null for market stock that is not yet placed in a building.
    location_key is unique so SQLite and PostgreSQL both reject a second
    unassigned row for the same product.
    """

    __tablename__ = "stock_balances"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"), nullable=True, index=True)
    location_key = db.Column(db.String(40), unique=True, nullable=False)
    physical_qty = db.Column(db.Float, nullable=False, default=0.0)
    reserved_qty = db.Column(db.Float, nullable=False, default=0.0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    product = db.relationship("Product")
    building = db.relationship("Building")

    def available_qty(self):
        return float(self.physical_qty or 0) - float(self.reserved_qty or 0)

    def to_dict(self):
        building = self.building
        product = self.product
        section = product.section if product else None
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": product.name if product else None,
            "product_code": product.code if product else None,
            "unit": product.unit if product else None,
            "building_id": self.building_id,
            "building": building.building if building else None,
            "section_id": section.id if section else (building.section_id if building else None),
            "physical_qty": float(self.physical_qty or 0),
            "reserved_qty": float(self.reserved_qty or 0),
            "available_qty": self.available_qty(),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class StockReservation(db.Model):
    """Collect-request hold. Released or consumed at most once."""

    __tablename__ = "stock_reservations"

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(
        db.Integer, db.ForeignKey("logistics_requests.id"), unique=True, nullable=False
    )
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="held")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    lines = db.relationship("StockReservationLine", backref="reservation", lazy="joined")


class StockReservationLine(db.Model):
    __tablename__ = "stock_reservation_lines"

    id = db.Column(db.Integer, primary_key=True)
    reservation_id = db.Column(
        db.Integer, db.ForeignKey("stock_reservations.id"), nullable=False, index=True
    )
    balance_id = db.Column(db.Integer, db.ForeignKey("stock_balances.id"), nullable=False)
    quantity = db.Column(db.Float, nullable=False)

    balance = db.relationship("StockBalance")


class StockMovement(db.Model):
    """Append-only stock history. idempotency_key makes a retry a no-op."""

    __tablename__ = "stock_movements"

    id = db.Column(db.Integer, primary_key=True)
    idempotency_key = db.Column(db.String(80), unique=True, nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"), nullable=True, index=True)
    section_id = db.Column(db.Integer, db.ForeignKey("market_sections.id"), nullable=True, index=True)
    request_id = db.Column(db.Integer, db.ForeignKey("logistics_requests.id"), nullable=True, index=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    movement_type = db.Column(db.String(30), nullable=False, index=True)
    quantity = db.Column(db.Float, nullable=False)
    physical_before = db.Column(db.Float, nullable=False)
    physical_after = db.Column(db.Float, nullable=False)
    reserved_before = db.Column(db.Float, nullable=False)
    reserved_after = db.Column(db.Float, nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    product = db.relationship("Product")
    building = db.relationship("Building")

    def to_dict(self):
        product = self.product
        building = self.building
        return {
            "id": self.id,
            "idempotency_key": self.idempotency_key,
            "product_id": self.product_id,
            "product_name": product.name if product else None,
            "unit": product.unit if product else None,
            "building_id": self.building_id,
            "building": building.building if building else None,
            "section_id": self.section_id,
            "request_id": self.request_id,
            "actor_user_id": self.actor_user_id,
            "movement_type": self.movement_type,
            "quantity": float(self.quantity),
            "physical_before": float(self.physical_before),
            "physical_after": float(self.physical_after),
            "reserved_before": float(self.reserved_before),
            "reserved_after": float(self.reserved_after),
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
