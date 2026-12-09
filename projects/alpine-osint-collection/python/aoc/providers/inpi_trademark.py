"""Official INPI API PI Marques word-mark search adapter."""
from __future__ import annotations
import json
import os
import re
import ipaddress
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, build_opener

USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
AUTH_URL = "https://api-gateway.inpi.fr/services/uaa/api/authenticate"
LOGIN_URL = "https://api-gateway.inpi.fr/auth/login"
SEARCH_URL = "https://api-gateway.inpi.fr/services/apidiffusion/api/marques/search"
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 20
PRIVATE_KEYS = {"deposant", "depotit", "applicant", "applicants", "applicantidentifier",
                "owner", "owners", "representativelastname", "representative_lastname"}


class ProviderError(ValueError):
    """Invalid word-mark query, limit, or missing INPI credentials."""


def _build_session():
    jar = CookieJar()
    return build_opener(HTTPCookieProcessor(jar)), jar


def _cookie_values(jar):
    return {cookie.name: cookie.value for cookie in jar}


def _request(opener, url, data=None, headers=None, method=None):
    request_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    request_headers.update(headers or {})
    request = urllib.request.Request(url, data=data, headers=request_headers,
                                     method=method or ("POST" if data is not None else "GET"))
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("INPI API returned HTTP " + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("INPI API unavailable or timed out") from None
    if len(raw) > MAX_BYTES:
        raise RuntimeError("INPI response exceeds 5 MiB limit")
    return raw


def _decode_json(raw, stage):
    if not raw:
        return {}
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise RuntimeError("INPI " + stage + " returned invalid JSON") from None


def _query_expression(term, mode):
    value = str(term or "").strip()
    if not value or len(value) > 120 or any(ord(ch) < 32 for ch in value):
        raise ProviderError("word-mark term must contain 1-120 printable characters")
    if any(ch in value for ch in '[]()=?*\\\";'):
        raise ProviderError("word-mark term contains reserved INPI query syntax")
    if re.search(r"\b(?:ET|OU|SAUF)\b", value, flags=re.IGNORECASE):
        raise ProviderError("word-mark term contains a reserved INPI Boolean operator")
    if not re.fullmatch(r"[\wÀ-ÖØ-öø-ÿ0-9 .,'&/-]+", value, flags=re.UNICODE):
        raise ProviderError("word-mark term contains unsupported characters")
    if mode == "contains":
        return "[NGram_mark=" + value + "]"
    if mode == "prefix":
        return "[Mark_Exp=" + value + "*]"
    raise ProviderError("use inpi:search:WORDMARK or inpi:prefix:WORDMARK")


def _sanitize(value):
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    if isinstance(value, dict):
        private_keys = {item.replace("_", "") for item in PRIVATE_KEYS}
        return {
            key: _sanitize(item)
            for key, item in value.items()
            if str(key).casefold().replace("_", "") not in private_keys
        }
    return value


def search(query: str, limit: int = 20):
    """Search official INPI FR/EU/WO trademark collections by word mark."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
        raise ProviderError("limit must be 1-200")
    raw_query = str(query or "").strip()
    lowered = raw_query.casefold()
    if lowered.startswith("inpi:search:"):
        mode, term = "contains", raw_query[len("inpi:search:"):].strip()
    elif lowered.startswith("inpi:prefix:"):
        mode, term = "prefix", raw_query[len("inpi:prefix:"):].strip()
    else:
        raise ProviderError("use inpi:search:WORDMARK or inpi:prefix:WORDMARK")
    expression = _query_expression(term, mode)

    username = os.getenv("INPI_API_USERNAME", "").strip()
    password = os.getenv("INPI_API_PASSWORD", "")
    if not username or not password:
        raise ProviderError("set INPI_API_USERNAME and INPI_API_PASSWORD after activating INPI API PI access for the Marques collection")
    forwarded_for = os.getenv("INPI_X_FORWARDED_FOR", "").strip()
    if not forwarded_for:
        raise ProviderError("set INPI_X_FORWARDED_FOR to the public egress IP required by INPI for quota management")
    try:
        forwarded_ip = ipaddress.ip_address(forwarded_for)
    except ValueError:
        raise ProviderError("INPI_X_FORWARDED_FOR must be a valid public IP address") from None
    if not forwarded_ip.is_global:
        raise ProviderError("INPI_X_FORWARDED_FOR must be a globally routable public IP address")

    opener, jar = _build_session()
    _request(opener, AUTH_URL, method="GET")
    cookies = _cookie_values(jar)
    xsrf = cookies.get("XSRF-TOKEN")
    if not xsrf:
        raise RuntimeError("INPI authentication bootstrap did not set an XSRF-TOKEN cookie")

    login_body = json.dumps({"username": username, "password": password, "rememberMe": True}).encode("utf-8")
    login_raw = _request(
        opener, LOGIN_URL, data=login_body,
        headers={"X-XSRF-TOKEN": xsrf, "Content-Type": "application/json",
                 "Accept": "application/json, text/plain, */*"},
        method="POST",
    )
    login_data = _decode_json(login_raw, "login")
    cookies = _cookie_values(jar)
    access_token = cookies.get("access_token") or (
        login_data.get("access_token") if isinstance(login_data, dict) else None
    )
    refresh_token = cookies.get("refresh_token") or cookies.get("session_token") or (
        login_data.get("refresh_token") if isinstance(login_data, dict) else None
    )
    if not isinstance(access_token, str) or not access_token:
        raise RuntimeError("INPI login did not provide an access token")
    if not isinstance(refresh_token, str) or not refresh_token:
        raise RuntimeError("INPI login did not provide a refresh/session token")

    cookie_header = "XSRF-TOKEN=" + xsrf + "; access_token=" + access_token + "; session_token=" + refresh_token
    body = {
        "collections": ["FR", "EU", "WO"],
        "query": expression,
        "fields": "ApplicationNumber,Mark,ClassNumber,MarkCurrentStatusCode",
        "position": 0,
        "size": limit,
    }
    payload = _decode_json(_request(
        opener, SEARCH_URL, data=json.dumps(body).encode("utf-8"),
        headers={"X-XSRF-TOKEN": xsrf, "Cookie": cookie_header,
                 "X-Forwarded-For": forwarded_for,
                 "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    ), "trademark search")
    if not isinstance(payload, (dict, list)):
        raise RuntimeError("INPI returned an unexpected trademark search response")
    return (
        "INPI API PI Marques (official FR/EU/WO word-mark search)",
        SEARCH_URL,
        {
            "query_mode": mode,
            "query_expression": expression,
            "collections": ["FR", "EU", "WO"],
            "position": 0,
            "size": limit,
            "upstream_response": _sanitize(payload),
            "coverage_note": "FR marks from 1976 (active and inactive), EU marks in force from 1996, and WO marks in force from 1891, as documented by INPI API PI v1.0.",
            "privacy_note": "Only application number, mark, class and current status are requested; applicant/depositor and representative identity fields are removed.",
            "access_note": "Requires an activated DATA INPI technical account with Marques API access. Credentials are read locally and are never stored in AOC.",
            "validation_status": "Mock-tested; live authentication and response mapping remain unvalidated until an authorized account is configured.",
        },
    )
