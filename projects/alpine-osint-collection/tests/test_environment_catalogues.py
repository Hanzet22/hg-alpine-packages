import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc import sector_runtime


def test_eonet_open_events_are_bounded_and_filtered(monkeypatch):
    captured = {}

    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        return {
            "title": "Natural events",
            "events": [
                {"id": "event-1", "title": "Flood", "geometry": [{"date": "2026-01-01", "type": "Point", "coordinates": [1, 2]}]},
                {"id": "event-2", "title": "Storm", "geometry": []},
            ],
        }

    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, source, result = sector_runtime._remote("osm", "eonet:open|days=30", 1)
    query = parse_qs(urlsplit(source).query)
    assert provider == "NASA Earth Observatory Natural Event Tracker API v3"
    assert query == {"status": ["open"], "limit": ["1"], "days": ["30"]}
    assert len(result["events"]) == 1
    assert result["events"][0]["geometry"][0]["type"] == "Point"


def test_eonet_category_selector_rejects_invalid_category_before_network(monkeypatch):
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid selector must not call network"))
    with pytest.raises(RuntimeError, match="category"):
        sector_runtime._remote("osm", "eonet:category:../private", 10)


def test_eonet_window_is_bounded_before_network(monkeypatch):
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid window must not call network"))
    with pytest.raises(RuntimeError, match="days=1..365"):
        sector_runtime._remote("osm", "eonet:open|days=999", 10)


def test_usgs_water_collection_catalogue_is_filtered_and_bounded(monkeypatch):
    captured = {}

    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        return {"collections": [
            {"id": "daily", "title": "Daily streamflow", "description": "Daily values"},
            {"id": "sites", "title": "Monitoring sites", "description": "Site catalogue"},
        ]}

    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, source, result = sector_runtime._remote("osm", "usgs-water:collections:streamflow", 1)
    assert provider == "USGS Water Data OGC API"
    assert source == "https://api.waterdata.usgs.gov/ogcapi/v1/collections?f=json"
    assert result["count"] == 1
    assert result["collections"][0]["id"] == "daily"
    assert "site-level" in result["note"]


def test_usgs_water_collection_id_is_validated_before_network(monkeypatch):
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid ID must not call network"))
    with pytest.raises(RuntimeError, match="simple identifier"):
        sector_runtime._remote("osm", "usgs-water:collection:../private", 10)


def test_environment_catalogue_selectors_are_reachable_from_sector_runtime(monkeypatch):
    monkeypatch.setattr(sector_runtime, "_json", lambda url, **_kwargs: {"events": []} if "eonet" in url else {"collections": []})
    eonet = sector_runtime.run_sector("maps-geolocation-transport", "eonet:open", 5)
    water = sector_runtime.run_sector("maps-geolocation-transport", "usgs-water:collections", 5)
    assert eonet["provider"] == "NASA Earth Observatory Natural Event Tracker API v3"
    assert water["provider"] == "USGS Water Data OGC API"
    assert eonet["provenance"]["method"] == "read-only public API or local user-supplied processing"
