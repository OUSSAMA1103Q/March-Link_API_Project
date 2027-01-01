from conftest import (
    auth_header,
    create_approved_request,
    login,
    register_and_login,
    seed_admin,
)


def _admin_token(client, app):
    email, password = seed_admin(app)
    return login(client, email, password)


def test_catalog_fields_and_admin_only_habata(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.catalog@example.test")

    buildings = client.get("/api/buildings", headers=auth_header(buyer_token))
    assert buildings.status_code == 200
    payload = buildings.get_json()
    assert payload["count"] >= 1
    first = payload["buildings"][0]
    for field in ("name", "phone", "building", "available"):
        assert field in first
    assert first["is_placeholder"] is True

    forbidden = client.get("/api/habata", headers=auth_header(buyer_token))
    assert forbidden.status_code == 403

    habata = client.get("/api/habata", headers=auth_header(admin_token))
    assert habata.status_code == 200
    team = habata.get_json()["habata"][0]
    for field in ("name", "phone", "building", "available"):
        assert field in team
    assert team["is_fake"] is True


def test_buyer_cannot_assign_building(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.assign@example.test")
    request_id = create_approved_request(client, buyer_token, admin_token)
    buildings = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()
    habata = client.get("/api/habata", headers=auth_header(admin_token)).get_json()

    response = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(buyer_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "building_id": buildings["buildings"][0]["id"],
            "habata_id": habata["habata"][0]["id"],
        },
    )
    assert response.status_code == 403


def test_admin_assigns_available_building_and_habata(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.ok@example.test")
    request_id = create_approved_request(client, buyer_token, admin_token)
    building = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()[
        "buildings"
    ][0]
    habata = client.get("/api/habata", headers=auth_header(admin_token)).get_json()["habata"][0]

    assigned = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "building_id": building["id"],
            "habata_id": habata["id"],
        },
    )
    assert assigned.status_code == 200, assigned.get_json()
    body = assigned.get_json()["request"]
    assert body["status"] == "scheduled"
    assert body["assigned_building_id"] == building["id"]
    assert body["assigned_habata_id"] == habata["id"]
    assert body["assigned_building"]["building"] == building["building"]
    assert body["assigned_habata"]["name"] == habata["name"]

    owner_view = client.get(f"/api/requests/{request_id}", headers=auth_header(buyer_token))
    assert owner_view.status_code == 200
    owner_body = owner_view.get_json()
    assert owner_body["assigned_building"]["building"] == building["building"]
    assert owner_body["assigned_habata"]["phone"] == habata["phone"]

    notes = client.get("/api/notifications", headers=auth_header(buyer_token)).get_json()
    messages = " ".join(item["message"] for item in notes["notifications"])
    assert "scheduled" in messages
    assert building["building"] in messages
    assert habata["name"] in messages

    refreshed = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()
    held = next(row for row in refreshed["buildings"] if row["id"] == building["id"])
    assert held["available"] is False


def test_unavailable_building_and_habata_are_blocked(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.block@example.test")
    first_id = create_approved_request(client, buyer_token, admin_token, product="Peppers")
    second_id = create_approved_request(client, buyer_token, admin_token, product="Onions")
    building = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()[
        "buildings"
    ][0]
    habata_rows = client.get("/api/habata", headers=auth_header(admin_token)).get_json()["habata"]
    first_habata = habata_rows[0]
    second_habata = habata_rows[1]

    first = client.post(
        f"/api/admin/requests/{first_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "building_id": building["id"],
            "habata_id": first_habata["id"],
        },
    )
    assert first.status_code == 200, first.get_json()

    blocked_building = client.post(
        f"/api/admin/requests/{second_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "10:00-12:00",
            "building_id": building["id"],
            "habata_id": second_habata["id"],
        },
    )
    assert blocked_building.status_code == 409
    assert "unavailable" in blocked_building.get_json()["message"].lower()

    other_building = client.get(
        "/api/admin/buildings", headers=auth_header(admin_token)
    ).get_json()["buildings"][1]
    capped = client.patch(
        f"/api/admin/habata/{first_habata['id']}",
        headers=auth_header(admin_token),
        json={"max_concurrent_jobs": 1},
    )
    assert capped.status_code == 200, capped.get_json()
    blocked_habata = client.post(
        f"/api/admin/requests/{second_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "10:00-12:00",
            "building_id": other_building["id"],
            "habata_id": first_habata["id"],
        },
    )
    assert blocked_habata.status_code == 409
    assert "unavailable" in blocked_habata.get_json()["message"].lower()


def test_complete_frees_building_and_habata(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.free@example.test")
    request_id = create_approved_request(client, buyer_token, admin_token)
    building = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()[
        "buildings"
    ][2]
    habata = client.get("/api/habata", headers=auth_header(admin_token)).get_json()["habata"][2]

    assigned = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "building_id": building["id"],
            "habata_id": habata["id"],
        },
    )
    assert assigned.status_code == 200, assigned.get_json()
    started = client.post(
        f"/api/admin/requests/{request_id}/start",
        headers=auth_header(admin_token),
        json={},
    )
    assert started.status_code == 200
    completed = client.post(
        f"/api/admin/requests/{request_id}/complete",
        headers=auth_header(admin_token),
        json={},
    )
    assert completed.status_code == 200

    buildings = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()
    habata_rows = client.get("/api/habata", headers=auth_header(admin_token)).get_json()
    freed_building = next(row for row in buildings["buildings"] if row["id"] == building["id"])
    freed_habata = next(row for row in habata_rows["habata"] if row["id"] == habata["id"])
    assert freed_building["available"] is True
    assert freed_habata["available"] is True


def test_legacy_string_assign_still_works(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.legacy@example.test")
    request_id = create_approved_request(client, buyer_token, admin_token)

    assigned = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "assigned_location": "Container C-12-legacy",
            "assigned_habata_team": "Habata Team A",
            "admin_notes": "Scheduled in Postman collection run",
        },
    )
    assert assigned.status_code == 200, assigned.get_json()
    body = assigned.get_json()["request"]
    assert body["assigned_location"] == "Container C-12-legacy"
    assert body["assigned_habata_team"] == "Habata Team A"
    assert body["assigned_building_id"] is None
    assert body["assigned_habata_id"] is None
