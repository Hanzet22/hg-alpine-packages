"""Bounded public Companies House company registry adapter.

Only organization-level company metadata and filing-history metadata are returned.
Officer, PSC, people-search, registered-address and contact fields are deliberately
not exposed by this adapter.
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.company-information.service.gov.uk"
USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"


class ProviderError(RuntimeError):
    """Raised when Companies House input, credentials or response validation fails."""


def _request(path: str, params: dict | None = None, timeout: int = 20) -> tuple[dict, str]:
    api_key = os.getenv("COMPANIES_HOUSE_API_KEY", "").strip()
    if not api_key:
        raise ProviderError("set COMPANIES_HOUSE_API_KEY; keep the key outside the source tree")
    if not path.startswith("/") or ".." in path:
        raise ProviderError("invalid Companies House API path")
    url = BASE_URL + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    token = base64.b64encode((api_key + ":").encode("utf-8")).decode("ascii")
    request = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": "Basic " + token,
        "User-Agent": USER_AGENT,
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(5 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise ProviderError("Companies House rejected the API key (HTTP 401)") from None
        if error.code == 404:
            raise ProviderError("Companies House record was not found (HTTP 404)") from None
        if error.code == 429:
            raise ProviderError("Companies House rate limit reached (HTTP 429); wait for the window to reset") from None
        raise ProviderError(f"Companies House API returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ProviderError("Companies House API is unavailable or timed out") from None
    if len(raw) > 5 * 1024 * 1024:
        raise ProviderError("Companies House response exceeds 5 MiB")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ProviderError("Companies House returned invalid JSON") from None
    if not isinstance(payload, dict):
        raise ProviderError("Companies House returned an unexpected response")
    return payload, url


def _company_number(value: str) -> str:
    number = value.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{1,10}", number):
        raise ProviderError("company number must contain 1-10 letters or digits")
    return number


def _company_record(item: dict) -> dict:
    allowed = ("company_number", "company_name", "title", "company_status", "type",
               "company_type", "date_of_creation", "date_of_cessation", "jurisdiction")
    result = {key: item[key] for key in allowed if item.get(key) is not None}
    sic = item.get("sic_codes")
    if isinstance(sic, list):
        result["sic_codes"] = [str(code) for code in sic[:20] if isinstance(code, (str, int))]
    for field in ("accounts", "confirmation_statement"):
        value = item.get(field)
        if isinstance(value, dict):
            result[field] = {key: value[key] for key in ("next_due", "next_made_up_to", "overdue")
                             if key in value}
    return result


def search_companies(query: str, *, limit: int = 20, start_index: int = 0) -> dict:
    term = query.strip()
    if not term or len(term) > 120 or any(ord(char) < 32 for char in term):
        raise ProviderError("company search query must contain 1-120 printable characters")
    if not 1 <= limit <= 50:
        raise ProviderError("limit must be between 1 and 50")
    if not 0 <= start_index <= 10000:
        raise ProviderError("start_index must be between 0 and 10000")
    payload, url = _request("/search/companies", {
        "q": term, "items_per_page": limit, "start_index": start_index
    })
    items = payload.get("items", [])
    if not isinstance(items, list):
        raise ProviderError("Companies House returned an unexpected company list")
    return {
        "provider": "UK Companies House Public Data API",
        "source_url": url,
        "results": [_company_record(item) for item in items[:limit] if isinstance(item, dict)],
        "pagination": {"start_index": start_index, "items_per_page": limit,
                       "total_results": payload.get("total_results")},
        "note": "UK company-register records only. Search matches are candidates, not identity proof. Registered addresses, officers, persons with significant control, personal contact data and people-search endpoints are intentionally excluded.",
    }


def get_company(company_number: str) -> dict:
    number = _company_number(company_number)
    payload, url = _request("/company/" + urllib.parse.quote(number, safe=""))
    return {
        "provider": "UK Companies House Public Data API",
        "source_url": url,
        "result": _company_record(payload),
        "note": "Company-level registry metadata only. This response deliberately omits registered office address, officers, persons with significant control and personal data.",
    }


def get_filing_history(company_number: str, *, limit: int = 20, start_index: int = 0) -> dict:
    number = _company_number(company_number)
    if not 1 <= limit <= 50:
        raise ProviderError("limit must be between 1 and 50")
    if not 0 <= start_index <= 10000:
        raise ProviderError("start_index must be between 0 and 10000")
    payload, url = _request(
        "/company/" + urllib.parse.quote(number, safe="") + "/filing-history",
        {"items_per_page": limit, "start_index": start_index},
    )
    items = payload.get("items", [])
    if not isinstance(items, list):
        raise ProviderError("Companies House returned an unexpected filing list")
    rows = []
    for item in items[:limit]:
        if isinstance(item, dict):
            rows.append({key: item[key] for key in
                         ("transaction_id", "date", "type", "category", "pages", "paper_filed")
                         if item.get(key) is not None})
    return {
        "provider": "UK Companies House Public Data API",
        "source_url": url,
        "company_number": number,
        "results": rows,
        "pagination": {"start_index": start_index, "items_per_page": limit,
                       "total_count": payload.get("total_count")},
        "note": "Filing metadata only; free-text descriptions, document contents, officer details and personal data are omitted.",
    }


def print_result(function, *args, **kwargs) -> int:
    try:
        print(json.dumps(function(*args, **kwargs), ensure_ascii=False, indent=2))
        return 0
    except ProviderError as error:
        import sys
        print(f"Companies House provider error: {error}", file=sys.stderr)
        return 2
