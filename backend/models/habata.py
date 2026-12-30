from db import db


class Habata(db.Model):
    """Fake handling-team record. Names and phones are not real market contacts."""

    __tablename__ = "habata_teams"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"), nullable=True)
    building = db.Column(db.String(40), nullable=False)
    available = db.Column(db.Boolean, nullable=False, default=True)
    is_fake = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "building": self.building,
            "building_id": self.building_id,
            "available": bool(self.available),
            "is_fake": bool(self.is_fake),
            "fake_data_note": (
                "Fake habata data for the student MVP. Name and phone are not real."
            ),
        }
