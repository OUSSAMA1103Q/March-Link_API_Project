"""Catalog assignment helpers for placeholder buildings and fake habata teams.

Existing Postman clients still send assigned_location and assigned_habata_team
as free text. Catalog ids are optional. When an id is sent, the matching
catalog row must be available, and the row is held until the request is
completed or reassigned.
"""

from models.building import Building
from models.habata import Habata


HOLDING_STATUSES = {"scheduled", "in_progress"}


def parse_optional_id(value):
    if value is None or value == "":
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError("id must be an integer")
    if parsed <= 0:
        raise ValueError("id must be an integer")
    return parsed


def _held_by_other(model_field, resource_id, request_id):
    from models.logistics_request import LogisticsRequest

    if not resource_id:
        return None
    return LogisticsRequest.query.filter(
        LogisticsRequest.id != request_id,
        LogisticsRequest.status.in_(HOLDING_STATUSES),
        model_field == resource_id,
    ).first()


def resolve_building(building_id):
    if building_id is None:
        return None, None
    building = Building.query.get(building_id)
    if not building:
        return None, ({"message": "Building not found"}, 404)
    return building, None


def resolve_habata(habata_id):
    if habata_id is None:
        return None, None
    habata = Habata.query.get(habata_id)
    if not habata:
        return None, ({"message": "Habata team not found"}, 404)
    return habata, None


def building_unavailable_error(building, logistics_request):
    if logistics_request.assigned_building_id == building.id:
        return None
    from models.logistics_request import LogisticsRequest

    holder = _held_by_other(
        LogisticsRequest.assigned_building_id,
        building.id,
        logistics_request.id,
    )
    if not building.available or holder:
        payload = {
            "message": "This building is unavailable",
            "building_id": building.id,
            "building": building.building,
        }
        if holder:
            payload["held_by_request_id"] = holder.id
        return payload, 409
    return None


def habata_unavailable_error(habata, logistics_request):
    if logistics_request.assigned_habata_id == habata.id:
        return None
    from models.logistics_request import LogisticsRequest

    holder = _held_by_other(
        LogisticsRequest.assigned_habata_id,
        habata.id,
        logistics_request.id,
    )
    if not habata.available or holder:
        payload = {
            "message": "This habata team is unavailable",
            "habata_id": habata.id,
            "habata": habata.name,
        }
        if holder:
            payload["held_by_request_id"] = holder.id
        return payload, 409
    return None


def release_building(building_id):
    if not building_id:
        return
    building = Building.query.get(building_id)
    if building:
        building.available = True


def release_habata(habata_id):
    if not habata_id:
        return
    habata = Habata.query.get(habata_id)
    if habata:
        habata.available = True


def occupy_building(building):
    if building:
        building.available = False


def occupy_habata(habata):
    if habata:
        habata.available = False


def release_request_resources(logistics_request):
    release_building(logistics_request.assigned_building_id)
    release_habata(logistics_request.assigned_habata_id)
