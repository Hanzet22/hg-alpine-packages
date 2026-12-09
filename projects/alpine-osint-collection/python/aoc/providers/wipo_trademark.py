"""WIPO-first trademark research launcher and 194-member office directory.

The WIPO Global Brand Database is intentionally browser-only: WIPO prohibits
automated querying and automatic/bulk downloads. This module never scrapes or
submits a search to the Global Brand Database.
"""
from __future__ import annotations
import json
from pathlib import Path

INDEX_PATH = Path(__file__).resolve().parents[3] / "data" / "brand-trademark-jurisdictions.json"
WIPO_GBD = "https://branddb.wipo.int/en/"
WIPO_COVERAGE = "https://branddb.wipo.int/en/coverage"
WIPO_MADRID = "https://www.wipo.int/en/web/emadrid/find-and-monitor"
WIPO_OFFICES = "https://www.wipo.int/en/web/country-profiles/directory-ip-offices"
WIPO_MEMBERS = "https://www.wipo.int/en/web/about-wipo/member-states"


class ProviderError(ValueError):
    """Invalid local directory selector."""


def _index():
    try:
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise RuntimeError("WIPO jurisdiction index is unavailable or invalid") from None


def _sources():
    return [
        {"name": "WIPO Global Brand Database", "url": WIPO_GBD, "role": "primary cross-border and participating national/regional collections", "access": "manual-browser-only"},
        {"name": "WIPO Madrid Find and Monitor", "url": WIPO_MADRID, "role": "international Madrid registrations and designated-member status", "access": "official-browser-portal"},
        {"name": "WIPO GBD Data Coverage", "url": WIPO_COVERAGE, "role": "verify participating collections, record counts and coverage periods", "access": "official-browser-portal"},
        {"name": "WIPO Directory of IP Offices", "url": WIPO_OFFICES, "role": "discover responsible national or regional IP office", "access": "official-directory"},
        {"name": "WIPO Member States", "url": WIPO_MEMBERS, "role": "source for 194-member jurisdiction index", "access": "official-directory"},
    ]


def search(query, limit=20):
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
        raise ProviderError("limit must be 1-50")
    term = str(query or "").strip()
    if not term:
        raise ProviderError("use wipo:coverage, wipo:directory, country:NAME, or wipo:search:BRAND")
    index = _index()
    jurisdictions = index["jurisdiction_records"]
    lowered = term.casefold()

    if lowered in {"wipo:coverage", "coverage"}:
        return ("WIPO Member State jurisdiction discovery index", WIPO_MEMBERS, {
            "coverage": index["coverage_semantics"], "total_jurisdictions": index["count"],
            "returned": min(limit, len(jurisdictions)), "records": jurisdictions[:limit],
            "national_registry_connectors": 0, "sources": _sources(),
            "warning": "194 WIPO members are indexed for office discovery; this does not mean 194 national trademark registers are connected or API-searchable."
        })
    if lowered in {"wipo:directory", "directory", "wipo:offices"}:
        return ("WIPO Directory of Intellectual Property Offices", WIPO_OFFICES, {
            "sources": _sources(), "total_jurisdictions": index["count"],
            "records": jurisdictions[:limit],
            "note": "Open the relevant office's own trademark register; registry-specific access is not inferred."
        })
    if lowered.startswith("country:"):
        country = term.split(":", 1)[1].strip()
        if not country or len(country) > 120:
            raise ProviderError("country selector must contain a country name")
        matches = [row for row in jurisdictions if row["name"].casefold() == country.casefold()]
        if not matches:
            raise ProviderError("country not found in the 194-member WIPO index; use the official office directory for non-member territories")
        return ("WIPO country and national IP-office discovery", WIPO_OFFICES, {
            "country": matches[0], "sources": _sources(),
            "note": "This identifies the WIPO member jurisdiction only. Verify the current trademark register, coverage and terms with the office."
        })

    if lowered.startswith("wipo:search:"):
        brand = term[len("wipo:search:"):].strip()
    elif lowered.startswith("brand:"):
        brand = term[len("brand:"):].strip()
    else:
        brand = term
    if not brand or len(brand) > 200 or any(ord(ch) < 32 for ch in brand):
        raise ProviderError("brand search term must contain 1-200 printable characters")
    return ("WIPO-first manual trademark search launcher", WIPO_GBD, {
        "search_term_to_enter_manually": brand,
        "primary_source": {"name": "WIPO Global Brand Database", "url": WIPO_GBD},
        "international_register": {"name": "WIPO Madrid Find and Monitor", "url": WIPO_MADRID},
        "national_office_directory": {"name": "WIPO Directory of IP Offices", "url": WIPO_OFFICES},
        "coverage_verification": {"name": "WIPO GBD Data Coverage", "url": WIPO_COVERAGE},
        "sources": _sources(), "access_mode": "manual-browser-only",
        "automated_query_performed": False,
        "notice": "AOC does not submit this term to WIPO. Enter it manually in the official portal; automated querying and automatic/bulk downloading of the WIPO Global Brand Database are prohibited.",
        "legal_notice": "Search results are not legal clearance. Verify relevant national/regional registers, goods/services classes, status and dates."
    })
