import json
from pathlib import Path
from urllib.parse import urlparse

CATALOG_PATH = Path(__file__).parents[1] / "data" / "catalog.json"
ALLOWED_SCOPES = {
    "authorized-domain-research",
    "authorized-web-assets",
    "public-web-content",
    "user-provided-media",
    "public-datasets",
    "public-environment-data",
}


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def test_catalog_schema_and_provenance():
    data = load_catalog()
    assert data["schema_version"] == 1
    assert data["catalog_version"] == "0.3.0"
    assert data["upstream"]["license"] == "GPL-3.0-only"
    assert data["upstream"]["commit"] == "bc0d81924d678b4fb5347e5fed86947098d866e1"
    assert data["categories"] and data["entries"]


def test_full_safe_port_has_broad_catalog_coverage():
    data = load_catalog()
    assert len(data["entries"]) >= 100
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


def test_catalog_excludes_person_tracking_and_credential_categories():
    data = load_catalog()
    blocked_terms = (
        "face recognition", "password", "leak search", "phone number",
        "military tracking", "social profile lookup",
    )
    searchable = json.dumps(data).lower()
    assert not any(term in searchable for term in blocked_terms)
