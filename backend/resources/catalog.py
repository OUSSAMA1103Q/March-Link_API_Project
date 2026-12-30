from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from auth_utils import admin_required, get_current_user
from models.building import Building
from models.habata import Habata
from seed_resources import PLACEHOLDER_BUILDINGS

catalog_bp = Blueprint("catalog", __name__)

# Approximate Bir El Kassaa center for map display. Not an official survey point.
MAP_CENTER = {
    "latitude": 36.7542,
    "longitude": 10.2165,
    "label": "Approximate map center for Bir El Kassaa",
    "note": (
        "This center is only for opening the map. It is not an official "
        "building position."
    ),
}


def _active_user_or_error():
    user = get_current_user()
    if not user:
        return None, (jsonify({"message": "User not found"}), 404)
    if not user.is_active:
        return None, (jsonify({"message": "Account is disabled"}), 403)
    return user, None


@catalog_bp.route("/buildings", methods=["GET"])
@jwt_required()
def list_buildings():
    """
    List placeholder buildings, positions, and availability
    ---
    tags:
      - Buildings and habata
    security:
      - Bearer: []
    description: >
      Returns the placeholder building catalog. Numbers and coordinates are
      editable student placeholders, not official Bir El Kassaa positions.
      Buyers and sellers can read availability. Only an admin can assign a
      building to a request.
    responses:
      200:
        description: Placeholder buildings with availability
      401:
        description: Missing or invalid token
      403:
        description: Account is disabled
      404:
        description: User not found
    """
    user, error = _active_user_or_error()
    if error:
        return error
    items = Building.query.order_by(Building.building.asc()).all()
    return jsonify({
        "count": len(items),
        "map_center": MAP_CENTER,
        "placeholder_assumption": (
            "Building numbers and map positions are placeholders. "
            "They are not official Bir El Kassaa data."
        ),
        "buildings": [item.to_dict() for item in items],
    }), 200


@catalog_bp.route("/habata", methods=["GET"])
@admin_required
def list_habata():
    """
    List fake habata teams and availability (admin only)
    ---
    tags:
      - Buildings and habata
    security:
      - Bearer: []
    description: >
      Admin-only catalog of habata teams. Names and phone numbers are fake
      student data. Buyers and sellers cannot list or choose a habata team.
    responses:
      200:
        description: Fake habata teams with availability
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
    """
    items = Habata.query.order_by(Habata.name.asc()).all()
    return jsonify({
        "count": len(items),
        "fake_data_assumption": (
            "Habata names and phone numbers are fake placeholder data."
        ),
        "habata": [item.to_dict() for item in items],
    }), 200


@catalog_bp.route("/admin/buildings", methods=["GET"])
@admin_required
def admin_list_buildings():
    """
    List buildings and availability for admin assignment
    ---
    tags:
      - Buildings and habata
    security:
      - Bearer: []
    description: >
      Same placeholder catalog as GET /api/buildings. Admin uses this list
      when assigning a building. Seed rows are placeholders.
    responses:
      200:
        description: Buildings with availability
      401:
        description: Missing or invalid token
      403:
        description: Admin access required
    """
    items = Building.query.order_by(Building.building.asc()).all()
    return jsonify({
        "count": len(items),
        "map_center": MAP_CENTER,
        "seed_count": len(PLACEHOLDER_BUILDINGS),
        "placeholder_assumption": (
            "Building numbers and map positions are placeholders. "
            "They are not official Bir El Kassaa data."
        ),
        "buildings": [item.to_dict() for item in items],
    }), 200
