import json
from pathlib import Path

def test_catalog_schema():
    path = Path(__file__).parents[1] / "data" / "catalog.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == 1
    assert data["categories"] and data["entries"]
    for entry in data["entries"]:
        assert {"id", "name", "category", "description", "url", "scope"} <= entry.keys()
