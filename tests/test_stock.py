from conftest import auth_header, login, register_and_login, seed_admin


def _admin_token(client, app):
    email, password = seed_admin(app)
    return login(client, email, password)


def _section_id(client, admin_token, code="fruit-vegetables"):
    sections = client.get("/api/admin/sections", headers=auth_header(admin_token)).get_json()
    return next(item["id"] for item in sections["sections"] if item["code"] == code)


def _create_product(client, admin_token, code="tomatoes", name="Tomatoes", section_code="fruit-vegetables"):
    created = client.post(
        "/api/admin/products",
        headers=auth_header(admin_token),
        json={
            "code": code,
            "name": name,
            "unit": "kg",
            "section_id": _section_id(client, admin_token, section_code),
        },
    )
    assert created.status_code == 201, created.get_json()
    return created.get_json()["product"]


def _adjust(client, admin_token, product_id, quantity, building_id=None):
    payload = {
        "product_id": product_id,
        "quantity_delta": quantity,
        "notes": "Test opening stock",
        "idempotency_key": f"adjust-test-{product_id}-{quantity}-{building_id}",
    }
    if building_id:
        payload["building_id"] = building_id
    response = client.post(
        "/api/admin/stock/adjust",
        headers=auth_header(admin_token),
        json=payload,
    )
    assert response.status_code == 200, response.get_json()
    return response


def _create_request(client, token, product, operation, quantity):
    created = client.post(
        "/api/requests",
        headers=auth_header(token),
        json={
            "operation_type": operation,
            "product_id": product["id"],
            "product_name": product["name"],
            "quantity": quantity,
            "unit": product["unit"],
            "expected_date": "2026-12-31",
        },
    )
    assert created.status_code == 201, created.get_json()
    return created.get_json()["request"]


def _advance_to_complete(client, admin_token, request_id):
    assigned = client.post(
        f"/api/admin/requests/{request_id}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "assigned_location": "Stock-bay",
        },
    )
    assert assigned.status_code == 200, assigned.get_json()
    started = client.post(
        f"/api/admin/requests/{request_id}/start",
        headers=auth_header(admin_token),
        json={},
    )
    assert started.status_code == 200, started.get_json()
    completed = client.post(
        f"/api/admin/requests/{request_id}/complete",
        headers=auth_header(admin_token),
        json={},
    )
    assert completed.status_code == 200, completed.get_json()
    return completed


def _product_stock(client, admin_token, product_id):
    data = client.get(
        f"/api/admin/stock?level=product&product_id={product_id}",
        headers=auth_header(admin_token),
    ).get_json()
    return next(row for row in data["stock"] if row["product_id"] == product_id)


def test_seeded_sections_include_fruit_and_fish(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.sections@example.test")
    sections = client.get("/api/sections", headers=auth_header(buyer_token))
    assert sections.status_code == 200
    codes = {item["code"] for item in sections.get_json()["sections"]}
    assert "fruit-vegetables" in codes
    assert "fish" in codes
    forbidden = client.get("/api/admin/sections", headers=auth_header(buyer_token))
    assert forbidden.status_code == 403
    created = client.post(
        "/api/admin/sections",
        headers=auth_header(admin_token),
        json={
            "code": "herbs",
            "name": "Herbs",
            "rules": {"notes": "Configurable example rule"},
        },
    )
    assert created.status_code == 201, created.get_json()
    patched = client.patch(
        f"/api/admin/sections/{created.get_json()['section']['id']}",
        headers=auth_header(admin_token),
        json={"rules": {"hours_note": "Admin-configured, not a market confirmation"}},
    )
    assert patched.status_code == 200
    assert patched.get_json()["section"]["rules"]["hours_note"].startswith("Admin-configured")


def test_buyers_cannot_read_admin_stock_or_intelligence(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.stockdeny@example.test")
    seller_token, _ = register_and_login(client, "seller.stockdeny@example.test", role="seller")
    for path in (
        "/api/admin/stock",
        "/api/admin/stock/movements",
        "/api/admin/intelligence",
        "/api/admin/intelligence/alerts",
        "/api/admin/overview",
        "/api/admin/board?date=2026-12-31",
        "/api/admin/products",
    ):
        assert client.get(path, headers=auth_header(buyer_token)).status_code == 403
        assert client.get(path, headers=auth_header(seller_token)).status_code == 403
        assert client.get(path, headers=auth_header(admin_token)).status_code == 200
    catalogue = client.get("/api/products", headers=auth_header(buyer_token))
    assert catalogue.status_code == 200
    assert "physical_qty" not in str(catalogue.get_json())


def test_bring_complete_increases_stock(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.bringstock@example.test")
    product = _create_product(client, admin_token)
    request_row = _create_request(client, buyer_token, product, "bring", 12)
    approved = client.post(
        f"/api/admin/requests/{request_row['id']}/approve",
        headers=auth_header(admin_token),
        json={},
    )
    assert approved.status_code == 200, approved.get_json()
    before = _product_stock(client, admin_token, product["id"])
    assert before["physical_qty"] == 0
    assert before["expected_incoming"] == 12
    _advance_to_complete(client, admin_token, request_row["id"])
    after = _product_stock(client, admin_token, product["id"])
    assert after["physical_qty"] == 12
    assert after["available_qty"] == 12
    market = client.get("/api/admin/stock?level=market", headers=auth_header(admin_token)).get_json()
    assert market["stock"][0]["physical_qty"] == 12
    section = client.get("/api/admin/stock?level=section", headers=auth_header(admin_token)).get_json()
    assert any(row["physical_qty"] == 12 for row in section["stock"])


def test_collect_approval_reserves_and_completion_decreases(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.collectstock@example.test")
    product = _create_product(client, admin_token, code="peppers", name="Peppers")
    _adjust(client, admin_token, product["id"], 20)
    request_row = _create_request(client, buyer_token, product, "collect", 7)
    approved = client.post(
        f"/api/admin/requests/{request_row['id']}/approve",
        headers=auth_header(admin_token),
        json={},
    )
    assert approved.status_code == 200, approved.get_json()
    reserved = _product_stock(client, admin_token, product["id"])
    assert reserved["physical_qty"] == 20
    assert reserved["reserved_qty"] == 7
    assert reserved["available_qty"] == 13
    _advance_to_complete(client, admin_token, request_row["id"])
    done = _product_stock(client, admin_token, product["id"])
    assert done["physical_qty"] == 13
    assert done["reserved_qty"] == 0
    assert done["available_qty"] == 13


def test_insufficient_stock_blocks_collect_approval(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.shortstock@example.test")
    product = _create_product(client, admin_token, code="onions", name="Onions")
    _adjust(client, admin_token, product["id"], 3)
    request_row = _create_request(client, buyer_token, product, "collect", 5)
    blocked = client.post(
        f"/api/admin/requests/{request_row['id']}/approve",
        headers=auth_header(admin_token),
        json={},
    )
    assert blocked.status_code == 409
    still = client.get(
        f"/api/admin/requests/{request_row['id']}",
        headers=auth_header(admin_token),
    ).get_json()
    assert still["status"] == "submitted"
    stock = _product_stock(client, admin_token, product["id"])
    assert stock["physical_qty"] == 3
    assert stock["reserved_qty"] == 0


def test_reject_releases_reservation_once(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.releasestock@example.test")
    product = _create_product(client, admin_token, code="dates", name="Dates")
    _adjust(client, admin_token, product["id"], 10)
    request_row = _create_request(client, buyer_token, product, "collect", 4)
    # Current lifecycle rejects only submitted requests, so reserve through
    # the stock service after linking, then reject is not the path. Release
    # is exercised by calling reject on a submitted request (no-op) and by
    # a dedicated service retry below.
    rejected = client.post(
        f"/api/admin/requests/{request_row['id']}/reject",
        headers=auth_header(admin_token),
        json={"reason": "No slot"},
    )
    assert rejected.status_code == 200
    stock = _product_stock(client, admin_token, product["id"])
    assert stock["reserved_qty"] == 0

    from stock_service import apply_close_stock, apply_collect_reserve
    from models.logistics_request import LogisticsRequest
    from db import db

    held = _create_request(client, buyer_token, product, "collect", 4)
    with app.app_context():
        row = LogisticsRequest.query.get(held["id"])
        apply_collect_reserve(row, None)
        db.session.commit()
        apply_close_stock(row, None, "first release")
        db.session.commit()
        apply_close_stock(row, None, "second release")
        db.session.commit()
    stock = _product_stock(client, admin_token, product["id"])
    assert stock["physical_qty"] == 10
    assert stock["reserved_qty"] == 0
    movements = client.get(
        f"/api/admin/stock/movements?request_id={held['id']}&movement_type=release",
        headers=auth_header(admin_token),
    ).get_json()
    assert movements["total"] == 1


def test_repeat_complete_does_not_double_stock(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.idemstock@example.test")
    product = _create_product(client, admin_token, code="lemons", name="Lemons")
    request_row = _create_request(client, buyer_token, product, "bring", 6)
    client.post(
        f"/api/admin/requests/{request_row['id']}/approve",
        headers=auth_header(admin_token),
        json={},
    )
    _advance_to_complete(client, admin_token, request_row["id"])
    again = client.post(
        f"/api/admin/requests/{request_row['id']}/complete",
        headers=auth_header(admin_token),
        json={},
    )
    assert again.status_code == 400
    from stock_service import apply_bring_complete
    from models.logistics_request import LogisticsRequest
    from db import db

    with app.app_context():
        row = LogisticsRequest.query.get(request_row["id"])
        apply_bring_complete(row, None)
        db.session.commit()
    stock = _product_stock(client, admin_token, product["id"])
    assert stock["physical_qty"] == 6


def test_negative_adjustment_is_blocked(client, app):
    admin_token = _admin_token(client, app)
    product = _create_product(client, admin_token, code="mint", name="Mint")
    _adjust(client, admin_token, product["id"], 2)
    blocked = client.post(
        "/api/admin/stock/adjust",
        headers=auth_header(admin_token),
        json={"product_id": product["id"], "quantity_delta": -3, "notes": "too much"},
    )
    assert blocked.status_code == 409
    stock = _product_stock(client, admin_token, product["id"])
    assert stock["physical_qty"] == 2


def test_movement_history_filters_and_pagination(client, app):
    admin_token = _admin_token(client, app)
    product = _create_product(client, admin_token, code="figs", name="Figs")
    _adjust(client, admin_token, product["id"], 1)
    client.post(
        "/api/admin/stock/adjust",
        headers=auth_header(admin_token),
        json={
            "product_id": product["id"],
            "quantity_delta": 2,
            "idempotency_key": "figs-second",
        },
    )
    page = client.get(
        f"/api/admin/stock/movements?product_id={product['id']}&movement_type=adjust&page=1&per_page=1",
        headers=auth_header(admin_token),
    )
    assert page.status_code == 200
    body = page.get_json()
    assert body["per_page"] == 1
    assert body["total"] >= 2
    assert len(body["movements"]) == 1
    assert body["movements"][0]["movement_type"] == "adjust"


def test_intelligence_shortage_alert(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.alertstock@example.test")
    product = _create_product(client, admin_token, code="sardines", name="Sardines", section_code="fish")
    _adjust(client, admin_token, product["id"], 2)
    _create_request(client, buyer_token, product, "collect", 9)
    intel = client.get(
        f"/api/admin/intelligence?product_id={product['id']}",
        headers=auth_header(admin_token),
    ).get_json()
    row = intel["products"][0]
    assert row["in_stock"] == 2
    assert row["demand"] == 9
    assert row["shortage"] == 7
    alerts = client.get("/api/admin/intelligence/alerts", headers=auth_header(admin_token)).get_json()
    assert any(item["product_id"] == product["id"] for item in alerts["alerts"])
    overview = client.get("/api/admin/overview", headers=auth_header(admin_token))
    assert overview.status_code == 200
    assert overview.get_json()["stock"]["shortage_alert_count"] >= 1


def test_habata_workload_without_hardcoded_one_job_cap(client, app):
    admin_token = _admin_token(client, app)
    buyer_token, _ = register_and_login(client, "buyer.workload@example.test")
    first = client.post(
        "/api/requests",
        headers=auth_header(buyer_token),
        json={
            "operation_type": "bring",
            "product_name": "Free text one",
            "quantity": 1,
            "expected_date": "2026-12-31",
        },
    ).get_json()["request"]
    second = client.post(
        "/api/requests",
        headers=auth_header(buyer_token),
        json={
            "operation_type": "bring",
            "product_name": "Free text two",
            "quantity": 1,
            "expected_date": "2026-12-31",
        },
    ).get_json()["request"]
    for request_id in (first["id"], second["id"]):
        approved = client.post(
            f"/api/admin/requests/{request_id}/approve",
            headers=auth_header(admin_token),
            json={},
        )
        assert approved.status_code == 200
    habata = client.get("/api/habata", headers=auth_header(admin_token)).get_json()["habata"][0]
    assert habata["max_concurrent_jobs"] is None
    buildings = client.get("/api/admin/buildings", headers=auth_header(admin_token)).get_json()["buildings"]
    first_assign = client.post(
        f"/api/admin/requests/{first['id']}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "08:00-10:00",
            "building_id": buildings[0]["id"],
            "habata_id": habata["id"],
        },
    )
    assert first_assign.status_code == 200, first_assign.get_json()
    second_assign = client.post(
        f"/api/admin/requests/{second['id']}/assign",
        headers=auth_header(admin_token),
        json={
            "assigned_date": "2026-12-31",
            "assigned_time_slot": "10:00-12:00",
            "building_id": buildings[1]["id"],
            "habata_id": habata["id"],
        },
    )
    assert second_assign.status_code == 200, second_assign.get_json()
    workload = client.get("/api/admin/habata", headers=auth_header(admin_token)).get_json()
    team = next(item for item in workload["habata"] if item["id"] == habata["id"])
    assert team["workload"] == 2
    assert team["available"] is True
