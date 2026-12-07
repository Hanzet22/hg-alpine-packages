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
        if error.code == 408:
            raise ProviderError("OpenAQ timed out processing this query (HTTP 408). Narrow the date range and retry.") from None
        if error.code == 422:
            raise ProviderError("OpenAQ rejected the query parameters (HTTP 422). Check the sensor ID and date range.") from None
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


def _parse_datetime_filter(value: str | None, option: str) -> tuple[str | None, Any]:
    """Validate an OpenAQ date or ISO-8601 datetime and preserve its input form."""
    if value is None:
        return None, None
    value = value.strip()
    if not value:
        raise ProviderError(f"{option} must not be empty")
    from datetime import date, datetime, time
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            parsed = datetime.combine(date.fromisoformat(value), time.min)
        except ValueError:
            raise ProviderError(f"{option} must be a valid ISO date or ISO-8601 datetime") from None
        return value, parsed
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ProviderError(f"{option} must be a valid ISO date or ISO-8601 datetime") from None
    if parsed.tzinfo is not None:
        parsed = parsed.replace(tzinfo=None)
    return value, parsed


def _normalize_measurement(item: dict[str, Any], sensor_id: int) -> dict[str, Any]:
    parameter = item.get("parameter") if isinstance(item.get("parameter"), dict) else {}
    flag_info = item.get("flagInfo") if isinstance(item.get("flagInfo"), dict) else {}
    period = item.get("period") if isinstance(item.get("period"), dict) else {}
    coordinates = item.get("coordinates") if isinstance(item.get("coordinates"), dict) else None
    coverage = item.get("coverage") if isinstance(item.get("coverage"), dict) else None

    def datetime_pair(value: Any) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            return None
        return {"utc": value.get("utc"), "local": value.get("local")}

    return {
        "value": item.get("value"),
        "flag_info": {"has_flags": flag_info.get("hasFlags")},
        "parameter": {
            "id": parameter.get("id"),
            "name": parameter.get("name"),
            "units": parameter.get("units"),
            "display_name": parameter.get("displayName"),
        },
        "period": {
            "label": period.get("label"),
            "interval": period.get("interval"),
            "datetime_from": datetime_pair(period.get("datetimeFrom")),
            "datetime_to": datetime_pair(period.get("datetimeTo")),
        } if period else None,
        "coordinates": {
            "latitude": coordinates.get("latitude"),
            "longitude": coordinates.get("longitude"),
        } if coordinates else None,
        "summary": item.get("summary"),
        "coverage": {
            "expected_count": coverage.get("expectedCount"),
            "expected_interval": coverage.get("expectedInterval"),
            "observed_count": coverage.get("observedCount"),
            "observed_interval": coverage.get("observedInterval"),
            "percent_complete": coverage.get("percentComplete"),
            "percent_coverage": coverage.get("percentCoverage"),
            "datetime_from": datetime_pair(coverage.get("datetimeFrom")),
            "datetime_to": datetime_pair(coverage.get("datetimeTo")),
        } if coverage else None,
        "source_url": f"{API_BASE}/sensors/{sensor_id}/measurements",
    }


def get_measurements(
    sensor_id: int,
    *,
    datetime_from: str | None = None,
    datetime_to: str | None = None,
    limit: int = 100,
    page: int = 1,
) -> dict[str, Any]:
    """Fetch original public measurements for one OpenAQ sensor."""
    if isinstance(sensor_id, bool) or not isinstance(sensor_id, int) or sensor_id < 1:
        raise ProviderError("sensor_id must be a positive integer")
    if not 1 <= limit <= 1000:
        raise ProviderError("--limit must be between 1 and 1000")
    if page < 1:
        raise ProviderError("--page must be at least 1")

    from_value, from_parsed = _parse_datetime_filter(datetime_from, "--datetime-from")
    to_value, to_parsed = _parse_datetime_filter(datetime_to, "--datetime-to")
    if from_parsed is not None and to_parsed is not None and from_parsed >= to_parsed:
        raise ProviderError("--datetime-from must be earlier than --datetime-to")

    params: dict[str, str | int] = {"limit": limit, "page": page}
    if from_value is not None:
        params["datetime_from"] = from_value
    if to_value is not None:
        params["datetime_to"] = to_value

    endpoint = f"/sensors/{sensor_id}/measurements"
    payload = _request_json(endpoint, params)
    meta = payload.get("meta") or {}
    return {
        "provider": "OpenAQ",
        "api_version": "v3",
        "sensor_id": sensor_id,
        "retrieved_from": f"{API_BASE}{endpoint}",
        "attribution_notice": (
            "Attribute OpenAQ. Retain upstream provider/owner and licence attribution "
            "from the sensor's parent location metadata."
        ),
        "meta": {
            "page": meta.get("page", page),
            "limit": meta.get("limit", limit),
            "found": meta.get("found"),
        },
        "results": [
            _normalize_measurement(item, sensor_id)
            for item in payload["results"]
            if isinstance(item, dict)
        ],
    }


def print_measurements(sensor_id: int, **kwargs: Any) -> int:
    try:
        result = get_measurements(sensor_id, **kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
