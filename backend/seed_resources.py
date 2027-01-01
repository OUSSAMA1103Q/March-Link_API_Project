"""Seed placeholder buildings and fake habata teams when the tables are empty.

Building numbers and coordinates are editable placeholders. They are not
official Bir El Kassaa positions. Habata names and phone numbers are fake.
"""

import json

from db import db
from models.building import Building
from models.habata import Habata
from models.market_section import MarketSection
from models.product import CatalogUnit

# Approximate map center for the Bir El Kassaa wholesale market, used only to
# keep placeholder markers on the opening view. These coordinates are not
# official building positions and do not match real market halls.
PLACEHOLDER_BUILDINGS = [
    {
        "building": "P-01",
        "name": "Placeholder building P-01",
        "phone": "00 000 101",
        "latitude": 36.7272,
        "longitude": 10.2240,
    },
    {
        "building": "P-02",
        "name": "Placeholder building P-02",
        "phone": "00 000 102",
        "latitude": 36.7278,
        "longitude": 10.2256,
    },
    {
        "building": "P-03",
        "name": "Placeholder building P-03",
        "phone": "00 000 103",
        "latitude": 36.7263,
        "longitude": 10.2265,
    },
    {
        "building": "P-04",
        "name": "Placeholder building P-04",
        "phone": "00 000 104",
        "latitude": 36.7268,
        "longitude": 10.2282,
    },
    {
        "building": "P-05",
        "name": "Placeholder building P-05",
        "phone": "00 000 105",
        "latitude": 36.7256,
        "longitude": 10.2248,
    },
    {
        "building": "P-06",
        "name": "Placeholder building P-06",
        "phone": "00 000 106",
        "latitude": 36.7252,
        "longitude": 10.2273,
    },
]

# Starting sections only. Rules stay empty until an admin configures them.
# Fruit/vegetables and fish are catalogue labels for this student extension.
# They are not confirmed Bir El Kassaa hall assignments, hours, or capacities.
PLACEHOLDER_SECTIONS = [
    {
        "code": "fruit-vegetables",
        "name": "Fruit and vegetables",
        "description": (
            "Configurable fruit and vegetables section. Hours, capacity, and "
            "storage rules are not confirmed."
        ),
    },
    {
        "code": "fish",
        "name": "Fish",
        "description": (
            "Configurable fish section. Hours, cold storage, and capacity "
            "are not confirmed."
        ),
    },
]

PLACEHOLDER_UNITS = [
    {"code": "kg", "label": "Kilogram"},
    {"code": "crate", "label": "Crate"},
    {"code": "box", "label": "Box"},
    {"code": "tonne", "label": "Tonne"},
]

FAKE_HABATA = [
    {"name": "Fake Habata Alpha", "phone": "00 000 201", "building": "P-01"},
    {"name": "Fake Habata Bravo", "phone": "00 000 202", "building": "P-02"},
    {"name": "Fake Habata Charlie", "phone": "00 000 203", "building": "P-03"},
    {"name": "Fake Habata Delta", "phone": "00 000 204", "building": "P-04"},
    {"name": "Fake Habata Echo", "phone": "00 000 205", "building": "P-05"},
    {"name": "Fake Habata Foxtrot", "phone": "00 000 206", "building": "P-06"},
]


def seed_placeholder_resources():
    if Building.query.count() == 0:
        for item in PLACEHOLDER_BUILDINGS:
            db.session.add(
                Building(
                    name=item["name"],
                    phone=item["phone"],
                    building=item["building"],
                    available=True,
                    latitude=item["latitude"],
                    longitude=item["longitude"],
                    is_placeholder=True,
                )
            )
        db.session.flush()

    if Habata.query.count() == 0:
        buildings = {row.building: row for row in Building.query.all()}
        for item in FAKE_HABATA:
            home = buildings.get(item["building"])
            db.session.add(
                Habata(
                    name=item["name"],
                    phone=item["phone"],
                    building=item["building"],
                    building_id=home.id if home else None,
                    available=True,
                    is_fake=True,
                    max_concurrent_jobs=None,
                )
            )

    if MarketSection.query.count() == 0:
        empty_rules = json.dumps({
            "configurable": True,
            "assumption": (
                "Section rules are stored here by an admin. This seed does not "
                "invent market hours, cold-storage rules, or habata capacity."
            ),
        })
        for item in PLACEHOLDER_SECTIONS:
            db.session.add(
                MarketSection(
                    code=item["code"],
                    name=item["name"],
                    description=item["description"],
                    rules_json=empty_rules,
                    is_active=True,
                )
            )

    if CatalogUnit.query.count() == 0:
        for item in PLACEHOLDER_UNITS:
            db.session.add(
                CatalogUnit(code=item["code"], label=item["label"], is_active=True)
            )

    db.session.commit()
