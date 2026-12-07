"""USGS FDSN Event Web Service adapter for public earthquake events."""

from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
USER_AGENT = "Alpine-OSINT-Collection/0.7.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
DEFAULT_TIMEOUT = 25


class ProviderError(RuntimeError):
    """Safe provider-facing error."""


def get_events(*, start_date: str, end_date: str, min_magnitude: float | None = None,
               limit: int = 100, offset: int = 1) -> dict[str, Any]:
    try:
        start = dt.date.fromisoformat(start_date)
        end = dt.date.fromisoformat(end_date)
    except (TypeError, ValueError):
        raise ProviderError("dates must use YYYY-MM-DD format") from None
    if end < start:
        raise ProviderError("--end-date must not be earlier than --start-date")
    if (end - start).days > 366:
        raise ProviderError("date range must not exceed 366 days")
    if not 1 <= limit <= 2000:
        raise ProviderError("--limit must be between 1 and 2000")
    if offset < 1:
        raise ProviderError("--offset must be one or greater")
    if min_magnitude is not None and not -2 <= min_magnitude <= 10:
        raise ProviderError("--min-magnitude must be between -2 and 10")

    params: dict[str, str | int | float] = {
        "format": "geojson",
        "starttime": start.isoformat(),
        "endtime": end.isoformat(),
        "limit": limit,
        "offset": offset,
        "orderby": "time",
        "nodata": 204,
    }
    if min_magnitude is not None:
        params["minmagnitude"] = min_magnitude
    url = API_URL + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/geo+json, application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT) as response:
            if response.status == 204:
                payload = {"type": "FeatureCollection", "metadata": {"count": 0}, "features": []}
            elif response.status == 200:
                payload = json.loads(response.read().decode("utf-8"))
            else:
                raise ProviderError(f"USGS returned HTTP {response.status}")
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise ProviderError("USGS rate limit reached; wait before retrying") from None
        raise ProviderError(f"USGS event query failed (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError) as error:
        reason = error.reason.__class__.__name__ if isinstance(error, urllib.error.URLError) and error.reason else "timeout or network error"
        raise ProviderError(f"Could not reach USGS ({reason})") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("USGS returned invalid UTF-8 GeoJSON") from None
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
        raise ProviderError("USGS response did not contain a GeoJSON FeatureCollection")
    return {
        "provider": "USGS Earthquake Hazards Program",
        "service": API_URL,
        "query": {"start_date": start.isoformat(), "end_date": end.isoformat(),
                  "min_magnitude": min_magnitude, "limit": limit, "offset": offset},
        "metadata": payload.get("metadata", {}),
        "features": payload["features"],
    }


def print_result(function, **kwargs: Any) -> int:
    try:
        result = function(**kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
