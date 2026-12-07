"""US National Weather Service public API adapter."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://api.weather.gov"
USER_AGENT = "Alpine-OSINT-Collection/0.7.0 (https://github.com/Hanzet22/hg-alpine-packages)"
DEFAULT_TIMEOUT = 25


class ProviderError(RuntimeError):
    """Safe provider-facing error."""


def _get(url: str) -> dict[str, Any]:
    if not url.startswith(API_BASE + "/"):
        raise ProviderError("NWS returned an unexpected API URL")
    req = urllib.request.Request(url, headers={"Accept": "application/geo+json, application/ld+json", "User-Agent": USER_AGENT}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as response:
            if response.status != 200:
                raise ProviderError(f"NWS API returned HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ProviderError("NWS has no forecast grid for these coordinates or resource") from None
        if error.code == 429:
            raise ProviderError("NWS rate limit reached; wait several seconds before retrying") from None
        raise ProviderError(f"NWS API request failed (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError) as error:
        reason = error.reason.__class__.__name__ if isinstance(error, urllib.error.URLError) and error.reason else "timeout or network error"
        raise ProviderError(f"Could not reach NWS API ({reason})") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("NWS returned invalid UTF-8 JSON") from None
    if not isinstance(payload, dict):
        raise ProviderError("NWS returned an unexpected JSON document")
    return payload


def get_forecast(latitude: float, longitude: float, *, hourly: bool = False) -> dict[str, Any]:
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ProviderError("coordinates are outside valid latitude/longitude bounds")
    points_url = f"{API_BASE}/points/{latitude:.4f},{longitude:.4f}"
    point = _get(points_url)
    properties = point.get("properties") or {}
    forecast_url = properties.get("forecastHourly" if hourly else "forecast")
    if not isinstance(forecast_url, str) or not forecast_url.startswith(API_BASE + "/"):
        raise ProviderError("NWS point response did not provide a valid forecast URL")
    forecast = _get(forecast_url)
    return {
        "provider": "US National Weather Service",
        "product": "hourly-forecast" if hourly else "forecast",
        "point": {"latitude": latitude, "longitude": longitude, "url": points_url},
        "forecast_url": forecast_url,
        "properties": forecast.get("properties", {}),
    }


def get_alerts(area: str) -> dict[str, Any]:
    normalized = area.strip().upper()
    if not normalized.isalpha() or len(normalized) not in (2,):
        raise ProviderError("--area must be a two-letter US state or territory code")
    query = urllib.parse.urlencode({"area": normalized})
    payload = _get(f"{API_BASE}/alerts/active?{query}")
    features = payload.get("features")
    if not isinstance(features, list):
        raise ProviderError("NWS alerts response did not contain a features array")
    return {
        "provider": "US National Weather Service",
        "product": "active-alerts",
        "area": normalized,
        "count": len(features),
        "features": features,
    }


def print_result(function, *args, **kwargs: Any) -> int:
    try:
        result = function(*args, **kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
