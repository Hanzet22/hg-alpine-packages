from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

DEVELOPMENT_CATALOG = Path(__file__).resolve().parents[2] / "data" / "catalog.json"
SYSTEM_CATALOG = Path("/usr/share/aoc/catalog.json")
DEFAULT_CATALOG = SYSTEM_CATALOG if SYSTEM_CATALOG.is_file() else DEVELOPMENT_CATALOG
CATALOG = Path(os.environ.get("AOC_CATALOG", DEFAULT_CATALOG))
ALLOWED_SCOPES = {
    "authorized-domain-research",
    "authorized-web-assets",
    "public-web-content",
    "user-provided-media",
    "public-datasets",
    "public-environment-data",
}


def load_catalog() -> dict:
    with CATALOG.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_catalog() -> int:
    try:
        data = load_catalog()
    except (OSError, json.JSONDecodeError) as error:
        print(f"cannot load catalog: {error}", file=sys.stderr)
        return 2

    errors: list[str] = []
    categories = data.get("categories", [])
    entries = data.get("entries", [])
    category_ids = {item.get("id") for item in categories}
    entry_ids = [entry.get("id") for entry in entries]

    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not categories or not entries:
        errors.append("categories and entries must not be empty")
    if len(entry_ids) != len(set(entry_ids)):
        errors.append("entry IDs must be unique")

    required = ("id", "name", "category", "description", "url", "scope")
    for entry in entries:
        if any(not entry.get(key) for key in required):
            errors.append(f"{entry.get('id', '<unknown>')}: missing required metadata")
            continue
        if entry["category"] not in category_ids:
            errors.append(f"{entry['id']}: unknown category {entry['category']}")
        parsed = urlparse(entry["url"])
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"{entry['id']}: URL must be an HTTPS URL")
        if entry["scope"] not in ALLOWED_SCOPES:
            errors.append(f"{entry['id']}: unsupported scope {entry['scope']}")

    if errors:
        for error in errors:
            print(f"invalid: {error}", file=sys.stderr)
        return 2

    print(f"Catalog valid: {len(entries)} entries across {len(categories)} categories.")
    return 0


def catalog_list() -> int:
    for category in load_catalog().get("categories", []):
        print(f"{category['id']}\t{category['name']}")
    return 0


def catalog_search(query: str, category: str | None, limit: int, output_json: bool) -> int:
    binary = shutil.which("osint-core")
    if not binary:
        print("osint-core is not installed or not on PATH.", file=sys.stderr)
        return 2
    command = [binary, "search", "--catalog", str(CATALOG), "--query", query, "--limit", str(limit)]
    if category:
        command.extend(["--category", category])
    if output_json:
        command.append("--json")
    return subprocess.run(command, check=False).returncode


def main() -> int:
    parser = argparse.ArgumentParser(prog="osint", description="Alpine OSINT Collection")
    sub = parser.add_subparsers(dest="command", required=True)
    catalog = sub.add_parser("catalog", help="Browse the local source catalog")
    catalog_sub = catalog.add_subparsers(dest="catalog_command", required=True)
    catalog_sub.add_parser("list", help="List catalog categories")
    catalog_sub.add_parser("validate", help="Validate local catalog metadata")
    search = catalog_sub.add_parser("search", help="Search catalog metadata")
    search.add_argument("query", help="Search term")
    search.add_argument("--category", help="Restrict results to a category ID")
    search.add_argument("--limit", type=int, default=50, help="Maximum results (default: 50)")
    search.add_argument("--json", action="store_true", help="Print structured JSON results")
    sub.add_parser("version", help="Show version")
    args = parser.parse_args()

    if args.command == "version":
        from aoc import __version__
        print(f"aoc {__version__}")
        return 0
    if args.catalog_command == "list":
        return catalog_list()
    if args.catalog_command == "validate":
        return validate_catalog()
    if args.catalog_command == "search":
        if args.limit < 1:
            parser.error("--limit must be greater than zero")
        return catalog_search(args.query, args.category, args.limit, args.json)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
