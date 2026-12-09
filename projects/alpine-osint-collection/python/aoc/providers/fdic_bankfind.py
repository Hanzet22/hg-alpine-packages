"""Bounded, institution-level FDIC BankFind Suite API adapter.

Only public bank/institution and aggregate regulatory datasets are exposed.
No customer accounts, transactions, account holders, employees, or personal
financial profiles are requested or returned.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.fdic.gov/banks"
USER_AGENT = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 20
MAX_LIMIT = 50

FIELDS = {
    "institutions": (
        "NAME", "CERT", "ACTIVE", "STNAME", "CITY", "WEBADDR", "ASSET",
        "DEP", "NETINC", "ROA", "ROE", "CHARTER", "REGAGNT", "ESTYMD",
        "INSDATE", "ULTCERT", "OFFICES",
    ),
    "financials": (
        "NAME", "CERT", "REPDTE", "ASSET", "DEP", "DEPDOM", "DEPUNINS",
        "LOAN", "NETINC", "ROA", "ROE", "NIMY", "IDT1CER", "RBC1AAJ",
        "P9ASSET",
    ),
    "history": (
        "CERT", "INSTNAME", "EFFDATE", "CHANGECODE", "CHANGECODE_DESC",
        "ACQ_INSTNAME", "PROCDATE", "OFF_NAME", "OFF_NUM",
    ),
    "locations": (
        "CERT", "NAME", "OFFNAME", "OFFNUM", "UNINUM", "CITY", "STALP",
        "ZIP", "LATITUDE", "LONGITUDE", "ESTYMD",
    ),
    "sod": (
        "CERT", "NAME", "BRNUM", "NAMEBR", "CITYBR", "STALPBR", "ZIPBR",
        "DEPSUMBR", "YEAR", "ASSET", "DEP",
    ),
    "failures": (
        "NAME", "CERT", "CITY", "PSTALP", "FAILDATE", "RESDATE", "RESTYPE",
        "TRANSTYPE", "BIDNAME", "ASSET", "DEP", "COST", "FINDFUND",
    ),
}
SORT = {
    "institutions": ("ASSET", "DESC"),
    "financials": ("REPDTE", "DESC"),
    "history": ("EFFDATE", "DESC"),
    "locations": ("CERT", "ASC"),
    "sod": ("YEAR", "DESC"),
    "failures": ("FAILDATE", "DESC"),
}


class ProviderError(RuntimeError):
    """Invalid query or unavailable upstream response."""


def _limit(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_LIMIT:
        raise ProviderError("limit must be 1-50")
    return value


def _cert(value: str) -> str:
    if not re.fullmatch(r"[1-9][0-9]{0,6}", value):
        raise ProviderError("FDIC certificate number must be a positive integer (1-9999999)")
    return value


def _date(value: str, label: str) -> str:
    try:
        parsed = dt.date.fromisoformat(value)
    except ValueError:
        raise ProviderError(f"{label} must be a valid YYYY-MM-DD date") from None
    return parsed.strftime("%Y%m%d")


def _options(parts: list[str], allowed: set[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in parts:
        key, sep, value = item.partition("=")
        key, value = key.strip().lower(), value.strip()
        if not sep or key not in allowed or key in result or not value:
            raise ProviderError("unsupported or duplicate query option")
        if any(ord(char) < 32 for char in value):
            raise ProviderError("query options must contain printable characters only")
        result[key] = value
    return result


def _fetch_json(url: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        raise ProviderError(f"FDIC BankFind returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ProviderError("FDIC BankFind is unreachable or timed out") from None
    if len(raw) > MAX_BYTES:
        raise ProviderError("FDIC BankFind response exceeds the 5 MiB safety limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ProviderError("FDIC BankFind returned invalid JSON") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ProviderError("FDIC BankFind returned an unexpected response shape")
    return payload


def run(query: str, limit: int = 20) -> tuple[str, dict]:
    """Run a constrained BankFind query and return its source URL and records.

    Query forms:
      institutions:NAME[|state=CA|active=true]
      institution:CERT
      financials:CERT[|from=YYYY-MM-DD|to=YYYY-MM-DD]
      history:CERT[|code=510|from=YYYY-MM-DD|to=YYYY-MM-DD]
      locations:CERT[|state=NY|city=New York|zip=10001]
      deposits:CERT[|year=2025|state=NY]
      failures:all[|from=YYYY-MM-DD|to=YYYY-MM-DD|state=CA]
    """
    n = _limit(limit)
    raw = query.strip()
    action, separator, tail = raw.partition(":")
    action = action.lower()
    if not separator or action not in {"institutions", "institution", "financials", "history", "locations", "deposits", "failures"}:
        raise ProviderError(
            "use institutions:NAME, institution:CERT, financials:CERT, history:CERT, "
            "locations:CERT, deposits:CERT, or failures:all"
        )

    parts = tail.split("|")
    subject = parts[0].strip()
    if not subject or len(subject) > 120 or any(ord(ch) < 32 for ch in subject) or '"' in subject or "\\" in subject:
        raise ProviderError("query subject must contain 1-120 printable characters without quotes or backslashes")

    options_allowed = {
        "institutions": {"state", "active", "offset"},
        "institution": {"offset"},
        "financials": {"from", "to", "offset"},
        "history": {"code", "from", "to", "offset"},
        "locations": {"state", "city", "zip", "offset"},
        "deposits": {"year", "state", "offset"},
        "failures": {"from", "to", "state", "offset"},
    }
    opts = _options(parts[1:], options_allowed[action])
    endpoint = "institutions" if action == "institution" else ("sod" if action == "deposits" else action)
    params: dict[str, str] = {
        "format": "json",
        "limit": str(n),
        "offset": "0",
        "fields": ",".join(FIELDS[endpoint]),
        "sort_by": SORT[endpoint][0],
        "sort_order": SORT[endpoint][1],
    }
    if "offset" in opts:
        if not re.fullmatch(r"(?:0|[1-9][0-9]{0,4})", opts["offset"]) or int(opts["offset"]) > 10000:
            raise ProviderError("offset must be between 0 and 10000")
        params["offset"] = opts["offset"]

    filters: list[str] = []
    if action == "institutions":
        if any(ch in subject for ch in ('"', "\\")):
            raise ProviderError("institution name contains unsupported query syntax")
        params["search"] = "NAME:" + subject
        if "state" in opts:
            state = opts["state"].upper()
            if not re.fullmatch(r"[A-Z]{2,3}", state):
                raise ProviderError("state must be a two- or three-letter code")
            filters.append("STALP:" + state)
        if "active" in opts:
            if opts["active"].lower() not in {"true", "false"}:
                raise ProviderError("active must be true or false")
            filters.append("ACTIVE:" + ("1" if opts["active"].lower() == "true" else "0"))
    elif action == "institution":
        cert = _cert(subject)
        filters.append("CERT:" + cert)
    elif action in {"financials", "history", "locations", "deposits"}:
        cert = _cert(subject)
        filters.append("CERT:" + cert)
        if action == "history" and "code" in opts:
            if not re.fullmatch(r"[0-9]{1,3}", opts["code"]):
                raise ProviderError("history code must be a one- to three-digit numeric code")
            filters.append("CHANGECODE:" + opts["code"])
        if action == "locations":
            if "state" in opts:
                state = opts["state"].upper()
                if not re.fullmatch(r"[A-Z]{2,3}", state):
                    raise ProviderError("state must be a two- or three-letter code")
                filters.append("STALP:" + state)
            if "city" in opts:
                city = opts["city"]
                if len(city) > 80 or '"' in city or "\\" in city:
                    raise ProviderError("city must be 1-80 characters without quotes or backslashes")
                filters.append('CITY:"' + city + '"')
            if "zip" in opts:
                if not re.fullmatch(r"[0-9]{5}", opts["zip"]):
                    raise ProviderError("zip must be a five-digit US ZIP code")
                filters.append("ZIP:" + opts["zip"])
        if action == "deposits":
            if "year" in opts:
                if not re.fullmatch(r"19[9][4-9]|20[0-9]{2}|2100", opts["year"]):
                    raise ProviderError("deposit survey year must be between 1994 and 2100")
                filters.append("YEAR:" + opts["year"])
            if "state" in opts:
                state = opts["state"].upper()
                if not re.fullmatch(r"[A-Z]{2,3}", state):
                    raise ProviderError("state must be a two- or three-letter code")
                filters.append("STALPBR:" + state)
    elif action == "failures":
        if subject.lower() != "all":
            raise ProviderError("failures query subject must be 'all'")
        if "state" in opts:
            state = opts["state"].upper()
            if not re.fullmatch(r"[A-Z]{2,3}", state):
                raise ProviderError("state must be a two- or three-letter code")
            filters.append("PSTALP:" + state)

    if action in {"financials", "history", "failures"}:
        start = _date(opts["from"], "from") if "from" in opts else None
        end = _date(opts["to"], "to") if "to" in opts else None
        if bool(start) != bool(end):
            raise ProviderError("date filtering requires both from and to")
        if start and end:
            if end < start:
                raise ProviderError("to date must not be earlier than from date")
            field = "REPDTE" if action == "financials" else ("EFFDATE" if action == "history" else "FAILDATE")
            filters.append(f"{field}:[{start} TO {end}]")
    if filters:
        params["filters"] = " AND ".join(filters)

    url = BASE + "/" + endpoint + "?" + urllib.parse.urlencode(params)
    payload = _fetch_json(url)
    records = []
    allowed = set(FIELDS[endpoint])
    for wrapper in payload.get("data", [])[:n]:
        row = wrapper.get("data", wrapper) if isinstance(wrapper, dict) else None
        if isinstance(row, dict):
            records.append({key: row[key] for key in allowed if key in row})
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    result = {
        "dataset": endpoint,
        "total_count": meta.get("total", payload.get("total", len(records))),
        "offset": int(params["offset"]),
        "records": records,
        "scope": "public institution-level and aggregate regulatory data only; no customer accounts, account holders, private transactions, employee profiling, or personal financial data",
        "attribution": "Source: FDIC BankFind Suite. Verify current FDIC terms and dataset notices before redistribution.",
    }
    return url, result
