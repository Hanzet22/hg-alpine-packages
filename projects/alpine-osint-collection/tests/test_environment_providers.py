import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc.providers import noaa_cdo, nws, open_meteo


class FakeResponse:
    status = 200
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *_args): return False
    def read(self, size=-1): return self.payload if size < 0 else self.payload[:size]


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



def test_open_meteo_builds_bounded_historical_request(monkeypatch):
    captured = {}
    def fake(request, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        return FakeResponse({
            "latitude": 1.5,
            "longitude": 103.8,
            "hourly": {"time": ["2025-01-01T00:00"], "temperature_2m": [27.1]},
            "daily": {"time": ["2025-01-01"], "precipitation_sum": [2.5]},
        })
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = open_meteo.get_historical_weather(
        1.5, 103.8, start_date="2025-01-01", end_date="2025-01-02",
        hourly="temperature_2m", daily="precipitation_sum", timezone="Asia/Kuala_Lumpur",
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert urllib.parse.urlsplit(captured["url"]).netloc == "archive-api.open-meteo.com"
    assert query["start_date"] == ["2025-01-01"]
    assert query["end_date"] == ["2025-01-02"]
    assert query["hourly"] == ["temperature_2m"]
    assert query["daily"] == ["precipitation_sum"]
    assert query["timezone"] == ["Asia/Kuala_Lumpur"]
    assert result["license"] == "CC BY 4.0"
    assert result["data"]["hourly"]["temperature_2m"] == [27.1]


def test_open_meteo_rejects_invalid_coordinates_and_date_range(monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(open_meteo.ProviderError, match="coordinates"):
        open_meteo.get_historical_weather(91, 0, start_date="2025-01-01", end_date="2025-01-01")
    with pytest.raises(open_meteo.ProviderError, match="31 days"):
        open_meteo.get_historical_weather(0, 0, start_date="2025-01-01", end_date="2025-02-01")


def test_open_meteo_rejects_unlisted_variables_and_future_dates(monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(open_meteo.ProviderError, match="unsupported"):
        open_meteo.get_historical_weather(
            0, 0, start_date="2025-01-01", end_date="2025-01-01", hourly="private_lookup", daily=None,
        )
    future = (open_meteo.dt.date.today() + open_meteo.dt.timedelta(days=1)).isoformat()
    with pytest.raises(open_meteo.ProviderError, match="future"):
        open_meteo.get_historical_weather(0, 0, start_date=future, end_date=future)


def test_cli_exposes_open_meteo_historical_command(monkeypatch):
    from aoc import cli
    monkeypatch.setattr(sys, "argv", ["osint", "provider", "open-meteo", "historical", "--help"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 0
