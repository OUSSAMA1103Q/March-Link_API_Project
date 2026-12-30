from conftest import auth_header, login, register_and_login, seed_admin


def test_buildings_include_numbers_positions_and_availability(client, app):
    email, password = seed_admin(app, "admin.map@example.test")
    admin_token = login(client, email, password)
    buyer_token, _ = register_and_login(client, "buyer.map@example.test")

    response = client.get("/api/buildings", headers=auth_header(buyer_token))
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["map_center"]["label"].startswith("Approximate map center")
    assert payload["count"] >= 1
    for building in payload["buildings"]:
        assert building["building"]
        assert isinstance(building["latitude"], float)
        assert isinstance(building["longitude"], float)
        assert "available" in building
        assert building["is_placeholder"] is True

    admin_list = client.get("/api/admin/buildings", headers=auth_header(admin_token))
    assert admin_list.status_code == 200
    assert admin_list.get_json()["count"] == payload["count"]


def test_unauthenticated_map_catalog_is_rejected(client):
    response = client.get("/api/buildings")
    assert response.status_code == 401


def test_map_defaults_to_satellite_tiles_and_closer_zoom():
    import os

    source = open(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "js", "map.js"),
        encoding="utf-8",
    ).read()
    assert "tiles.maps.eox.at" in source
    assert "s2cloudless-2025_3857" in source
    assert "DEFAULT_ZOOM = 17" in source
    assert "Placeholder position" in source
    assert "tile.openstreetmap.org" not in source
