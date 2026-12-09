"""Official IP Australia Trade Mark Search API adapter.

Only the documented read-only quick-search endpoint is used. The public API
description does not publish the complete response schema, pagination or
rate limits, so the adapter preserves the bounded upstream JSON and remains
unvalidated until access is confirmed through the official developer portal.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 20


class ProviderError(ValueError):
    """Invalid query or missing IP Australia API access credentials."""


def _json(request):
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("IP Australia API returned HTTP " + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("IP Australia API unavailable or timed out") from None
    if len(raw) > MAX_BYTES:
        raise RuntimeError("IP Australia API response exceeds 5 MiB limit")
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise RuntimeError("IP Australia API returned invalid JSON") from None


def search(query: str, limit: int = 20):
    """Search official Australian word marks.

    Selectors:
      ipau:search:WORDMARK
      ipau:sandbox:search:WORDMARK

    The documented quick-search API does not publish pagination or a result
    limit in its public description. limit is therefore an output guard,
    not an upstream pagination parameter.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
        raise ProviderError("limit must be 1-50")

    term = str(query or "").strip()
    if term.lower().startswith("ipau:sandbox:"):
        environment = "sandbox"
        term = term[len("ipau:sandbox:"):]
    else:
        environment = "production"
    if term.lower().startswith("ipau:search:"):
        term = term[len("ipau:search:"):]
    elif term.lower().startswith("search:"):
        term = term[len("search:"):]
    term = term.strip()
    if not term or len(term) > 200 or any(ord(ch) < 32 for ch in term):
        raise ProviderError("use ipau:search:WORDMARK with 1-200 printable characters")

    client_id = os.getenv("IPAUSTRALIA_CLIENT_ID", "").strip()
    client_secret = os.getenv("IPAUSTRALIA_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise ProviderError(
            "set IPAUSTRALIA_CLIENT_ID and IPAUSTRALIA_CLIENT_SECRET after registering "
            "an IP Australia developer application and requesting API access"
        )

    host = "https://test.api.ipaustralia.gov.au" if environment == "sandbox" else "https://production.api.ipaustralia.gov.au"
    token_url = host + "/public/external-token-api/v1/access_token"
    form = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }).encode("utf-8")
    token_request = urllib.request.Request(
        token_url,
        data=form,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    token_data = _json(token_request)
    access_token = token_data.get("access_token") if isinstance(token_data, dict) else None
    token_type = token_data.get("token_type", "Bearer") if isinstance(token_data, dict) else "Bearer"
    if not isinstance(access_token, str) or not access_token or token_type != "Bearer":
        raise RuntimeError("IP Australia authorization response did not contain a Bearer access token")

    endpoint = host + "/public/australian-trade-mark-search-api/v1/search/quick"
    body = {
        "query": term,
        "sort": {"field": "NUMBER", "direction": "ASCENDING"},
        "filters": {"quickSearchType": ["WORD"]},
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": "Bearer " + access_token,
        },
        method="POST",
    )
    payload = _json(request)
    if not isinstance(payload, (dict, list)):
        raise RuntimeError("IP Australia returned an unexpected JSON response")

    if isinstance(payload, list):
        bounded_response = payload[:limit]
        returned = len(bounded_response)
    else:
        bounded_response = payload
        returned = None
    return (
        "IP Australia Trade Mark Search API",
        endpoint,
        {
            "environment": environment,
            "query_type": "WORD",
            "returned": returned,
            "upstream_response": bounded_response,
            "pagination": "not-documented",
            "limit_note": "The requested limit is not applied upstream because pagination and result-limit parameters are not documented; response size is capped at 5 MiB.",
            "coverage_note": "Australian national trademark quick search only. This is not a multi-country TMview or WIPO Global Brand Database connector.",
            "access_note": "Requires registered IP Australia developer application, API access approval and environment-specific OAuth client credentials.",
            "validation_status": "adapter-implemented-unvalidated; confirm response mapping, quotas and production subscription in the official developer portal.",
        },
    )
