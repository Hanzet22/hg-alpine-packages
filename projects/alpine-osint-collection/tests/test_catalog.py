import json
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc import __version__, cli

CATALOG_PATH = Path(__file__).parents[1] / "data" / "catalog.json"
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


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def test_catalog_schema_and_provenance():
    data = load_catalog()
    assert data["schema_version"] == 1
    assert data["catalog_version"] == "0.7.0"
    assert data["upstream"]["license"] == "GPL-3.0-only"
    assert data["upstream"]["commit"] == "bc0d81924d678b4fb5347e5fed86947098d866e1"
    assert data["categories"] and data["entries"]


def test_full_safe_port_has_broad_catalog_coverage():
    data = load_catalog()
    assert len(data["entries"]) == 170
    assert {item["id"] for item in data["categories"]} >= {
        "authorized-assets", "archives", "media", "public-data",
        "environment", "visualization",
    }


def test_catalog_entries_are_complete_and_unique():
    data = load_catalog()
    category_ids = {item["id"] for item in data["categories"]}
    entry_ids = [entry["id"] for entry in data["entries"]]

    assert len(entry_ids) == len(set(entry_ids))
    for entry in data["entries"]:
        assert all(entry.get(key) for key in (
            "id", "name", "category", "description", "url", "scope"
        ))
        assert entry["category"] in category_ids
        parsed = urlparse(entry["url"])
        assert parsed.scheme == "https"
        assert parsed.netloc


def test_catalog_scopes_are_explicit_and_safe():
    data = load_catalog()
    for entry in data["entries"]:
        assert entry["scope"] in ALLOWED_SCOPES
        access = entry["access"]
        assert access["mode"]
        assert isinstance(access["network"], bool)
        assert access["authentication"]
        assert access["execution"]
        assert access["integration_status"] in {"catalog-reference-only", "implemented"}
        if access["integration_status"] == "implemented":
            assert access["adapter"]
        assert "offline-first" not in entry["description"].lower()


def test_catalog_excludes_person_tracking_and_credential_categories():
    data = load_catalog()
    blocked_terms = (
        "face recognition", "password", "leak search", "phone number",
        "military tracking", "social profile lookup",
    )
    searchable = json.dumps(data).lower()
    assert not any(term in searchable for term in blocked_terms)


def test_catalog_list_includes_category_counts(monkeypatch, capsys):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    assert cli.catalog_list() == 0
    output = capsys.readouterr().out
    assert "archives" in output
    assert "entries" in output


def test_catalog_list_json_is_machine_readable(monkeypatch, capsys):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    assert cli.catalog_list(output_json=True) == 0
    result = json.loads(capsys.readouterr().out)
    assert result
    assert all("entry_count" in item for item in result)


def test_catalog_show_returns_known_entry(monkeypatch, capsys):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    entry_id = load_catalog()["entries"][0]["id"]
    assert cli.catalog_show(entry_id) == 0
    assert entry_id in capsys.readouterr().out


def test_catalog_show_rejects_unknown_entry(monkeypatch, capsys):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    assert cli.catalog_show("not-a-real-entry") == 1
    assert "not found" in capsys.readouterr().err


def test_search_rejects_empty_query():
    assert cli.catalog_search("  ", None, 10, False) == 2


def test_search_rejects_unknown_category(monkeypatch):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    assert cli.catalog_search("archive", "not-a-category", 10, False) == 2


def test_search_rejects_zero_limit():
    assert cli.catalog_search("archive", None, 0, False) == 2


def test_search_dispatches_format_and_output(monkeypatch):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    monkeypatch.setattr(cli.shutil, "which", lambda _: "/usr/bin/osint-core")
    captured = {}

    class Result:
        returncode = 0

    def fake_run(command, check):
        captured["command"] = command
        return Result()

    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    assert cli.catalog_search("climate", "environment", 7, False, "csv", "out.csv") == 0
    command = captured["command"]
    assert command[1] == "search"
    assert "--format" in command and command[command.index("--format") + 1] == "csv"
    assert "--output" in command and command[command.index("--output") + 1] == "out.csv"
    assert "--category" in command and "environment" in command


def test_export_dispatches_to_local_core(monkeypatch):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    monkeypatch.setattr(cli.shutil, "which", lambda _: "/usr/bin/osint-core")
    captured = {}

    class Result:
        returncode = 0

    def fake_run(command, check):
        captured["command"] = command
        return Result()

    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    assert cli.catalog_export("archives", "json", "archive.json") == 0
    assert captured["command"][1] == "export"
    assert "--output" in captured["command"]


def test_export_rejects_unknown_category(monkeypatch):
    monkeypatch.setattr(cli, "CATALOG", CATALOG_PATH)
    assert cli.catalog_export("unknown", "csv", None) == 2


def test_supplemental_public_data_sources_are_present():
    data = load_catalog()
    ids = {entry["id"] for entry in data["entries"]}
    assert {
        "microsoft-planetary-computer", "copernicus-data-space",
        "nasa-earthdata", "noaa-ncei-climate-data", "openaq", "nws-api",
        "opengeos-geospatial-data-catalogs",
    } <= ids
    assert data["supplemental_sources"]["references"]
    assert data["supplemental_sources"]["entry_count"] == 26
    assert {"usgs-earthquake-catalog", "global-forest-watch", "protected-planet", "world-bank-open-data", "undata", "openalex", "crossref-api", "zenodo", "natural-earth", "openstreetmap"} <= ids


def test_rewrite_preserves_exact_entry_set_and_online_capabilities():
    data = load_catalog()
    assert len(data["entries"]) == 170
    assert len({entry["id"] for entry in data["entries"]}) == 170
    assert any(entry["access"]["network"] for entry in data["entries"])
    assert any(not entry["access"]["network"] for entry in data["entries"])
    assert data["rewrite_metadata"]["rewritten_entry_count"] == 144
    assert data["rewrite_metadata"]["added_entries"] == 9
    assert data["rewrite_metadata"]["removed_entries"] == 0


def test_all_project_versions_are_aligned():
    project_root = Path(__file__).parents[1]
    catalog_version = load_catalog()["catalog_version"]
    assert __version__ == catalog_version == "0.7.0"
    assert 'version = "0.7.0"' in (project_root / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "0.7.0"' in (project_root / "rust-core" / "Cargo.toml").read_text(encoding="utf-8")
    assert 'name = "aoc-core"\nversion = "0.7.0"' in (project_root / "rust-core" / "Cargo.lock").read_text(encoding="utf-8")


def test_new_provider_adapters_are_registered():
    data = load_catalog()
    entries = {item["id"]: item for item in data["entries"]}
    assert entries["noaa-ncei-climate-data"]["access"]["adapter"] == "noaa-cdo.datasets+stations+data"
    assert entries["nws-api"]["access"]["adapter"] == "nws.forecast+hourly+active-alerts"
    assert entries["open-meteo-historical-weather"]["access"]["adapter"] == "python/aoc/providers/open_meteo.py"
    assert entries["nasa-power-daily-api"]["access"]["adapter"] == "python/aoc/sector_runtime.py"
    assert entries["ons-beta-statistics-api"]["access"]["adapter"] == "python/aoc/sector_runtime.py"
    assert entries["open-meteo-air-quality"]["access"]["adapter"] == "python/aoc/sector_runtime.py"
    assert entries["loc-gov-json-api"]["access"]["adapter"] == "wayback-cdx.loc:SEARCH_TERMS"
    assert entries["tvmaze-public-api"]["access"]["adapter"] == "radio-browser.tvmaze:SHOW_NAME"


def test_upstream_directory_references_are_safety_scoped():
    data = load_catalog()
    refs = {item["name"]: item for item in data["supplemental_sources"]["directory_references"]}
    assert set(refs) == {"Cyber Detective OSINT tools collection", "OSINT GitHub profiles", "Worldwide OSINT tools map"}
    assert refs["Cyber Detective OSINT tools collection"]["license"] == "GPL-3.0"
    assert refs["OSINT GitHub profiles"]["import_mode"] == "reference-only"
    assert refs["Worldwide OSINT tools map"]["import_mode"] == "curated-metadata-only"
    assert "precise individual geolocation" in data["supplemental_sources"]["curation_policy"]



def test_public_data_adapters_are_registered():
    entries = {item["id"]: item for item in load_catalog()["entries"]}
    assert entries["usgs-earthquake-catalog"]["access"]["integration_status"] == "implemented"
    assert entries["usgs-earthquake-catalog"]["access"]["adapter"] == "usgs-earthquake.events"
    assert entries["world-bank-open-data"]["access"]["integration_status"] == "implemented"
    assert entries["world-bank-open-data"]["access"]["adapter"] == "world-bank.indicator"


def test_package_policy_and_full_sector_taxonomy_are_shipped():
    project_root = Path(__file__).parents[1]
    policy = json.loads((project_root / "data" / "safety-policy.json").read_text(encoding="utf-8"))
    sectors = json.loads((project_root / "data" / "sectors.json").read_text(encoding="utf-8"))

    assert policy["default_mode"] == "conservative"
    assert policy["catalog_presence_is_authorization"] is False
    assert policy["execution_default"] == "deny-until-reviewed"
    assert "private_person_tracking" in policy["prohibited_capabilities"]
    assert "credential_theft_or_validation" in policy["prohibited_capabilities"]
    assert policy["policy_document"] == "CoC.md"

    sector_ids = {item["id"] for item in sectors["sectors"]}
    assert len(sector_ids) >= 40
    assert {
        "maps-geolocation-transport", "social-media", "messengers",
        "domain-ip-links", "image-analysis", "cryptocurrency", "code",
        "search-engines", "iot", "archives", "fact-checking", "datasets",
        "science", "passwords", "emails", "ids", "nicknames",
        "phone-numbers", "automation", "browser-analysis", "files",
        "real-estate", "company-intelligence", "brand-trademark",
        "data-analysis", "toolkits",
    } <= sector_ids
    states = {item["id"]: item["default_state"] for item in sectors["sectors"]}
    assert all(state in {"review-required", "disabled"} for state in states.values())
    assert {"passwords", "ids", "nicknames", "phone-numbers", "contact-and-leak-search", "sock-puppets", "device-identifiers"} <= {key for key, value in states.items() if value == "disabled"}
    assert (project_root / "CoC.md").is_file()


def test_apkbuild_installs_policy_and_sector_metadata():
    apkbuild = (Path(__file__).parents[3] / "aports" / "testing" / "alpine-osint-collection" / "APKBUILD").read_text(encoding="utf-8")
    assert 'data/sectors.json" "$pkgdir/usr/share/aoc/sectors.json"' in apkbuild
    assert 'data/safety-policy.json" "$pkgdir/usr/share/aoc/safety-policy.json"' in apkbuild
    assert 'CoC.md" "$pkgdir/usr/share/doc/$pkgname/CoC.md"' in apkbuild


def test_sector_reference_index_covers_all_taxonomy_sectors():
    project_root = Path(__file__).parents[1]
    taxonomy = json.loads((project_root / "data" / "sectors.json").read_text(encoding="utf-8"))
    index = json.loads((project_root / "data" / "sector-references.json").read_text(encoding="utf-8"))
    policy = json.loads((project_root / "data" / "safety-policy.json").read_text(encoding="utf-8"))

    sector_ids = {item["id"] for item in taxonomy["sectors"]}
    indexed = {item["sector_id"]: item for item in index["sectors"]}
    references = {item["id"]: item for item in index["references"]}

    assert len(sector_ids) == 50
    assert set(indexed) == sector_ids
    assert len(references) == 35
    assert {"sec-edgar-public-api", "gleif-global-lei-index", "companies-house-api", "fdic-bankfind-api", "eba-pillar-3-data-hub", "ecb-supervised-banks-list", "bis-sdmx-api"} <= set(references)
    assert all(item["url"].startswith("https://") and item["docs"].startswith("https://") for item in references.values())
    assert all(item["scope"] and item["authentication"] and item["license"] for item in references.values())
    assert all(set(item["reference_ids"]) <= set(references) for item in indexed.values())
    assert all(item["state"] in {"reference-only", "no-reviewed-reference", "reviewed-official-sources", "disabled"} for item in indexed.values())

    disabled = {item["sector_id"] for item in index["sectors"] if item["state"] == "disabled"}
    policy_disabled = {item["id"] for item in taxonomy["sectors"] if item["default_state"] == "disabled"}
    assert disabled == policy_disabled
    assert all(not indexed[item]["reference_ids"] for item in disabled)
    assert policy["catalog_presence_is_authorization"] is False
    assert "private_person_tracking" in policy["prohibited_capabilities"]



def test_oecd_statistics_provider_is_registered_and_bounded():
    entries = {item["id"]: item for item in load_catalog()["entries"]}
    item = entries["oecd-statistics-api"]
    assert item["access"]["integration_status"] == "implemented"
    assert item["access"]["adapter"] == "python/aoc/sector_runtime.py"
    assert item["scope"] == "public-datasets"



def test_gleif_company_registry_is_cataloged():
    data = load_catalog()
    entries = {item["id"]: item for item in data["entries"]}
    item = entries["gleif-global-lei-index"]
    assert item["access"]["integration_status"] == "implemented"
    assert item["access"]["adapter"] == "provider:gleif"
    assert item["scope"] == "public-datasets"



def test_companies_house_company_registry_is_cataloged():
    data = load_catalog()
    entries = {item["id"]: item for item in data["entries"]}
    item = entries["uk-companies-house-public-data-api"]
    assert item["access"]["integration_status"] == "implemented"
    assert item["access"]["adapter"] == "provider:companies-house"
    assert item["scope"] == "public-datasets"
