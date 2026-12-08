"""Open-Meteo historical weather API adapter."""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://archive-api.open-meteo.com/v1/archive"
USER_AGENT = "Alpine-OSINT-Collection/0.7.0 (https://github.com/Hanzet22/hg-alpine-packages)"
DEFAULT_TIMEOUT = 30
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_RANGE_DAYS = 31
MIN_DATE = dt.date(1940, 1, 1)
HOURLY_VARIABLES = {
    "temperature_2m", "relative_humidity_2m", "dew_point_2m",
    "apparent_temperature", "precipitation", "rain", "snowfall",
    "pressure_msl", "surface_pressure", "cloud_cover",
    "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m",
}
DAILY_VARIABLES = {
    "weather_code", "temperature_2m_max", "temperature_2m_min",
    "apparent_temperature_max", "apparent_temperature_min",
    "precipitation_sum", "rain_sum", "snowfall_sum",
    "precipitation_hours", "sunrise", "sunset", "sunshine_duration",
    "daylight_duration", "wind_speed_10m_max", "wind_gusts_10m_max",
    "wind_direction_10m_dominant", "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
}


class ProviderError(RuntimeError):
    """Safe provider-facing error."""


def _parse_date(value: str, option: str) -> dt.date:
    try:
        parsed = dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ProviderError(f"{option} must use YYYY-MM-DD format") from None
    if parsed.isoformat() != value:
        raise ProviderError(f"{option} must use YYYY-MM-DD format")
    if parsed < MIN_DATE:
        raise ProviderError("--start-date cannot be earlier than 1940-01-01")
    if parsed > dt.date.today():
        raise ProviderError("historical weather dates cannot be in the future")
    return parsed


def _variables(value: str | None, allowed: set[str], option: str) -> str | None:
    if value is None:
        return None
    items = [item.strip() for item in value.split(",") if item.strip()]
    if not items or len(items) > 12 or len(items) != len(set(items)):
        raise ProviderError(f"{option} must contain 1-12 unique variable names")
    invalid = sorted(set(items) - allowed)
    if invalid:
        raise ProviderError(f"{option} contains unsupported variable(s): {', '.join(invalid)}")
    return ",".join(items)


def get_historical_weather(
    latitude: float,
    longitude: float,
    *,
    start_date: str,
    end_date: str,
    hourly: str | None = "temperature_2m,precipitation,wind_speed_10m",
    daily: str | None = "temperature_2m_max,temperature_2m_min,precipitation_sum",
    timezone: str = "UTC",
) -> dict[str, Any]:
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ProviderError("coordinates are outside valid latitude/longitude bounds")
    start = _parse_date(start_date, "--start-date")
    end = _parse_date(end_date, "--end-date")
    if end < start:
        raise ProviderError("--end-date must be on or after --start-date")
    if (end - start).days + 1 > MAX_RANGE_DAYS:
        raise ProviderError(f"date range cannot exceed {MAX_RANGE_DAYS} days")

    hourly_values = _variables(hourly, HOURLY_VARIABLES, "--hourly")
    daily_values = _variables(daily, DAILY_VARIABLES, "--daily")
    if hourly_values is None and daily_values is None:
        raise ProviderError("at least one of --hourly or --daily must be requested")
    if not isinstance(timezone, str) or not re.fullmatch(r"[A-Za-z0-9_+./-]{1,64}", timezone):
        raise ProviderError("--timezone must be a valid timezone identifier")

    params = {
        "latitude": f"{latitude:.5f}",
        "longitude": f"{longitude:.5f}",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": timezone,
    }
    if hourly_values:
        params["hourly"] = hourly_values
    if daily_values:
        params["daily"] = daily_values
    url = f"{API_BASE}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT) as response:
            if response.status != 200:
                raise ProviderError(f"Open-Meteo API returned HTTP {response.status}")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise ProviderError("Open-Meteo rate limit reached; wait before retrying") from None
        raise ProviderError(f"Open-Meteo API request failed (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError) as error:
        reason = error.reason.__class__.__name__ if isinstance(error, urllib.error.URLError) and error.reason else "timeout or network error"
        raise ProviderError(f"Could not reach Open-Meteo API ({reason})") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ProviderError("Open-Meteo response exceeded the 4 MiB safety limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("Open-Meteo returned invalid UTF-8 JSON") from None
    if not isinstance(payload, dict) or payload.get("error") is True:
        reason = payload.get("reason") if isinstance(payload, dict) else None
        raise ProviderError(f"Open-Meteo returned an invalid response{': ' + str(reason) if reason else ''}")
    return {
        "provider": "Open-Meteo Historical Weather API",
        "license": "CC BY 4.0",
        "attribution": "Weather data by Open-Meteo.com",
        "source_url": "https://open-meteo.com/en/docs/historical-weather-api",
        "request": {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "timezone": timezone,
        },
        "data": payload,
    }


def print_result(function, *args, **kwargs: Any) -> int:
    try:
        result = function(*args, **kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
