"""Live OpenAQ API v3 adapter for public air-quality monitoring metadata."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://api.openaq.org/v3"
API_KEY_ENV = "OPENAQ_API_KEY"
USER_AGENT = "Alpine-OSINT-Collection/0.7.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
DEFAULT_TIMEOUT = 20


class ProviderError(RuntimeError):
    """A safe, user-facing provider error."""


def _request_json(path: str, params: dict[str, str | int], timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if not api_key:
        raise ProviderError(
            f"{API_KEY_ENV} is required. Create an OpenAQ API key and export it; "
            "the key is read only from the environment and is never printed."
        )
    if not path.startswith("/") or ".." in path:
        raise ProviderError("invalid provider endpoint")

    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{API_BASE}{path}?{query}",
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "X-API-Key": api_key,
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status != 200:
                raise ProviderError(f"OpenAQ returned HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise ProviderError("OpenAQ rejected the API key (HTTP 401). Check OPENAQ_API_KEY.") from None
        if error.code == 403:
            raise ProviderError("OpenAQ denied this request (HTTP 403). Check API access and terms.") from None
        if error.code == 404:
            raise ProviderError("OpenAQ endpoint or resource was not found (HTTP 404).") from None
        if error.code == 429:
            reset = error.headers.get("x-ratelimit-reset", "")
            remaining = error.headers.get("x-ratelimit-remaining", "")
            detail = f"; rate-limit reset: {reset}" if reset else ""
            if remaining:
                detail += f"; remaining: {remaining}"
            raise ProviderError(f"OpenAQ rate limit reached (HTTP 429){detail}. Wait before retrying.") from None
        raise ProviderError(f"OpenAQ request failed (HTTP {error.code}).") from None
    except urllib.error.URLError as error:
        reason = error.reason.__class__.__name__ if error.reason else "network error"
        raise ProviderError(f"Could not reach OpenAQ ({reason}). Check connectivity and retry.") from None
    except TimeoutError:
        raise ProviderError(f"OpenAQ request timed out after {timeout} seconds.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("OpenAQ returned a response that was not valid UTF-8 JSON.") from None

    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise ProviderError("OpenAQ response did not match the expected v3 results schema.")
    return payload


def _attributions(licenses: Any, provider: Any, owner: Any) -> list[dict[str, str]]:
    result = [{"name": "OpenAQ", "url": "https://openaq.org/"}]
    if isinstance(provider, dict) and provider.get("name"):
        result.append({"name": str(provider["name"]), "url": ""})
    if isinstance(owner, dict) and owner.get("name"):
        result.append({"name": str(owner["name"]), "url": ""})
    if isinstance(licenses, list):
        for license_item in licenses:
            if not isinstance(license_item, dict):
                continue
            attribution = license_item.get("attribution")
            if isinstance(attribution, dict) and attribution.get("name"):
                result.append({
                    "name": str(attribution["name"]),
                    "url": str(attribution.get("url") or ""),
                })
            if license_item.get("name"):
                result.append({
                    "name": f"License: {license_item['name']}",
                    "url": "",
                })
    deduplicated: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in result:
        key = (item["name"], item["url"])
        if key not in seen:
            seen.add(key)
            deduplicated.append(item)
    return deduplicated


def _normalize_location(item: dict[str, Any]) -> dict[str, Any]:
    country = item.get("country") if isinstance(item.get("country"), dict) else {}
    provider = item.get("provider") if isinstance(item.get("provider"), dict) else {}
    owner = item.get("owner") if isinstance(item.get("owner"), dict) else {}
    coordinates = item.get("coordinates") if isinstance(item.get("coordinates"), dict) else {}
    sensors = item.get("sensors") if isinstance(item.get("sensors"), list) else []
    normalized_sensors = []
    for sensor in sensors:
        if not isinstance(sensor, dict):
            continue
        parameter = sensor.get("parameter") if isinstance(sensor.get("parameter"), dict) else {}
        normalized_sensors.append({
            "id": sensor.get("id"),
            "name": sensor.get("name"),
            "parameter": parameter.get("name"),
            "units": parameter.get("units"),
        })
    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "locality": item.get("locality"),
        "country": {
            "code": country.get("code"),
            "name": country.get("name"),
        },
        "coordinates": {
            "latitude": coordinates.get("latitude"),
            "longitude": coordinates.get("longitude"),
        },
        "provider": {"id": provider.get("id"), "name": provider.get("name")},
        "owner": {"id": owner.get("id"), "name": owner.get("name")},
        "is_monitor": item.get("isMonitor"),
        "is_mobile": item.get("isMobile"),
        "sensors": normalized_sensors,
        "attribution": _attributions(item.get("licenses"), provider, owner),
        "source_url": f"https://api.openaq.org/v3/locations/{item.get('id')}",
    }


def get_locations(
    *,
    iso: str | None = None,
    coordinates: str | None = None,
    radius: int = 1000,
    limit: int = 100,
    page: int = 1,
) -> dict[str, Any]:
    """Fetch live public monitoring locations from OpenAQ API v3."""
    if bool(iso) == bool(coordinates):
        raise ProviderError("provide exactly one filter: --iso or --coordinates LAT,LON")
    if iso and not re.fullmatch(r"[A-Za-z]{2}", iso):
        raise ProviderError("--iso must be a two-letter ISO 3166-1 alpha-2 country code")
    if not 1 <= limit <= 1000:
        raise ProviderError("--limit must be between 1 and 1000")
    if page < 1:
        raise ProviderError("--page must be at least 1")
    if not 1 <= radius <= 25000:
        raise ProviderError("--radius must be between 1 and 25000 metres")

    params: dict[str, str | int] = {"limit": limit, "page": page}
    if iso:
        params["iso"] = iso.upper()
    if coordinates:
        try:
            latitude_text, longitude_text = coordinates.split(",", maxsplit=1)
            latitude, longitude = float(latitude_text), float(longitude_text)
        except (ValueError, TypeError):
            raise ProviderError("--coordinates must be LATITUDE,LONGITUDE") from None
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ProviderError("coordinates are outside valid latitude/longitude bounds")
        params["coordinates"] = f"{latitude:.4f},{longitude:.4f}"
        params["radius"] = radius

    payload = _request_json("/locations", params)
    meta = payload.get("meta") or {}
    return {
        "provider": "OpenAQ",
        "api_version": "v3",
        "retrieved_from": f"{API_BASE}/locations",
        "attribution_notice": "Attribute OpenAQ and the data provider/owner; retain each location's licence attribution.",
        "meta": {
            "page": meta.get("page", page),
            "limit": meta.get("limit", limit),
            "found": meta.get("found"),
        },
        "results": [
            _normalize_location(item)
            for item in payload["results"]
            if isinstance(item, dict)
        ],
    }


def print_locations(**kwargs: Any) -> int:
    try:
        result = get_locations(**kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
