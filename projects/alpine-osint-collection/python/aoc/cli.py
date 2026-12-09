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
    "aggregate-public-health-data",
    "public-award-metadata",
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
        description="Alpine OSINT Collection functional sector research suite",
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

    noaa = provider_sub.add_parser("noaa-cdo", help="NOAA NCEI Climate Data Online API v2")
    noaa_sub = noaa.add_subparsers(dest="provider_command", required=True)
    datasets = noaa_sub.add_parser("datasets", help="List available climate datasets")
    datasets.add_argument("--limit", type=int, default=100)
    datasets.add_argument("--offset", type=int, default=0)
    datasets.add_argument("--start-date")
    datasets.add_argument("--end-date")
    stations = noaa_sub.add_parser("stations", help="List stations for a dataset")
    stations.add_argument("--datasetid", required=True)
    stations.add_argument("--locationid")
    stations.add_argument("--start-date")
    stations.add_argument("--end-date")
    stations.add_argument("--limit", type=int, default=100)
    stations.add_argument("--offset", type=int, default=0)
    climate_data = noaa_sub.add_parser("data", help="Fetch historical climate observations")
    climate_data.add_argument("--datasetid", required=True)
    climate_data.add_argument("--start-date", required=True)
    climate_data.add_argument("--end-date", required=True)
    climate_data.add_argument("--stationid")
    climate_data.add_argument("--locationid")
    climate_data.add_argument("--datatypeid")
    climate_data.add_argument("--limit", type=int, default=100)
    climate_data.add_argument("--offset", type=int, default=0)

    nws = provider_sub.add_parser("nws", help="US National Weather Service public API")
    nws_sub = nws.add_subparsers(dest="provider_command", required=True)
    forecast = nws_sub.add_parser("forecast", help="Fetch point forecast for WGS84 coordinates")
    forecast.add_argument("latitude", type=float)
    forecast.add_argument("longitude", type=float)
    forecast.add_argument("--hourly", action="store_true")
    alerts = nws_sub.add_parser("alerts", help="Fetch active alerts for a US state or territory")
    alerts.add_argument("--area", required=True)


    usgs = provider_sub.add_parser("usgs-earthquake", help="USGS public earthquake event catalog")
    usgs_sub = usgs.add_subparsers(dest="provider_command", required=True)
    events = usgs_sub.add_parser("events", help="Fetch bounded earthquake events as GeoJSON")
    events.add_argument("--start-date", required=True, help="Start date (YYYY-MM-DD)")
    events.add_argument("--end-date", required=True, help="End date (YYYY-MM-DD)")
    events.add_argument("--min-magnitude", type=float, help="Minimum event magnitude")
    events.add_argument("--limit", type=int, default=100, help="Maximum events (1-2000)")
    events.add_argument("--offset", type=int, default=1, help="One-based result offset")

    open_meteo = provider_sub.add_parser("open-meteo", help="Open-Meteo global historical weather API")
    open_meteo_sub = open_meteo.add_subparsers(dest="provider_command", required=True)
    historical = open_meteo_sub.add_parser("historical", help="Fetch bounded historical weather data")
    historical.add_argument("latitude", type=float)
    historical.add_argument("longitude", type=float)
    historical.add_argument("--start-date", required=True, help="Start date (YYYY-MM-DD)")
    historical.add_argument("--end-date", required=True, help="End date (YYYY-MM-DD)")
    historical.add_argument("--hourly", default="temperature_2m,precipitation,wind_speed_10m",
                            help="Comma-separated hourly variables")
    historical.add_argument("--daily", default="temperature_2m_max,temperature_2m_min,precipitation_sum",
                            help="Comma-separated daily variables")
    historical.add_argument("--timezone", default="UTC", help="IANA timezone (default: UTC)")

    gleif = provider_sub.add_parser("gleif", help="GLEIF public Legal Entity Identifier registry API")
    gleif_sub = gleif.add_subparsers(dest="provider_command", required=True)
    gleif_search = gleif_sub.add_parser("search", help="Search public legal entities by registered name")
    gleif_search.add_argument("name", help="Registered legal entity name")
    gleif_search.add_argument("--country", help="Optional two-letter legal-address country code")
    gleif_search.add_argument("--limit", type=int, default=20, help="Results per page (1-50)")
    gleif_search.add_argument("--page", type=int, default=1, help="One-based page (1-100)")
    gleif_entity = gleif_sub.add_parser("entity", help="Resolve one exact 20-character LEI")
    gleif_entity.add_argument("lei", help="20-character Legal Entity Identifier")

    companies_house = provider_sub.add_parser("companies-house", help="UK Companies House public company registry API")
    companies_house_sub = companies_house.add_subparsers(dest="provider_command", required=True)
    ch_search = companies_house_sub.add_parser("search", help="Search UK registered companies by name")
    ch_search.add_argument("query", help="Company name or search term")
    ch_search.add_argument("--limit", type=int, default=20, help="Results per page (1-50)")
    ch_search.add_argument("--start-index", type=int, default=0, help="Zero-based result offset (0-10000)")
    ch_company = companies_house_sub.add_parser("company", help="Resolve one exact company number")
    ch_company.add_argument("company_number", help="UK Companies House company number")
    ch_filings = companies_house_sub.add_parser("filings", help="Fetch bounded company filing-history metadata")
    ch_filings.add_argument("company_number", help="UK Companies House company number")
    ch_filings.add_argument("--limit", type=int, default=20, help="Results per page (1-50)")
    ch_filings.add_argument("--start-index", type=int, default=0, help="Zero-based result offset (0-10000)")

    world_bank = provider_sub.add_parser("world-bank", help="World Bank public country indicators API v2")
    world_bank_sub = world_bank.add_subparsers(dest="provider_command", required=True)
    indicator = world_bank_sub.add_parser("indicator", help="Fetch one indicator for one ISO-3 country code")
    indicator.add_argument("--country", required=True, help="Three-letter country code, e.g. IDN")
    indicator.add_argument("--indicator", required=True, help="World Bank indicator code, e.g. SP.POP.TOTL")
    indicator.add_argument("--start-year", required=True, type=int, help="First year (YYYY)")
    indicator.add_argument("--end-year", required=True, type=int, help="Last year (YYYY)")
    indicator.add_argument("--per-page", type=int, default=50, help="Rows per page (1-100)")
    indicator.add_argument("--page", type=int, default=1, help="One-based result page")

    sector = sub.add_parser("sector", help="Run an executable OSINT sector module")
    sector_sub = sector.add_subparsers(dest="sector_command", required=True)
    sector_sub.add_parser("list", help="List all functional sector modules")
    sector_run = sector_sub.add_parser("run", help="Run a public-source adapter or local analysis")
    sector_run.add_argument("sector_id")
    sector_run.add_argument("query")
    sector_run.add_argument("--limit", type=int, default=20)
    sector_run.add_argument("--output")

    sub.add_parser("version", help="Show version")
    args = parser.parse_args()

    if args.command == "sector":
        from aoc import sector_runtime
        if args.sector_command == "list":
            return sector_runtime.emit(sector_runtime.list_sectors())
        try:
            return sector_runtime.emit(sector_runtime.run_sector(args.sector_id,args.query,args.limit),args.output)
        except (RuntimeError,OSError,ValueError) as error:
            print(f"sector error: {error}",file=sys.stderr)
            return 2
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
        if args.provider_name == "noaa-cdo":
            from aoc.providers import noaa_cdo
            if args.provider_command == "datasets":
                return noaa_cdo.print_result(noaa_cdo.get_datasets, limit=args.limit, offset=args.offset, start_date=args.start_date, end_date=args.end_date)
            if args.provider_command == "stations":
                return noaa_cdo.print_result(noaa_cdo.get_stations, datasetid=args.datasetid, locationid=args.locationid, start_date=args.start_date, end_date=args.end_date, limit=args.limit, offset=args.offset)
            if args.provider_command == "data":
                return noaa_cdo.print_result(noaa_cdo.get_data, datasetid=args.datasetid, start_date=args.start_date, end_date=args.end_date, stationid=args.stationid, locationid=args.locationid, datatypeid=args.datatypeid, limit=args.limit, offset=args.offset)
        if args.provider_name == "nws":
            from aoc.providers import nws
            if args.provider_command == "forecast":
                return nws.print_result(nws.get_forecast, args.latitude, args.longitude, hourly=args.hourly)
            if args.provider_command == "alerts":
                return nws.print_result(nws.get_alerts, args.area)
        if args.provider_name == "usgs-earthquake" and args.provider_command == "events":
            from aoc.providers import usgs_earthquake
            return usgs_earthquake.print_result(
                usgs_earthquake.get_events,
                start_date=args.start_date,
                end_date=args.end_date,
                min_magnitude=args.min_magnitude,
                limit=args.limit,
                offset=args.offset,
            )
        if args.provider_name == "open-meteo" and args.provider_command == "historical":
            from aoc.providers import open_meteo
            return open_meteo.print_result(
                open_meteo.get_historical_weather,
                args.latitude,
                args.longitude,
                start_date=args.start_date,
                end_date=args.end_date,
                hourly=args.hourly,
                daily=args.daily,
                timezone=args.timezone,
            )
        if args.provider_name == "gleif":
            from aoc.providers import gleif
            if args.provider_command == "search":
                return gleif.print_result(gleif.search_entities, args.name, country=args.country, limit=args.limit, page=args.page)
            if args.provider_command == "entity":
                return gleif.print_result(gleif.get_entity, args.lei)
        if args.provider_name == "companies-house":
            from aoc.providers import companies_house
            if args.provider_command == "search":
                return companies_house.print_result(companies_house.search_companies, args.query, limit=args.limit, start_index=args.start_index)
            if args.provider_command == "company":
                return companies_house.print_result(companies_house.get_company, args.company_number)
            if args.provider_command == "filings":
                return companies_house.print_result(companies_house.get_filing_history, args.company_number, limit=args.limit, start_index=args.start_index)
        if args.provider_name == "world-bank" and args.provider_command == "indicator":
            from aoc.providers import world_bank
            return world_bank.print_result(
                world_bank.get_indicator,
                country=args.country,
                indicator=args.indicator,
                start_year=args.start_year,
                end_year=args.end_year,
                per_page=args.per_page,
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
