"""Fetch a daily forecast from Open-Meteo. No API key is used."""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

def open_meteo_url():
    return os.getenv("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")


def weather_timeout_seconds():
    return float(os.getenv("WEATHER_TIMEOUT_SECONDS", "8"))


FORECAST_LATITUDE = 36.7266
FORECAST_LONGITUDE = 10.2259
FORECAST_TIMEZONE = "Africa/Tunis"

# Open-Meteo daily forecasts cover a limited window around today.
FORECAST_PAST_DAYS = 1
FORECAST_FUTURE_DAYS = 15

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


def forecast_window(today=None):
    today = today or date.today()
    start = today - timedelta(days=FORECAST_PAST_DAYS)
    end = today + timedelta(days=FORECAST_FUTURE_DAYS)
    return start, end


def date_in_forecast_range(target, today=None):
    start, end = forecast_window(today)
    return start <= target <= end


def build_forecast_url(target_date):
    query = urllib.parse.urlencode(
        {
            "latitude": FORECAST_LATITUDE,
            "longitude": FORECAST_LONGITUDE,
            "daily": ",".join(
                [
                    "weather_code",
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_sum",
                    "wind_speed_10m_max",
                ]
            ),
            "timezone": FORECAST_TIMEZONE,
            "start_date": target_date.isoformat(),
            "end_date": target_date.isoformat(),
        }
    )
    return f"{open_meteo_url()}?{query}"


def fetch_daily_forecast(target_date, today=None):
    """Return a dict describing the forecast or a clear failure.

    The dict always includes available True/False so the UI can keep working.
    """
    if isinstance(target_date, str):
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()

    request_url = build_forecast_url(target_date)
    if not date_in_forecast_range(target_date, today=today):
        start, end = forecast_window(today)
        return {
            "available": False,
            "date": target_date.isoformat(),
            "request_url": request_url,
            "message": (
                "No forecast is available for this date. Open-Meteo covers "
                f"{start.isoformat()} through {end.isoformat()}."
            ),
        }

    request = urllib.request.Request(
        request_url,
        headers={"User-Agent": "MarcheLinkStudentMVP/0.5", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=weather_timeout_seconds()) as response:
            status = response.status
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        reason = ""
        try:
            body = json.loads(exc.read().decode("utf-8"))
            reason = body.get("reason") or ""
        except Exception:
            reason = ""
        message = "The weather service returned an error."
        if exc.code == 429:
            message = "The weather service is rate-limited. Try again later."
        elif reason:
            message = f"The weather service could not return a forecast. {reason}"
        return {
            "available": False,
            "date": target_date.isoformat(),
            "request_url": request_url,
            "http_status": exc.code,
            "message": message,
        }
    except Exception:
        return {
            "available": False,
            "date": target_date.isoformat(),
            "request_url": request_url,
            "message": (
                "The weather forecast could not be loaded. The rest of the app still works."
            ),
        }

    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    if target_date.isoformat() not in dates:
        return {
            "available": False,
            "date": target_date.isoformat(),
            "request_url": request_url,
            "http_status": status,
            "message": "No forecast is available for this date.",
        }

    index = dates.index(target_date.isoformat())
    code = (daily.get("weather_code") or [None])[index]
    return {
        "available": True,
        "date": target_date.isoformat(),
        "request_url": request_url,
        "http_status": status,
        "source": "Open-Meteo",
        "timezone": payload.get("timezone") or FORECAST_TIMEZONE,
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
        "forecast": {
            "weather_code": code,
            "summary": WEATHER_CODES.get(code, "See weather code"),
            "temperature_2m_max": (daily.get("temperature_2m_max") or [None])[index],
            "temperature_2m_min": (daily.get("temperature_2m_min") or [None])[index],
            "precipitation_sum": (daily.get("precipitation_sum") or [None])[index],
            "wind_speed_10m_max": (daily.get("wind_speed_10m_max") or [None])[index],
        },
        "map_center_note": (
            "Forecast coordinates use the approximate Bir El Kassaa map center, "
            "not an official building position."
        ),
    }
