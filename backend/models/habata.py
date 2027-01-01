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
    # Null means no configured concurrent-job cap. Do not invent a market capacity.
    max_concurrent_jobs = db.Column(db.Integer, nullable=True)

    def to_dict(self, workload=None):
        current_workload = 0 if workload is None else int(workload)
        remaining = None
        if self.max_concurrent_jobs is not None:
            remaining = max(0, int(self.max_concurrent_jobs) - current_workload)
        assignable = bool(self.available) and (
            self.max_concurrent_jobs is None or current_workload < int(self.max_concurrent_jobs)
        )
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "building": self.building,
            "building_id": self.building_id,
            "available": bool(self.available),
            "assignable": assignable,
            "workload": current_workload,
            "max_concurrent_jobs": self.max_concurrent_jobs,
            "remaining_capacity": remaining,
            "is_fake": bool(self.is_fake),
            "fake_data_note": (
                "Fake habata data for the student MVP. Name and phone are not real."
            ),
        }
