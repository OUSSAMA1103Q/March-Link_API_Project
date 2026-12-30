from datetime import date, timedelta

from conftest import (
    auth_header,
    create_approved_request,
    login,
    register_and_login,
    seed_admin,
)


def _tokens(client, app):
    email, password = seed_admin(app, "admin.weather@example.test")
    admin_token = login(client, email, password)
    buyer_token, _ = register_and_login(client, "buyer.weather@example.test")
    seller_token, _ = register_and_login(client, "seller.weather@example.test", role="seller")
    return admin_token, buyer_token, seller_token


def test_owner_and_admin_can_read_weather_payload(client, app):
    admin_token, buyer_token, seller_token = _tokens(client, app)
    request_id = create_approved_request(client, buyer_token, admin_token)

    owner = client.get(
        f"/api/requests/{request_id}/weather", headers=auth_header(buyer_token)
    )
    assert owner.status_code == 200
    body = owner.get_json()
    assert "available" in body
    assert body["date"] == "2026-12-31"
    assert "api.open-meteo.com" in body["request_url"]
    if body["available"]:
        forecast = body["forecast"]
        for field in (
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
        ):
            assert field in forecast
    else:
        assert body["message"]

    admin = client.get(
        f"/api/requests/{request_id}/weather", headers=auth_header(admin_token)
    )
    assert admin.status_code == 200

    other = client.get(
        f"/api/requests/{request_id}/weather", headers=auth_header(seller_token)
    )
    assert other.status_code == 404


def test_date_outside_forecast_range_returns_clear_message(client, app):
    admin_token, buyer_token, _seller = _tokens(client, app)
    far = (date.today() + timedelta(days=40)).isoformat()
    response = client.get(
        f"/api/weather?date={far}", headers=auth_header(buyer_token)
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["available"] is False
    assert "No forecast is available" in body["message"]


def test_weather_failure_keeps_a_clear_message(client, app, monkeypatch):
    _admin_token, buyer_token, _seller = _tokens(client, app)
    monkeypatch.setenv("OPEN_METEO_URL", "http://127.0.0.1:1/forecast")
    monkeypatch.setenv("WEATHER_TIMEOUT_SECONDS", "1")
    today = date.today().isoformat()
    response = client.get(
        f"/api/weather?date={today}", headers=auth_header(buyer_token)
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["available"] is False
    assert "could not be loaded" in body["message"]
