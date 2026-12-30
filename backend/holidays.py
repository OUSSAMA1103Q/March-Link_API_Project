"""Look up Tunisian public holidays from Nager.Date. No API key is used.

This is a warning source only. A holiday date does not block scheduling,
and it does not mean Bir El Kassaa is closed.
"""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime

HOLIDAY_TIMEOUT_SECONDS_DEFAULT = "8"
_CACHE = {}


def holiday_api_base():
    return os.getenv("HOLIDAY_API_BASE", "https://nagerholidays.com/api/v4/Holidays/TN")


def holiday_timeout_seconds():
    return float(os.getenv("HOLIDAY_TIMEOUT_SECONDS", HOLIDAY_TIMEOUT_SECONDS_DEFAULT))


def holiday_url(year):
    return f"{holiday_api_base().rstrip('/')}/{int(year)}"


def _fetch_year(year):
    if year in _CACHE:
        return _CACHE[year]

    url = holiday_url(year)
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "MarcheLinkStudentMVP/0.4",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=holiday_timeout_seconds()) as response:
            status = response.status
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return {
            "ok": False,
            "request_url": url,
            "http_status": exc.code,
            "message": "The public holiday calendar could not be loaded.",
            "holidays": [],
        }
    except Exception:
        return {
            "ok": False,
            "request_url": url,
            "message": (
                "The public holiday calendar could not be loaded. "
                "Scheduling still works."
            ),
            "holidays": [],
        }

    if not isinstance(payload, list):
        return {
            "ok": False,
            "request_url": url,
            "http_status": status,
            "message": "The public holiday calendar returned an unexpected response.",
            "holidays": [],
        }

    holidays = []
    for row in payload:
        if not isinstance(row, dict) or not row.get("date"):
            continue
        types = row.get("holidayTypes") or row.get("types") or []
        if types and "Public" not in types:
            continue
        holidays.append(
            {
                "date": row["date"],
                "name": row.get("name") or row.get("localName") or "Public holiday",
                "countryCode": row.get("countryCode") or "TN",
            }
        )

    result = {
        "ok": True,
        "request_url": url,
        "http_status": status,
        "holidays": holidays,
    }
    _CACHE[year] = result
    return result


def clear_holiday_cache():
    _CACHE.clear()


def check_tunisia_holiday(target_date):
    """Return a warning payload for one date. Never raises to the caller."""
    if isinstance(target_date, str):
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()

    fetched = _fetch_year(target_date.year)
    base = {
        "date": target_date.isoformat(),
        "country": "TN",
        "request_url": fetched.get("request_url"),
        "http_status": fetched.get("http_status"),
        "blocks_scheduling": False,
        "market_closed_confirmed": False,
    }
    if not fetched.get("ok"):
        base.update(
            {
                "available": False,
                "is_public_holiday": False,
                "holiday_name": None,
                "message": fetched.get("message")
                or "The public holiday calendar could not be loaded. Scheduling still works.",
            }
        )
        return base

    match = next(
        (row for row in fetched["holidays"] if row["date"] == target_date.isoformat()),
        None,
    )
    if not match:
        base.update(
            {
                "available": True,
                "is_public_holiday": False,
                "holiday_name": None,
                "message": None,
            }
        )
        return base

    name = match["name"]
    base.update(
        {
            "available": True,
            "is_public_holiday": True,
            "holiday_name": name,
            "message": (
                f"{target_date.isoformat()} is a Tunisian public holiday: {name}. "
                "This is a warning only. Scheduling is still allowed. "
                "Whether the market is closed is not confirmed."
            ),
        }
    )
    return base
