"""Admin stock intelligence. Figures come from catalogue requests and balances.

Definitions used by this student extension, not confirmed market formulas:
- supply: completed bring quantity in the filter window
- demand: collect quantity still open (submitted, approved, scheduled, in_progress)
- in_stock: physical quantity
- reserved: reserved quantity
- available: physical minus reserved
- expected_supply: bring quantity approved, scheduled, or in_progress
- shortage: max(0, demand - available - expected_supply)
"""

from models.logistics_request import LogisticsRequest
from models.product import Product
from models.stock import StockBalance
from qty import as_qty

OPEN_DEMAND_STATUSES = {"submitted", "approved", "scheduled", "in_progress"}
EXPECTED_SUPPLY_STATUSES = {"approved", "scheduled", "in_progress"}
SUPPLY_STATUSES = {"completed"}


def _matches_filters(product, section_id, product_id):
    if product_id and product.id != product_id:
        return False
    if section_id and product.section_id != section_id:
        return False
    return True


def _request_date(logistics_request):
    return logistics_request.assigned_date or logistics_request.expected_date


def product_intelligence(section_id=None, product_id=None, building_id=None, date_from=None, date_to=None):
    products = Product.query.order_by(Product.name.asc()).all()
    balances = StockBalance.query.all()
    requests = LogisticsRequest.query.filter(LogisticsRequest.product_id.isnot(None)).all()

    stock_by_product = {}
    for balance in balances:
        if building_id is not None and balance.building_id != building_id:
            continue
        bucket = stock_by_product.setdefault(
            balance.product_id, {"physical": 0.0, "reserved": 0.0}
        )
        bucket["physical"] += as_qty(balance.physical_qty)
        bucket["reserved"] += as_qty(balance.reserved_qty)

    rows = []
    for product in products:
        if not _matches_filters(product, section_id, product_id):
            continue
        stock = stock_by_product.get(product.id, {"physical": 0.0, "reserved": 0.0})
        physical = stock["physical"]
        reserved = stock["reserved"]
        available = physical - reserved
        supply = 0.0
        demand = 0.0
        expected_supply = 0.0
        for item in requests:
            if item.product_id != product.id:
                continue
            if building_id is not None and item.assigned_building_id not in {None, building_id}:
                if item.assigned_building_id != building_id:
                    continue
            item_date = _request_date(item)
            if date_from and item_date and item_date < date_from:
                continue
            if date_to and item_date and item_date > date_to:
                continue
            qty = as_qty(item.quantity)
            if item.operation_type == "bring" and item.status in SUPPLY_STATUSES:
                supply += qty
            if item.operation_type == "collect" and item.status in OPEN_DEMAND_STATUSES:
                demand += qty
            if item.operation_type == "bring" and item.status in EXPECTED_SUPPLY_STATUSES:
                expected_supply += qty
        shortage = max(0.0, demand - available - expected_supply)
        rows.append({
            "product_id": product.id,
            "product_code": product.code,
            "product_name": product.name,
            "unit": product.unit,
            "section_id": product.section_id,
            "section_name": product.section.name if product.section else None,
            "supply": supply,
            "demand": demand,
            "in_stock": physical,
            "reserved": reserved,
            "available": available,
            "expected_supply": expected_supply,
            "shortage": shortage,
            "shortage_alert": shortage > 0,
        })
    return rows


def shortage_alerts(**filters):
    return [row for row in product_intelligence(**filters) if row["shortage_alert"]]


def market_totals(rows):
    keys = (
        "supply",
        "demand",
        "in_stock",
        "reserved",
        "available",
        "expected_supply",
        "shortage",
    )
    totals = {key: 0.0 for key in keys}
    for row in rows:
        for key in keys:
            totals[key] += as_qty(row[key])
    totals["shortage_alert_count"] = sum(1 for row in rows if row["shortage_alert"])
    totals["product_count"] = len(rows)
    return totals
