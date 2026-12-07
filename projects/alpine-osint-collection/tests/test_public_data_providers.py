import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc.providers import usgs_earthquake, world_bank


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


def test_usgs_event_query_is_bounded_and_geojson(monkeypatch):
    captured = {}

    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse({"type": "FeatureCollection", "metadata": {"count": 1},
                             "features": [{"id": "event-1"}]})

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = usgs_earthquake.get_events(
        start_date="2026-01-01", end_date="2026-01-31",
        min_magnitude=4.5, limit=20, offset=1,
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert query["format"] == ["geojson"]
    assert query["limit"] == ["20"]
    assert query["minmagnitude"] == ["4.5"]
    assert result["features"][0]["id"] == "event-1"


def test_usgs_rejects_invalid_or_unbounded_dates_before_network(monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(usgs_earthquake.ProviderError, match="366 days"):
        usgs_earthquake.get_events(start_date="2020-01-01", end_date="2022-01-01")
    with pytest.raises(usgs_earthquake.ProviderError, match="earlier"):
        usgs_earthquake.get_events(start_date="2026-02-01", end_date="2026-01-01")


def test_world_bank_indicator_uses_v2_json_and_pagination(monkeypatch):
    captured = {}

    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse([{"page": 1, "pages": 1, "total": 1},
                             [{"country": {"id": "ID"}, "value": 123}]])

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = world_bank.get_indicator(
        country="idn", indicator="SP.POP.TOTL",
        start_year=2020, end_year=2024, per_page=25, page=1,
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert "/v2/country/IDN/indicator/SP.POP.TOTL" in captured["url"]
    assert query == {"format": ["json"], "date": ["2020:2024"], "per_page": ["25"], "page": ["1"]}
    assert result["results"][0]["value"] == 123


def test_world_bank_rejects_invalid_country_and_long_year_range(monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(world_bank.ProviderError, match="three-letter"):
        world_bank.get_indicator(country="US", indicator="SP.POP.TOTL", start_year=2020, end_year=2024)
    with pytest.raises(world_bank.ProviderError, match="30 years"):
        world_bank.get_indicator(country="USA", indicator="SP.POP.TOTL", start_year=1900, end_year=2000)


def test_cli_exposes_public_data_provider_commands(monkeypatch):
    from aoc import cli

    for argv in (
        ["osint", "provider", "usgs-earthquake", "events", "--help"],
        ["osint", "provider", "world-bank", "indicator", "--help"],
    ):
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 0
