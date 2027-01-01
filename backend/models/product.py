from datetime import datetime

from db import db


class CatalogUnit(db.Model):
    """Admin-extendable unit of measure. Seeded codes are examples, not market rules."""

    __tablename__ = "catalog_units"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    label = db.Column(db.String(40), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "is_active": bool(self.is_active),
        }


class Product(db.Model):
    """Catalogue product. Stock is tracked only for requests linked to a product."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False, index=True)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    section_id = db.Column(db.Integer, db.ForeignKey("market_sections.id"), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self, include_section=True):
        payload = {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "unit": self.unit,
            "section_id": self.section_id,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_section and self.section:
            payload["section"] = {
                "id": self.section.id,
                "code": self.section.code,
                "name": self.section.name,
            }
        return payload
