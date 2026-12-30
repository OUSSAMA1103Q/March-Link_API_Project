from conftest import (
    auth_header,
    create_approved_request,
    login,
    register_and_login,
    seed_admin,
)


def _admin_and_buyer(client, app):
    email, password = seed_admin(app, "admin.holiday@example.test")
    admin_token = login(client, email, password)
    buyer_token, _ = register_and_login(client, "buyer.holiday@example.test")
    return admin_token, buyer_token


def test_live_tunisia_holiday_is_named(client, app):
    admin_token, buyer_token = _admin_and_buyer(client, app)
    forbidden = client.get(
        "/api/admin/holidays?date=2026-01-01", headers=auth_header(buyer_token)
    )
    assert forbidden.status_code == 403

    response = client.get(
        "/api/admin/holidays?date=2026-01-01", headers=auth_header(admin_token)
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["available"] is True
    assert body["is_public_holiday"] is True
    assert body["holiday_name"]
    assert "New Year" in body["holiday_name"]
    assert body["blocks_scheduling"] is False
    assert body["market_closed_confirmed"] is False
    assert "nagerholidays.com" in body["request_url"]
    assert body["http_status"] == 200


def test_non_holiday_date_has_no_warning(client, app):
    admin_token, _buyer = _admin_and_buyer(client, app)
    response = client.get(
        "/api/admin/holidays?date=2026-12-31", headers=auth_header(admin_token)
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["available"] is True
    assert body["is_public_holiday"] is False
    assert body["holiday_name"] is None


def test_assign_on_holiday_warns_and_still_schedules(client, app):
    admin_token, buyer_token = _admin_and_buyer(client, app)
    request_id = create_approved_request(client, buyer_token, admin_token)
    assigned = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-01-01",
            "assigned_time_slot": "08:00-10:00",
            "assigned_location": "Container holiday-legacy",
            "assigned_habata_team": "Habata Team A",
        },
    )
    assert assigned.status_code == 200, assigned.get_json()
    body = assigned.get_json()
    assert body["request"]["status"] == "scheduled"
    assert body["holiday_warning"]["is_public_holiday"] is True
    assert "New Year" in body["holiday_warning"]["holiday_name"]
    assert "warning" in body
    assert "market is closed" in body["warning"]
    assert "not confirmed" in body["warning"]


def test_holiday_api_failure_does_not_block_assign(client, app, monkeypatch):
    from holidays import clear_holiday_cache

    admin_token, buyer_token = _admin_and_buyer(client, app)
    request_id = create_approved_request(client, buyer_token, admin_token)
    clear_holiday_cache()
    monkeypatch.setenv("HOLIDAY_API_BASE", "http://127.0.0.1:1/Holidays/TN")
    monkeypatch.setenv("HOLIDAY_TIMEOUT_SECONDS", "1")

    preview = client.get(
        "/api/admin/holidays?date=2026-01-01", headers=auth_header(admin_token)
    )
    assert preview.status_code == 200
    preview_body = preview.get_json()
    assert preview_body["available"] is False
    assert "could not be loaded" in preview_body["message"]

    assigned = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-01-01",
            "assigned_time_slot": "08:00-10:00",
            "assigned_location": "Container holiday-fail",
            "assigned_habata_team": "Habata Team B",
        },
    )
    assert assigned.status_code == 200, assigned.get_json()
    body = assigned.get_json()
    assert body["request"]["status"] == "scheduled"
    assert body["holiday_warning"]["available"] is False
    assert "could not be loaded" in body["warning"]
    clear_holiday_cache()
