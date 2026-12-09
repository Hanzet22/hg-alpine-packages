"""Bounded public GLEIF Legal Entity Identifier (LEI) lookup."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.gleif.org/api/v1"
USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"


class ProviderError(RuntimeError):
    """Raised when GLEIF input or response validation fails."""


def _request(url: str, timeout: int = 20) -> dict:
    request = urllib.request.Request(
        url, headers={"Accept": "application/vnd.api+json", "User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(5 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as error:
        raise ProviderError(f"GLEIF API returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ProviderError("GLEIF API is unavailable or timed out") from None
    if len(raw) > 5 * 1024 * 1024:
        raise ProviderError("GLEIF response exceeds 5 MiB")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ProviderError("GLEIF returned invalid JSON") from None
    if not isinstance(payload, dict):
        raise ProviderError("GLEIF returned an unexpected response")
    return payload


def _record(item: dict) -> dict:
    attributes = item.get("attributes", {})
    entity = attributes.get("entity", {}) if isinstance(attributes, dict) else {}
    registration = attributes.get("registration", {}) if isinstance(attributes, dict) else {}
    legal_name = entity.get("legalName", {}) if isinstance(entity, dict) else {}
    legal_address = entity.get("legalAddress", {}) if isinstance(entity, dict) else {}
    return {
        "lei": attributes.get("lei") or item.get("id"),
        "legal_name": legal_name.get("name") if isinstance(legal_name, dict) else None,
        "entity_status": entity.get("status") if isinstance(entity, dict) else None,
        "legal_jurisdiction": entity.get("legalJurisdiction") if isinstance(entity, dict) else None,
        "entity_category": entity.get("category") if isinstance(entity, dict) else None,
        "legal_address_country": legal_address.get("country") if isinstance(legal_address, dict) else None,
        "registration_status": registration.get("status") if isinstance(registration, dict) else None,
        "initial_registration_date": registration.get("initialRegistrationDate") if isinstance(registration, dict) else None,
        "last_update_date": registration.get("lastUpdateDate") if isinstance(registration, dict) else None,
        "next_renewal_date": registration.get("nextRenewalDate") if isinstance(registration, dict) else None,
    }


def search_entities(name: str, *, country: str | None = None, limit: int = 20, page: int = 1) -> dict:
    term = name.strip()
    if not term or len(term) > 160 or any(ord(char) < 32 for char in term):
        raise ProviderError("company name must contain 1-160 printable characters")
    if not 1 <= limit <= 50:
        raise ProviderError("limit must be between 1 and 50")
    if not 1 <= page <= 100:
        raise ProviderError("page must be between 1 and 100")
    params = {"filter[entity.legalName]": term, "page[number]": page, "page[size]": limit}
    if country is not None:
        country_code = country.strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", country_code):
            raise ProviderError("country must be a two-letter ISO 3166-1 alpha-2 code")
        params["filter[entity.legalAddress.country]"] = country_code
    url = BASE_URL + "/lei-records?" + urllib.parse.urlencode(params)
    payload = _request(url)
    data = payload.get("data", [])
    if not isinstance(data, list):
        raise ProviderError("GLEIF returned an unexpected LEI record list")
    meta = payload.get("meta", {})
    pagination = meta.get("pagination", {}) if isinstance(meta, dict) else {}
    return {
        "provider": "Global Legal Entity Identifier Foundation (GLEIF) API",
        "source_url": url,
        "results": [_record(item) for item in data[:limit] if isinstance(item, dict)],
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total": pagination.get("total"),
            "last_page": pagination.get("lastPage"),
        },
        "note": "Public legal-entity reference data only. Name matches are candidates, not proof of identity or beneficial ownership; GLEIF coverage is limited to entities with LEIs. Verify records against official local registries.",
    }


def get_entity(lei: str) -> dict:
    code = lei.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{20}", code):
        raise ProviderError("LEI must be exactly 20 alphanumeric characters")
    url = BASE_URL + "/lei-records/" + code
    payload = _request(url)
    item = payload.get("data")
    if not isinstance(item, dict):
        raise ProviderError("GLEIF returned an unexpected LEI record")
    return {"provider": "Global Legal Entity Identifier Foundation (GLEIF) API",
            "source_url": url, "result": _record(item),
            "note": "Public legal-entity reference data only; registration status and reported data are not a guarantee of current operational status or creditworthiness."}


def print_result(function, *args, **kwargs) -> int:
    try:
        print(json.dumps(function(*args, **kwargs), ensure_ascii=False, indent=2))
        return 0
    except ProviderError as error:
        import sys
        print(f"GLEIF provider error: {error}", file=sys.stderr)
        return 2
