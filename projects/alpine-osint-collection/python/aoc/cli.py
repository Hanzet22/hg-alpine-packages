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

    required = ("id", "name", "category", "description", "url", "scope", "access")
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
        access = entry.get("access", {})
        if not all(access.get(key) is not None for key in ("mode", "network", "authentication", "execution", "integration_status")):
            errors.append(f"{entry['id']}: incomplete access metadata")
        status = access.get("integration_status")
        if status not in {"catalog-reference-only", "implemented"}:
            errors.append(f"{entry['id']}: unsupported AOC integration status")
        if status == "implemented" and not access.get("adapter"):
            errors.append(f"{entry['id']}: implemented provider is missing adapter metadata")

    if errors:
        for error in errors:
            print(f"invalid: {error}", file=sys.stderr)
        return 2

    print(f"Catalog valid: {len(entries)} entries across {len(categories)} categories.")
    return 0


def catalog_list(output_json: bool = False) -> int:
    data = load_catalog()
    categories = data.get("categories", [])
    counts: dict[str, int] = {}
    for entry in data.get("entries", []):
        counts[entry["category"]] = counts.get(entry["category"], 0) + 1

    result = [
        {**category, "entry_count": counts.get(category["id"], 0)}
        for category in categories
    ]
    if output_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for category in result:
            print(f"{category['id']}\t{category['name']}\t{category['entry_count']} entries")
    return 0


def catalog_show(entry_id: str, output_json: bool = False) -> int:
    entry = next(
        (item for item in load_catalog().get("entries", []) if item.get("id") == entry_id),
        None,
    )
    if entry is None:
        print(f"catalog entry not found: {entry_id}", file=sys.stderr)
        return 1
    if output_json:
        print(json.dumps(entry, ensure_ascii=False, indent=2))
    else:
        for key in ("name", "id", "category", "description", "url", "scope"):
            print(f"{key}: {entry.get(key, '')}")
        print(f"access: {json.dumps(entry.get('access', {}), ensure_ascii=False)}")
    return 0


def _run_core(action: str, category: str | None, output_format: str, output: str | None,
              query: str | None = None, limit: int = 50, legacy_json: bool = False) -> int:
    binary = shutil.which("osint-core")
    if not binary:
        print("osint-core is not installed or not on PATH.", file=sys.stderr)
        return 2
    command = [
        binary, action, "--catalog", str(CATALOG),
        "--format", output_format,
    ]
    if category:
        command.extend(["--category", category])
    if output:
        command.extend(["--output", output])
    if query is not None:
        command.extend(["--query", query, "--limit", str(limit)])
    if legacy_json:
        command.append("--json")
    return subprocess.run(command, check=False).returncode


def catalog_search(query: str, category: str | None, limit: int, output_json: bool,
                   output_format: str | None = None, output: str | None = None) -> int:
    if not query.strip():
        print("search query must not be empty", file=sys.stderr)
        return 2
    if limit < 1:
        print("--limit must be greater than zero", file=sys.stderr)
        return 2
    if category:
        known = {item["id"] for item in load_catalog().get("categories", [])}
        if category not in known:
            print(f"unknown category: {category}", file=sys.stderr)
            return 2
    selected_format = "json" if output_json else (output_format or "txt")
    return _run_core("search", category, selected_format, output, query, limit)


def catalog_export(category: str | None, output_format: str, output: str | None) -> int:
    if category:
        known = {item["id"] for item in load_catalog().get("categories", [])}
        if category not in known:
            print(f"unknown category: {category}", file=sys.stderr)
            return 2
    return _run_core("export", category, output_format, output)


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="osint",
        description="Online-capable Alpine OSINT Collection registry",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    catalog = sub.add_parser("catalog", help="Browse the local source catalog")
    catalog_sub = catalog.add_subparsers(dest="catalog_command", required=True)

    listing = catalog_sub.add_parser("list", help="List catalog categories")
    listing.add_argument("--json", action="store_true", help="Print structured JSON")

    validation = catalog_sub.add_parser("validate", help="Validate local catalog metadata")
    validation.add_argument("--quiet", action="store_true", help="Suppress success output")

    search = catalog_sub.add_parser("search", help="Search catalog metadata")
    search.add_argument("query", help="Search term")
    search.add_argument("--category", help="Restrict results to a category ID")
    search.add_argument("--limit", type=int, default=50, help="Maximum results (default: 50)")
    search.add_argument("--format", choices=("txt", "csv", "json"), default="txt")
    search.add_argument("--json", action="store_true", help="Compatibility alias for --format json")
    search.add_argument("--output", help="Write results to a local file instead of stdout")

    export = catalog_sub.add_parser("export", help="Export the local catalog")
    export.add_argument("--category", help="Restrict export to a category ID")
    export.add_argument("--format", choices=("txt", "csv", "json"), default="json")
    export.add_argument("--output", help="Write export to a local file instead of stdout")

    show = catalog_sub.add_parser("show", help="Show one catalog entry by ID")
    show.add_argument("entry_id", help="Exact catalog entry ID")
    show.add_argument("--json", action="store_true", help="Print structured JSON")

    provider = sub.add_parser("provider", help="Fetch live public data from an implemented provider")
    provider_sub = provider.add_subparsers(dest="provider_name", required=True)
    openaq = provider_sub.add_parser("openaq", help="OpenAQ public air-quality API v3")
    openaq_sub = openaq.add_subparsers(dest="provider_command", required=True)
    locations = openaq_sub.add_parser("locations", help="Fetch live air-quality monitoring locations")
    location_filter = locations.add_mutually_exclusive_group(required=True)
    location_filter.add_argument("--iso", help="Two-letter country code, e.g. MY or US")
    location_filter.add_argument("--coordinates", help="Latitude,longitude in WGS84")
    locations.add_argument("--radius", type=int, default=1000, help="Search radius in metres (1-25000)")
    locations.add_argument("--limit", type=int, default=100, help="Results per page (1-1000)")
    locations.add_argument("--page", type=int, default=1, help="One-based result page")
    measurements = openaq_sub.add_parser("measurements", help="Fetch original measurements for one sensor")
    measurements.add_argument("sensor_id", type=int, help="OpenAQ sensor ID")
    measurements.add_argument("--datetime-from", help="Start date or ISO-8601 datetime")
    measurements.add_argument("--datetime-to", help="End date or ISO-8601 datetime")
    measurements.add_argument("--limit", type=int, default=100, help="Results per page (1-1000)")
    measurements.add_argument("--page", type=int, default=1, help="One-based result page")

    sub.add_parser("version", help="Show version")
    args = parser.parse_args()

    if args.command == "version":
        from aoc import __version__
        print(f"aoc {__version__}")
        return 0
    if args.command == "provider":
        if args.provider_name == "openaq" and args.provider_command == "locations":
            from aoc.providers.openaq import print_locations
            return print_locations(
                iso=args.iso,
                coordinates=args.coordinates,
                radius=args.radius,
                limit=args.limit,
                page=args.page,
            )
        if args.provider_name == "openaq" and args.provider_command == "measurements":
            from aoc.providers.openaq import print_measurements
            return print_measurements(
                args.sensor_id,
                datetime_from=args.datetime_from,
                datetime_to=args.datetime_to,
                limit=args.limit,
                page=args.page,
            )
        return 2
    if args.catalog_command == "list":
        return catalog_list(args.json)
    if args.catalog_command == "validate":
        result = validate_catalog()
        return 0 if args.quiet and result == 0 else result
    if args.catalog_command == "search":
        return catalog_search(args.query, args.category, args.limit, args.json,
                              args.format, args.output)
    if args.catalog_command == "export":
        return catalog_export(args.category, args.format, args.output)
    if args.catalog_command == "show":
        return catalog_show(args.entry_id, args.json)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
