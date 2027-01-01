from db import db


class Building(db.Model):
    """Placeholder market building. Numbers and positions are not official."""

    __tablename__ = "buildings"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30))
    building = db.Column(db.String(40), unique=True, nullable=False, index=True)
    available = db.Column(db.Boolean, nullable=False, default=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    is_placeholder = db.Column(db.Boolean, nullable=False, default=True)
    section_id = db.Column(db.Integer, db.ForeignKey("market_sections.id"), nullable=True)

    habata_teams = db.relationship("Habata", backref="home_building", lazy="dynamic")
    section = db.relationship("MarketSection")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "building": self.building,
            "available": bool(self.available),
            "latitude": self.latitude,
            "longitude": self.longitude,
            "is_placeholder": bool(self.is_placeholder),
            "section_id": self.section_id,
            "placeholder_note": (
                "Placeholder building. The number and map position are editable "
                "student placeholders, not official Bir El Kassaa data."
            ),
        }
