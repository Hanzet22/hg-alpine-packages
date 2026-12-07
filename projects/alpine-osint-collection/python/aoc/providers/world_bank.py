"""World Bank Indicators API v2 adapter for aggregate country statistics."""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://api.worldbank.org/v2"
USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
DEFAULT_TIMEOUT = 25
COUNTRY_RE = re.compile(r"^[A-Za-z]{3}$")
INDICATOR_RE = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")


class ProviderError(RuntimeError):
    """Safe provider-facing error."""


def get_indicator(*, country: str, indicator: str, start_year: int, end_year: int,
                  per_page: int = 50, page: int = 1) -> dict[str, Any]:
    country_code = country.strip().upper()
    indicator_code = indicator.strip()
    if not COUNTRY_RE.fullmatch(country_code):
        raise ProviderError("--country must be a three-letter ISO country code")
    if not INDICATOR_RE.fullmatch(indicator_code):
        raise ProviderError("--indicator contains unsupported characters")
    if not (1900 <= start_year <= 2100 and 1900 <= end_year <= 2100):
        raise ProviderError("years must be between 1900 and 2100")
    if end_year < start_year:
        raise ProviderError("--end-year must not be earlier than --start-year")
    if end_year - start_year > 30:
        raise ProviderError("year range must not exceed 30 years")
    if not 1 <= per_page <= 100:
        raise ProviderError("--per-page must be between 1 and 100")
    if page < 1:
        raise ProviderError("--page must be one or greater")

    path = f"{API_BASE}/country/{country_code}/indicator/{urllib.parse.quote(indicator_code, safe='._-')}"
    query = urllib.parse.urlencode({
        "format": "json",
        "date": f"{start_year}:{end_year}",
        "per_page": per_page,
        "page": page,
    })
    request = urllib.request.Request(
        f"{path}?{query}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT) as response:
            if response.status != 200:
                raise ProviderError(f"World Bank API returned HTTP {response.status}")
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise ProviderError("World Bank API rate limit reached; wait before retrying") from None
        raise ProviderError(f"World Bank indicator query failed (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError) as error:
        reason = error.reason.__class__.__name__ if isinstance(error, urllib.error.URLError) and error.reason else "timeout or network error"
        raise ProviderError(f"Could not reach World Bank API ({reason})") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("World Bank API returned invalid UTF-8 JSON") from None
    if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
        raise ProviderError("World Bank response did not contain the expected metadata and records")
    return {
        "provider": "World Bank Indicators API",
        "api_version": "v2",
        "country": country_code,
        "indicator": indicator_code,
        "metadata": payload[0],
        "results": payload[1],
    }


def print_result(function, **kwargs: Any) -> int:
    try:
        result = function(**kwargs)
    except ProviderError as error:
        print(f"provider error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
