from datetime import datetime
from db import db


class LogisticsRequest(db.Model):
    __tablename__ = "logistics_requests"

    id = db.Column(db.Integer, primary_key=True)
    request_code = db.Column(db.String(20), unique=True, nullable=False, index=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    operation_type = db.Column(db.String(20), nullable=False)  # "bring" or "collect"
    product_name = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), default="kg")

    expected_date = db.Column(db.Date, nullable=False)
    preferred_time_slot = db.Column(db.String(50))

    vehicle_plate = db.Column(db.String(30))
    vehicle_type = db.Column(db.String(50))

    # Assigned by admin
    assigned_date = db.Column(db.Date)
    assigned_time_slot = db.Column(db.String(50))
    assigned_location = db.Column(db.String(100))
    assigned_habata_team = db.Column(db.String(100))
    assigned_building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"), nullable=True)
    assigned_habata_id = db.Column(db.Integer, db.ForeignKey("habata_teams.id"), nullable=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True, index=True)
    section_id = db.Column(db.Integer, db.ForeignKey("market_sections.id"), nullable=True, index=True)
    stock_state = db.Column(db.String(20), nullable=True)

    assigned_building = db.relationship("Building", foreign_keys=[assigned_building_id])
    assigned_habata = db.relationship("Habata", foreign_keys=[assigned_habata_id])
    catalogue_product = db.relationship("Product", foreign_keys=[product_id])
    section = db.relationship("MarketSection", foreign_keys=[section_id])

    status = db.Column(db.String(30), default="submitted", index=True)
    # Possible values: submitted, under_review, approved, scheduled, in_progress, completed, rejected, cancelled

    admin_notes = db.Column(db.Text)
    rejection_reason = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "request_code": self.request_code,
            "user_id": self.user_id,
            "operation_type": self.operation_type,
            "product_name": self.product_name,
            "quantity": self.quantity,
            "unit": self.unit,
            "expected_date": self.expected_date.isoformat() if self.expected_date else None,
            "preferred_time_slot": self.preferred_time_slot,
            "vehicle_plate": self.vehicle_plate,
            "vehicle_type": self.vehicle_type,
            "assigned_date": self.assigned_date.isoformat() if self.assigned_date else None,
            "assigned_time_slot": self.assigned_time_slot,
            "assigned_location": self.assigned_location,
            "assigned_habata_team": self.assigned_habata_team,
            "assigned_building_id": self.assigned_building_id,
            "assigned_habata_id": self.assigned_habata_id,
            "product_id": self.product_id,
            "section_id": self.section_id,
            "stock_state": self.stock_state,
            "assigned_building": (
                self.assigned_building.to_dict() if self.assigned_building else None
            ),
            "assigned_habata": (
                self.assigned_habata.to_dict() if self.assigned_habata else None
            ),
            "status": self.status,
            "admin_notes": self.admin_notes,
            "rejection_reason": self.rejection_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
