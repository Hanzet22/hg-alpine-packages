"""Official EUIPO eSearch Plus trademark search adapter.

This adapter targets the EUIPO Trademark Search API only. It does not claim
coverage of the separate TMview API or all national registers.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
MAX_BYTES = 5 * 1024 * 1024


class ProviderError(ValueError):
    """Invalid EUIPO query or missing API subscription credentials."""


def _read_json(request):
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("EUIPO upstream HTTP " + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("EUIPO API unavailable or timed out") from None
    if len(raw) > MAX_BYTES:
        raise RuntimeError("EUIPO response exceeds 5 MiB limit")
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise RuntimeError("EUIPO returned invalid JSON") from None


def search(query: str, limit: int = 20):
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
        raise ProviderError("limit must be 1-50")
    term = str(query or "").strip()
    if term.lower().startswith("euipo:sandbox:"):
        environment = "sandbox"
        term = term[len("euipo:sandbox:"):].strip()
    else:
        environment = "production"
    if term.lower().startswith("euipo:search:"):
        term = term[len("euipo:search:"):].strip()
    elif term.lower().startswith("search:"):
        term = term[len("search:"):].strip()
    if not term or len(term) > 200 or any(ord(ch) < 32 for ch in term):
        raise ProviderError("use euipo:search:WORDMARK with 1-200 printable characters")
    if any(ch in term for ch in ('"', "\\", ";", "(", ")", ",", "=", "<", ">", "!", "~")):
        raise ProviderError("query contains reserved RSQL syntax characters")

    client_id = os.getenv("EUIPO_CLIENT_ID", "").strip()
    client_secret = os.getenv("EUIPO_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise ProviderError("set EUIPO_CLIENT_ID and EUIPO_CLIENT_SECRET after registering an EUIPO API app and subscribing to Trademark Search")

    auth_host = "https://auth.euipo.europa.eu" if environment == "production" else "https://auth-sandbox.euipo.europa.eu"
    api_host = "https://api.euipo.europa.eu" if environment == "production" else "https://api-sandbox.euipo.europa.eu"
    token_url = auth_host + "/oidc/accessToken"
    form = urllib.parse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "client_credentials",
        "scope": "uid",
    }).encode("utf-8")
    token_request = urllib.request.Request(
        token_url, data=form,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                 "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    token_data = _read_json(token_request)
    access_token = token_data.get("access_token") if isinstance(token_data, dict) else None
    if not isinstance(access_token, str) or not access_token:
        raise RuntimeError("EUIPO authorization response did not contain an access token")

    endpoint = api_host + "/trademark-search/trademarks"
    params = {
        "query": 'wordMarkSpecification.verbalElement=="' + term + '"',
        "page": 0,
        "size": min(limit, 50),
    }
    request = urllib.request.Request(
        endpoint + "?" + urllib.parse.urlencode(params),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                 "Authorization": "Bearer " + access_token,
                 "X-IBM-Client-Id": client_id},
        method="GET",
    )
    payload = _read_json(request)
    if not isinstance(payload, dict) or not isinstance(payload.get("trademarks"), list):
        raise RuntimeError("EUIPO returned an unexpected trademark search response")
    rows = payload["trademarks"][:limit]
    return (
        "EUIPO Trademark Search API (eSearch Plus)",
        endpoint,
        {
            "environment": environment,
            "results": rows,
            "returned": len(rows),
            "total_elements": payload.get("totalElements"),
            "total_pages": payload.get("totalPages"),
            "page": payload.get("page", 0),
            "size": payload.get("size", min(limit, 50)),
            "coverage_note": "EUIPO database only. This is not the separate TMview API and does not represent all 81 TMview countries.",
            "access_note": "Requires an EUIPO account, registered API application, approved Trademark Search subscription, accepted terms and environment-specific credentials.",
            "daily_quota_note": "The newly announced TMview API quota is separate; do not apply it to this eSearch Plus endpoint.",
        },
    )
