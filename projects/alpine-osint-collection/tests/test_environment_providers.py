import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc.providers import noaa_cdo, nws


class FakeResponse:
    status = 200
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *_args): return False
    def read(self): return self.payload


def test_noaa_dataset_request_uses_token_and_pagination(monkeypatch):
    monkeypatch.setenv("NOAA_CDO_TOKEN", "test-token")
    captured = {}
    def fake(request, timeout):
        captured["url"] = request.full_url
        captured["token"] = request.get_header("Token")
        return FakeResponse({"metadata": {"resultset": {"count": 1}}, "results": [{"id": "GHCND"}]})
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = noaa_cdo.get_datasets(limit=25, offset=50, start_date="2025-01-01")
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert query == {"limit": ["25"], "offset": ["50"], "startdate": ["2025-01-01"]}
    assert captured["token"] == "test-token"
    assert result["results"][0]["id"] == "GHCND"


def test_noaa_data_requires_bounded_date_range(monkeypatch):
    monkeypatch.setenv("NOAA_CDO_TOKEN", "test-token")
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(noaa_cdo.ProviderError, match="earlier"):
        noaa_cdo.get_data(datasetid="GHCND", start_date="2025-02-01", end_date="2025-01-01")


def test_noaa_requires_token(monkeypatch):
    monkeypatch.delenv("NOAA_CDO_TOKEN", raising=False)
    with pytest.raises(noaa_cdo.ProviderError, match="NOAA_CDO_TOKEN"):
        noaa_cdo.get_datasets()


def test_nws_forecast_resolves_point_then_forecast(monkeypatch):
    urls = []
    def fake(url):
        urls.append(url)
        if "/points/" in url:
            return {"properties": {"forecast": "https://api.weather.gov/gridpoints/LWX/96,70/forecast"}}
        return {"properties": {"periods": [{"name": "Today"}]}}
    monkeypatch.setattr(nws, "_get", fake)
    result = nws.get_forecast(38.8894, -77.0352)
    assert len(urls) == 2
    assert urls[0].endswith("/points/38.8894,-77.0352")
    assert result["properties"]["periods"][0]["name"] == "Today"


def test_nws_hourly_selects_hourly_endpoint(monkeypatch):
    monkeypatch.setattr(nws, "_get", lambda url: {"properties": {"forecastHourly": "https://api.weather.gov/gridpoints/LWX/96,70/forecast/hourly"}} if "/points/" in url else {"properties": {"periods": []}})
    assert nws.get_forecast(38.8894, -77.0352, hourly=True)["product"] == "hourly-forecast"


def test_nws_alert_area_is_validated_before_network(monkeypatch):
    monkeypatch.setattr(nws, "_get", lambda *_: pytest.fail("invalid area must not call network"))
    with pytest.raises(nws.ProviderError, match="two-letter"):
        nws.get_alerts("Virginia")


def test_cli_exposes_all_new_provider_commands(monkeypatch):
    from aoc import cli
    for argv in (
        ["osint", "provider", "noaa-cdo", "datasets", "--help"],
        ["osint", "provider", "nws", "forecast", "--help"],
    ):
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 0
