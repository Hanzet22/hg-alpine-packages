"""NOAA NCEI Climate Data Online API v2 adapter."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://www.ncei.noaa.gov/cdo-web/api/v2"
TOKEN_ENV = "NOAA_CDO_TOKEN"
USER_AGENT = "Alpine-OSINT-Collection/0.7.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
DEFAULT_TIMEOUT = 25
ALLOWED_ENDPOINTS = {"datasets", "datacategories", "datatypes", "locationcategories", "locations", "stations", "data"}


class ProviderError(RuntimeError):
    """Safe provider-facing error."""


def request(endpoint: str, *, params: dict[str, str | int] | None = None) -> dict[str, Any]:
    token = os.environ.get(TOKEN_ENV, "").strip()
    if not token:
        raise ProviderError(f"{TOKEN_ENV} is required; obtain a token from https://www.ncei.noaa.gov/cdo-web/token")
    if endpoint not in ALLOWED_ENDPOINTS:
        raise ProviderError("unsupported NOAA CDO endpoint")
    query = urllib.parse.urlencode(params or {})
    url = f"{API_BASE}/{endpoint}" + (f"?{query}" if query else "")
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT, "token": token}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as response:
            if response.status != 200:
                raise ProviderError(f"NOAA CDO returned HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        messages = {401: "NOAA CDO rejected NOAA_CDO_TOKEN", 403: "NOAA CDO denied access; check token and endpoint permissions", 404: "NOAA CDO endpoint or resource was not found", 429: "NOAA CDO rate limit reached; wait before retrying"}
        raise ProviderError(f"{messages.get(error.code, 'NOAA CDO request failed')} (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError) as error:
        reason = error.reason.__class__.__name__ if isinstance(error, urllib.error.URLError) and error.reason else "timeout or network error"
        raise ProviderError(f"Could not reach NOAA CDO ({reason})") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("NOAA CDO returned invalid UTF-8 JSON") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise ProviderError("NOAA CDO response did not contain a results array")
    return payload


def _paged(endpoint: str, *, limit: int = 100, offset: int = 0, **filters: str) -> dict[str, Any]:
    if not 1 <= limit <= 1000:
        raise ProviderError("--limit must be between 1 and 1000")
    if offset < 0:
        raise ProviderError("--offset must be zero or greater")
    params: dict[str, str | int] = {"limit": limit, "offset": offset}
    params.update({key: value for key, value in filters.items() if value})
    payload = request(endpoint, params=params)
    return {
        "provider": "NOAA NCEI Climate Data Online",
        "api_version": "v2",
        "endpoint": endpoint,
        "retrieved_from": f"{API_BASE}/{endpoint}",
        "metadata": payload.get("metadata", {}),
        "results": payload["results"],
    }


def get_datasets(*, limit: int = 100, offset: int = 0, start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
    filters = {}
    if start_date:
        filters["startdate"] = start_date
    if end_date:
        filters["enddate"] = end_date
    return _paged("datasets", limit=limit, offset=offset, **filters)


def get_stations(*, datasetid: str, limit: int = 100, offset: int = 0, locationid: str | None = None, start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
    if not datasetid.strip():
        raise ProviderError("--datasetid is required")
    filters = {"datasetid": datasetid}
    if locationid:
        filters["locationid"] = locationid
    if start_date:
        filters["startdate"] = start_date
    if end_date:
        filters["enddate"] = end_date
    return _paged("stations", limit=limit, offset=offset, **filters)


def get_data(*, datasetid: str, start_date: str, end_date: str, stationid: str | None = None, locationid: str | None = None, datatypeid: str | None = None, limit: int = 100, offset: int = 0) -> dict[str, Any]:
    if not datasetid.strip() or not start_date.strip() or not end_date.strip():
        raise ProviderError("--datasetid, --start-date and --end-date are required")
    if end_date < start_date:
        raise ProviderError("--end-date must not be earlier than --start-date")
    filters = {"datasetid": datasetid, "startdate": start_date, "enddate": end_date}
    for key, value in (("stationid", stationid), ("locationid", locationid), ("datatypeid", datatypeid)):
        if value:
            filters[key] = value
    return _paged("data", limit=limit, offset=offset, **filters)


def print_result(function, **kwargs: Any) -> int:
    try:
        result = function(**kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
