import json
from pathlib import Path
from urllib.parse import urlparse

CATALOG_PATH = Path(__file__).parents[1] / "data" / "catalog.json"


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def test_catalog_schema():
    data = load_catalog()
    assert data["schema_version"] == 1
    assert data["categories"] and data["entries"]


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


def test_catalog_scopes_are_explicit():
    data = load_catalog()
    for entry in data["entries"]:
        assert entry["scope"] in {
            "authorized-domain-research",
            "public-web-content",
            "authorized-web-assets",
            "user-provided-media",
            "public-datasets",
        }
