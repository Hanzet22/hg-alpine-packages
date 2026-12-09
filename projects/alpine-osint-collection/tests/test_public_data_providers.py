import json
import io
import zipfile
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc.providers import companies_house, euipo_trademark, inpi_trademark, ip_australia_trademark, gleif, usgs_earthquake, world_bank


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, *_args):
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


def test_whoafro_indicator_catalog_is_public_and_bounded(monkeypatch):
    from aoc import sector_runtime

    monkeypatch.setattr(sector_runtime, "_json", lambda url, **_kwargs: [
        {"indicator_code": "MALARIA_CONF_CASES", "dataset_table": "dpc_who_gho_malaria", "indicator_name": "Confirmed malaria cases"},
        {"indicator_code": "OTHER", "dataset_table": "other", "indicator_name": "Other indicator"},
    ])
    provider, url, result = sector_runtime._remote("crossref", "whoafro:indicators:malaria", 1)
    assert provider == "WHO AFRO Regional Data Hub indicator catalog"
    assert url == "https://data.afro.who.int/api/indicators"
    assert result["match_count"] == 1
    assert result["results"][0]["indicator_code"] == "MALARIA_CONF_CASES"


def test_whoafro_data_period_path_is_validated_and_bounded(monkeypatch):
    from aoc import sector_runtime

    captured = {}
    def fake_json(url, **_kwargs):
        captured["url"] = url
        return [{"ADMIN_0_ISO3_CODE": "GHA", "YEAR": 2024, "MALARIA_CONF_CASES": 10}]

    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("crossref", "whoafro:data:dpc_who_gho_malaria|MALARIA_CONF_CASES|Y/2020/2024", 1)
    assert provider == "WHO AFRO Regional Data Hub public indicator API"
    assert url.endswith("/api/data/ck/ic/dpc_who_gho_malaria/Y/2020/2024/MALARIA_CONF_CASES.json")
    assert result["returned_rows"] == 1
    assert result["rows"][0]["ADMIN_0_ISO3_CODE"] == "GHA"


def test_whoafro_rejects_invalid_dataset_and_period_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid selector must not call network"))
    with pytest.raises(RuntimeError, match="letters, digits and underscores"):
        sector_runtime._remote("crossref", "whoafro:data:../private|MALARIA_CONF_CASES", 5)
    with pytest.raises(RuntimeError, match="period must use"):
        sector_runtime._remote("crossref", "whoafro:data:dataset|INDICATOR|bad-period", 5)


def test_usaspending_award_search_omits_recipient_identity_fields(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        captured["body"] = json.loads(data.decode("utf-8"))
        return {"results": [{"Award ID": "AWARD-1", "Description": "Public bridge repair", "Award Amount": 1000, "Awarding Agency": "Agency", "Recipient Name": "Must not be returned", "Recipient UEI": "PRIVATE-ID", "Place of Performance City Code": "00000"}], "page_metadata": {"page": 1}}

    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("openc", "usaspending:bridge repair", 3)
    assert provider == "USAspending.gov public award search API"
    assert captured["url"] == "https://api.usaspending.gov/api/v2/search/spending_by_award/"
    assert captured["body"]["limit"] == 3
    assert "Recipient Name" not in captured["body"]["fields"]
    assert "Recipient UEI" not in captured["body"]["fields"]
    assert result["results"] == [{"Award ID": "AWARD-1", "Description": "Public bridge repair", "Award Amount": 1000, "Awarding Agency": "Agency"}]
    assert "recipient names" in result["note"]


def test_usaspending_rejects_oversized_keyword_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid query must not call network"))
    with pytest.raises(RuntimeError, match="1-200 characters"):
        sector_runtime._remote("openc", "usaspending:" + "x" * 201, 5)


def test_eurostat_uses_jsonstat_and_aggregate_geo_by_default(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        captured["headers"] = headers
        return {"class": "dataset", "id": ["geo", "time"], "size": [1, 2], "value": [10, 12]}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("crossref", "eurostat:demo_r_d3dens", 5)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "Eurostat Statistics API (JSON-stat 2.0)"
    assert query == {"format": ["JSON"], "lang": ["EN"], "geoLevel": ["aggregate"], "lastTimePeriod": ["5"]}
    assert captured["headers"]["Accept"] == "application/json"
    assert result["dataset"]["class"] == "dataset"


def test_eurostat_accepts_bounded_country_and_year_filters(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, **_kwargs):
        captured["url"] = url
        return {"class": "dataset", "id": ["geo", "time"], "size": [1, 2], "value": [1, 2]}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    sector_runtime._remote("crossref", "eurostat:nama_10_gdp|geo=DE|since=2020|until=2024", 5)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert query["geo"] == ["DE"]
    assert query["sinceTimePeriod"] == ["2020"]
    assert query["untilTimePeriod"] == ["2024"]


def test_eurostat_rejects_unbounded_or_fine_geography_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid selector must not call network"))
    with pytest.raises(RuntimeError, match="no wider than 10 years"):
        sector_runtime._remote("crossref", "eurostat:demo_r_d3dens|since=2000|until=2020", 5)
    with pytest.raises(RuntimeError, match="aggregate or country"):
        sector_runtime._remote("crossref", "eurostat:demo_r_d3dens|geoLevel=nuts3", 5)
    with pytest.raises(RuntimeError, match="mutually exclusive"):
        sector_runtime._remote("crossref", "eurostat:demo_r_d3dens|geo=DE|geoLevel=country", 5)


def test_macrostrat_columns_query_is_bounded_and_geology_only(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        return {"success": {"license": "CC-BY 4.0", "data": [{"col_id": 1}, {"col_id": 2}, {"col_id": 3}]}}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("crossref", "macrostrat:columns|interval_name=Permian|lith_type=carbonate", 2)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "Macrostrat public geology API v2"
    assert query["interval_name"] == ["Permian"]
    assert query["lith_type"] == ["carbonate"]
    assert query["response"] == ["short"]
    assert "lat" not in query and "lng" not in query
    assert result["response"]["success"]["returned_records"] == 2
    assert len(result["response"]["success"]["data"]) == 2
    assert result["license"] == "CC-BY 4.0"


def test_macrostrat_definitions_are_allowlisted(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda url, **_kwargs: {"success": {"data": [{"id": 1}]}})
    provider, url, result = sector_runtime._remote("crossref", "macrostrat:defs:lithologies", 5)
    assert provider == "Macrostrat public geology API v2"
    assert url == "https://macrostrat.org/api/v2/defs/lithologies"
    assert result["response"]["success"]["data"] == [{"id": 1}]


def test_macrostrat_rejects_coordinates_unbounded_age_and_unknown_routes_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid selector must not call network"))
    with pytest.raises(RuntimeError, match="coordinate and location queries are not exposed"):
        sector_runtime._remote("crossref", "macrostrat:columns", 5)
    with pytest.raises(RuntimeError, match="coordinate and location queries are not exposed"):
        sector_runtime._remote("crossref", "macrostrat:columns|lat=43|lng=-89", 5)
    with pytest.raises(RuntimeError, match="between 0 and 4600"):
        sector_runtime._remote("crossref", "macrostrat:columns|age=9999", 5)
    with pytest.raises(RuntimeError, match="definitions are limited"):
        sector_runtime._remote("crossref", "macrostrat:defs:private-records", 5)



def test_oecd_sdmx_query_uses_explicit_dimensions_and_bounded_period(monkeypatch):
    from aoc import sector_runtime
    captured = {}

    def fake_json(url, **kwargs):
        captured["url"] = url
        captured["headers"] = kwargs.get("headers")
        return {"data": {"dataSets": [], "structure": {"dimensions": {}}}}

    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote(
        "crossref",
        "oecd:OECD.SDD.TPS,DSD_PDB@DF_PDB,1.0|AUS+BEL.CAN.A|start=2021|end=2024",
        5,
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "OECD Data Explorer SDMX API"
    assert "/data/OECD.SDD.TPS,DSD_PDB@DF_PDB,1.0/AUS%2BBEL.CAN.A" in url or "/data/OECD.SDD.TPS,DSD_PDB@DF_PDB,1.0/AUS+BEL.CAN.A" in url
    assert query == {
        "startPeriod": ["2021"], "endPeriod": ["2024"],
        "dimensionAtObservation": ["AllDimensions"], "format": ["jsondata"],
    }
    assert "sdmx.data+json" in captured["headers"]["Accept"]
    assert result["period"] == {"start": "2021", "end": "2024"}


def test_oecd_rejects_unfiltered_or_unbounded_queries_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(
        sector_runtime, "_json",
        lambda *_a, **_k: pytest.fail("invalid OECD selector must not call network"),
    )
    with pytest.raises(RuntimeError, match="unfiltered 'all'"):
        sector_runtime._remote("crossref", "oecd:OECD.SDD.TPS,DF,1|all|start=2021|end=2024", 5)
    with pytest.raises(RuntimeError, match="no wider than four calendar years"):
        sector_runtime._remote("crossref", "oecd:OECD.SDD.TPS,DF,1|AUS.BEL|start=2020|end=2025", 5)
    with pytest.raises(RuntimeError, match="require four-digit"):
        sector_runtime._remote("crossref", "oecd:OECD.SDD.TPS,DF,1|AUS.BEL|start=20x0|end=2024", 5)
    with pytest.raises(RuntimeError, match="explicit identifier codes"):
        sector_runtime._remote("crossref", "oecd:OECD.SDD.TPS,DF,1|AUS.*|start=2021|end=2024", 5)


def test_boc_valet_observations_are_bounded_and_attributed(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        captured["headers"] = headers
        return {"observations": [{"d": "2024-01-01"}, {"d": "2024-01-02"}]}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote(
        "crossref", "boc:FXUSDCAD,FXEURCAD|since=2024-01-01|until=2024-12-31", 1
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "Bank of Canada Valet API"
    assert "/observations/FXUSDCAD,FXEURCAD/json" in url
    assert query == {"start_date": ["2024-01-01"], "end_date": ["2024-12-31"]}
    assert captured["headers"]["Accept"] == "application/json"
    assert result["response"]["returned_observations"] == 1
    assert result["response"]["source_observation_count"] == 2
    assert "bankofcanada.ca/terms" in result["attribution"]


def test_boc_valet_rejects_unbounded_or_invalid_queries_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid Bank of Canada selector must not call network"))
    with pytest.raises(RuntimeError, match="require both"):
        sector_runtime._remote("crossref", "boc:FXUSDCAD|since=2024-01-01", 5)
    with pytest.raises(RuntimeError, match="no wider than five years"):
        sector_runtime._remote("crossref", "boc:FXUSDCAD|since=2010-01-01|until=2020-01-01", 5)
    with pytest.raises(RuntimeError, match="1-5"):
        sector_runtime._remote("crossref", "boc:FXUSDCAD,FXEURCAD,FXGBPUSD,FXJPYUSD,FXAUDUSD,FXCHFUSD|recent=10", 5)
    with pytest.raises(RuntimeError, match="recent must be 1-1000"):
        sector_runtime._remote("crossref", "boc:FXUSDCAD|recent=1001", 5)


def test_frost_observations_use_explicit_station_elements_and_bounded_dates(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    monkeypatch.setenv("AOC_FROST_CLIENT_ID", "test-client")
    def fake_json(url, data=None, headers=None):
        captured["url"] = url
        captured["headers"] = headers
        return {"data": [{"sourceId": "SN18700", "observations": []}, {"sourceId": "SN18701", "observations": []}]}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote(
        "crossref",
        "frost:SN18700|elements=air_temperature|from=2024-01-01T00:00:00Z|to=2024-01-02T00:00:00Z",
        1,
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "MET Norway Frost API"
    assert query["sources"] == ["SN18700"]
    assert query["elements"] == ["air_temperature"]
    assert query["referencetime"] == ["2024-01-01T00:00:00Z/2024-01-02T00:00:00Z"]
    assert captured["headers"]["Authorization"].startswith("Basic ")
    assert result["response"]["returned_sources"] == 1
    assert result["response"]["source_record_count"] == 2


def test_frost_rejects_unbounded_queries_and_missing_credentials_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.delenv("AOC_FROST_CLIENT_ID", raising=False)
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid Frost selector must not call network"))
    with pytest.raises(RuntimeError, match="require explicit elements"):
        sector_runtime._remote("crossref", "frost:SN18700|from=2024-01-01T00:00:00Z|to=2024-01-02T00:00:00Z", 5)
    with pytest.raises(RuntimeError, match="no wider than 31 days"):
        sector_runtime._remote("crossref", "frost:SN18700|elements=air_temperature|from=2024-01-01T00:00:00Z|to=2024-04-01T00:00:00Z", 5)
    with pytest.raises(RuntimeError, match="AOC_FROST_CLIENT_ID"):
        sector_runtime._remote("crossref", "frost:SN18700|elements=air_temperature|from=2024-01-01T00:00:00Z|to=2024-01-02T00:00:00Z", 5)


def test_nasa_power_daily_point_requires_coarse_coordinates_and_bounded_filters(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, **kwargs):
        captured["url"] = url
        return {"header": {"title": "NASA POWER"}, "properties": {"parameter": {"T2M": {"20240101": 21.0, "20240102": 22.0}}}, "geometry": {"type": "Point"}}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote(
        "crossref",
        "nasa-power:-6.2,106.8|parameters=T2M,PRECTOTCORR|start=20240101|end=20240131|community=SB",
        10,
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "NASA POWER Daily Point API"
    assert query["parameters"] == ["T2M,PRECTOTCORR"]
    assert query["time-standard"] == ["UTC"]
    assert query["community"] == ["SB"]
    assert result["period"]["days"] == 31
    assert "NASA POWER" in result["attribution"]


def test_nasa_power_rejects_unbounded_or_precise_selectors_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid NASA POWER selector must not call network"))
    with pytest.raises(RuntimeError, match="requires explicit parameters"):
        sector_runtime._remote("crossref", "nasa-power:-6.2,106.8|start=20240101|end=20240102", 5)
    with pytest.raises(RuntimeError, match="no wider than 31 days"):
        sector_runtime._remote("crossref", "nasa-power:-6.2,106.8|parameters=T2M|start=20240101|end=20240301", 5)
    with pytest.raises(RuntimeError, match="two decimal places"):
        sector_runtime._remote("crossref", "nasa-power:-6.2001,106.8|parameters=T2M|start=20240101|end=20240102", 5)


def test_ons_dataset_catalog_filters_personal_contact_fields(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, **kwargs):
        captured["url"] = url
        return {"total_count": 1, "offset": 0, "items": [{"id": "cpih01", "title": "Consumer Prices Index", "license": "Open Government Licence v3.0", "contacts": [{"email": "private@example.invalid"}]}]}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("crossref", "ons:datasets|type=static|offset=0", 5)
    assert provider == "Office for National Statistics Beta API"
    assert "type=static" in url
    assert result["items"] == [{"id": "cpih01", "title": "Consumer Prices Index", "license": "Open Government Licence v3.0"}]
    assert "contacts" not in str(result)


def test_ons_rejects_invalid_dataset_selectors_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid ONS selector must not call network"))
    with pytest.raises(RuntimeError, match="type must be"):
        sector_runtime._remote("crossref", "ons:datasets|type=people", 5)
    with pytest.raises(RuntimeError, match="dataset ID"):
        sector_runtime._remote("crossref", "ons:dataset:../private", 5)
    with pytest.raises(RuntimeError, match="offset must be"):
        sector_runtime._remote("crossref", "ons:datasets|offset=10001", 5)


def test_open_meteo_air_quality_is_bounded_and_attributed(monkeypatch):
    from aoc import sector_runtime
    captured = {}
    def fake_json(url, **kwargs):
        captured["url"] = url
        return {
            "latitude": -6.2, "longitude": 106.8, "timezone": "UTC",
            "hourly": {"time": ["2026-12-01T00:00", "2026-12-01T01:00"], "pm2_5": [12.0, 13.0], "pm10": [20.0, 21.0]},
            "hourly_units": {"pm2_5": "μg/m³", "pm10": "μg/m³"},
        }
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote(
        "crossref", "open-meteo-air:-6.2,106.8|variables=pm2_5,pm10|days=2", 10
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "Open-Meteo Air Quality API (CAMS)"
    assert query["hourly"] == ["pm2_5,pm10"]
    assert query["forecast_days"] == ["2"]
    assert result["response"]["hourly"]["pm2_5"] == [12.0, 13.0]
    assert "CAMS" in result["attribution"]
    assert result["limits"]["coordinates_decimal_places"] == 2


def test_open_meteo_air_quality_rejects_unbounded_selectors_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid selector must not call network"))
    with pytest.raises(RuntimeError, match="two decimal places"):
        sector_runtime._remote("crossref", "open-meteo-air:-6.2001,106.8|variables=pm2_5", 5)
    with pytest.raises(RuntimeError, match="1-5 unique"):
        sector_runtime._remote("crossref", "open-meteo-air:-6.2,106.8|variables=pm2_5,pm10,ozone,dust,carbon_monoxide,carbon_dioxide", 5)
    with pytest.raises(RuntimeError, match="between 1 and 5"):
        sector_runtime._remote("crossref", "open-meteo-air:-6.2,106.8|variables=pm2_5|days=7", 5)


def test_library_of_congress_archive_search_is_bounded_and_attributed(monkeypatch):
    from aoc import sector_runtime
    def fake_json(url, **kwargs):
        return {"pagination": {"total": 1}, "results": [{"id": "https://www.loc.gov/item/x/", "title": "Public archive item", "rights": "No known restrictions", "email": "private@example.invalid"}]}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("wayback-cdx", "loc:historic maps", 50)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "Library of Congress loc.gov JSON API"
    assert query["fo"] == ["json"] and query["c"] == ["25"] and query["sp"] == ["1"]
    assert result["results"][0]["title"] == "Public archive item"
    assert "email" not in str(result)
    assert result["limits"]["requests_per_minute"] == 20


def test_library_of_congress_rejects_oversized_queries_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid LOC query must not call network"))
    with pytest.raises(RuntimeError, match="1-160"):
        sector_runtime._remote("wayback-cdx", "loc:" + "x" * 161, 5)


def test_tvmaze_public_metadata_search_is_bounded_and_attributed(monkeypatch):
    from aoc import sector_runtime
    def fake_json(url, **kwargs):
        assert "search/shows" in url
        return [{"score": 9.2, "show": {"id": 123, "name": "Sample Show", "genres": ["Drama"], "summary": "Public synopsis", "image": {"original": "https://example.invalid/image.jpg"}}}]
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote("radio-browser", "tvmaze:sample show", 50)
    assert provider == "TVmaze public TV metadata API"
    assert len(result["results"]) == 1 and result["results"][0]["name"] == "Sample Show"
    assert "image" not in str(result)
    assert "CC BY-SA" in result["attribution"]


def test_tvmaze_rejects_oversized_query_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid TVmaze query must not call network"))
    with pytest.raises(RuntimeError, match="1-120"):
        sector_runtime._remote("radio-browser", "tvmaze:" + "x" * 121, 5)



def test_open_prices_search_is_bounded_attributed_and_minimized(monkeypatch):
    from aoc import sector_runtime
    def fake_json(url, **kwargs):
        captured["url"] = url
        return {
            "page": 1, "pages": 3, "size": 10, "total": 25,
            "items": [{
                "type": "PRODUCT", "product_code": "0123456789012",
                "product_name": "Sample Oat Drink", "price": 2.49,
                "currency": "EUR", "date": "2026-12-01",
                "price_is_discounted": False, "owner": "private-user",
                "owner_comment": "private note", "proof_id": 123,
                "product": {"code": "0123456789012", "product_name": "Sample Oat Drink",
                            "categories_tags": ["en:beverages"], "labels_tags": ["en:organic"]},
                "location": {"osm_name": "Specific Shop", "osm_lat": 48.1, "osm_lon": 2.3,
                             "osm_address_city": "Paris", "osm_address_country": "France"},
                "proof": {"owner": "private-user", "file_path": "/private/proof.jpg"},
            }]
        }
    captured = {}
    monkeypatch.setattr(sector_runtime, "_json", fake_json)
    provider, url, result = sector_runtime._remote(
        "food", "prices:Sample Oat Drink|currency=EUR|since=2026-11-01|until=2026-12-01", 10
    )
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert provider == "Open Prices public read API"
    assert urllib.parse.urlsplit(url).netloc == "prices.openfoodfacts.org"
    assert query["product_name"] == ["Sample Oat Drink"]
    assert query["size"] == ["10"] and query["page"] == ["1"]
    assert query["currency"] == ["EUR"]
    assert query["date__gte"] == ["2026-11-01"] and query["date__lte"] == ["2026-12-01"]
    assert result["results"][0]["price"] == 2.49
    assert result["results"][0]["product_name"] == "Sample Oat Drink"
    assert "owner" not in str(result) and "owner_comment" not in str(result)
    assert "proof_id" not in str(result) and "file_path" not in str(result) and "private-user" not in str(result) and "osm_lat" not in str(result)
    assert "Specific Shop" not in str(result) and "Paris" not in str(result)
    assert "ODbL" in result["attribution"]
    assert result["limits"]["requests_per_call"] == 1


def test_open_prices_rejects_invalid_or_unbounded_filters_before_network(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("invalid Open Prices query must not call network"))
    with pytest.raises(RuntimeError, match="currency"):
        sector_runtime._remote("food", "prices:Tea|currency=EURO", 5)
    with pytest.raises(RuntimeError, match="both since and until"):
        sector_runtime._remote("food", "prices:Tea|since=2026-01-01", 5)
    with pytest.raises(RuntimeError, match="no wider than 367 days"):
        sector_runtime._remote("food", "prices:Tea|since=2024-01-01|until=2026-01-01", 5)
    with pytest.raises(RuntimeError, match="Open Prices options"):
        sector_runtime._remote("food", "prices:Tea|owner=someone", 5)
    with pytest.raises(RuntimeError, match="1-100"):
        sector_runtime._remote("food", "prices:" + "x" * 101, 5)



def test_gleif_search_is_bounded_and_minimizes_entity_fields(monkeypatch):
    captured = {}
    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse({"meta": {"pagination": {"total": 1, "lastPage": 1}},
            "data": [{"id": "5493001KJTIIGC8Y1R12", "attributes": {
                "lei": "5493001KJTIIGC8Y1R12",
                "entity": {"legalName": {"name": "Example Holdings Ltd"}, "status": "ACTIVE",
                           "legalJurisdiction": "GB", "category": "GENERAL",
                           "legalAddress": {"country": "GB", "addressLines": ["Private street"]}},
                "registration": {"status": "ISSUED", "initialRegistrationDate": "2020-01-01",
                                 "lastUpdateDate": "2026-01-01", "nextRenewalDate": "2027-01-01"},
                "bic": "SHOULD_NOT_BE_RETURNED"}}]})
    monkeypatch.setattr(gleif.urllib.request, "urlopen", fake)
    result = gleif.search_entities("Example Holdings", country="gb", limit=7, page=1)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert query["filter[entity.legalName]"] == ["Example Holdings"]
    assert query["filter[entity.legalAddress.country]"] == ["GB"]
    assert query["page[size]"] == ["7"]
    assert result["results"][0]["legal_name"] == "Example Holdings Ltd"
    assert "legal_address_country" in result["results"][0]
    assert "addressLines" not in json.dumps(result)
    assert "bic" not in json.dumps(result)


def test_gleif_rejects_invalid_search_and_lei_before_network(monkeypatch):
    monkeypatch.setattr(gleif.urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("invalid input must not call network"))
    with pytest.raises(gleif.ProviderError, match="1-160"):
        gleif.search_entities(" ")
    with pytest.raises(gleif.ProviderError, match="two-letter"):
        gleif.search_entities("Example", country="GBR")
    with pytest.raises(gleif.ProviderError, match="20 alphanumeric"):
        gleif.get_entity("not-an-lei")


def test_gleif_exact_lei_lookup(monkeypatch):
    monkeypatch.setattr(gleif, "_request", lambda _url: {"data": {"id": "5493001KJTIIGC8Y1R12",
        "attributes": {"lei": "5493001KJTIIGC8Y1R12", "entity": {"legalName": {"name": "Example Ltd"}},
                      "registration": {"status": "ISSUED"}}}})
    result = gleif.get_entity("5493001KJTIIGC8Y1R12")
    assert result["result"]["legal_name"] == "Example Ltd"
    assert result["result"]["registration_status"] == "ISSUED"


def test_cli_exposes_gleif_provider_commands(monkeypatch):
    from aoc import cli
    for argv in (
        ["osint", "provider", "gleif", "search", "--help"],
        ["osint", "provider", "gleif", "entity", "--help"],
    ):
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 0


def test_companies_house_search_uses_basic_auth_and_minimizes_company_data(monkeypatch):
    captured = {}
    payload = {"total_results": 1, "items": [{
        "company_number": "01234567", "title": "Example Holdings Limited",
        "company_status": "active", "company_type": "ltd",
        "date_of_creation": "2010-01-02", "jurisdiction": "england-wales",
        "address": {"address_line_1": "private address"},
        "officers": [{"name": "private person"}],
    }]}

    def fake(request, timeout):
        captured["url"] = request.full_url
        captured["auth"] = request.get_header("Authorization")
        return FakeResponse(payload)

    monkeypatch.setenv("COMPANIES_HOUSE_API_KEY", "test-key")
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = companies_house.search_companies("Example Holdings", limit=10)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert query == {"q": ["Example Holdings"], "items_per_page": ["10"], "start_index": ["0"]}
    assert captured["auth"].startswith("Basic ")
    assert result["results"][0]["company_number"] == "01234567"
    assert "address" not in result["results"][0]
    assert "officers" not in result["results"][0]


def test_companies_house_company_profile_omits_address_and_people(monkeypatch):
    monkeypatch.setenv("COMPANIES_HOUSE_API_KEY", "test-key")
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: FakeResponse({
        "company_number": "01234567", "company_name": "Example Holdings Limited",
        "company_status": "active", "type": "ltd", "sic_codes": ["62020"],
        "registered_office_address": {"address_line_1": "private address"},
        "officers": [{"name": "private person"}],
        "persons_with_significant_control": [{"name": "private person"}],
        "accounts": {"next_due": "2027-01-01", "overdue": False},
    }))
    result = companies_house.get_company("01234567")["result"]
    assert result["company_name"] == "Example Holdings Limited"
    assert result["sic_codes"] == ["62020"]
    assert result["accounts"]["next_due"] == "2027-01-01"
    assert "registered_office_address" not in result
    assert "officers" not in result
    assert "persons_with_significant_control" not in result


def test_companies_house_filing_history_is_bounded_and_minimized(monkeypatch):
    captured = {}
    monkeypatch.setenv("COMPANIES_HOUSE_API_KEY", "test-key")

    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse({"total_count": 1, "items": [{
            "transaction_id": "abc123", "date": "2026-01-01", "type": "AA",
            "category": "accounts", "description": "contains private person name", "pages": 2,
        }]})

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = companies_house.get_filing_history("01234567", limit=5, start_index=10)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert query == {"items_per_page": ["5"], "start_index": ["10"]}
    assert result["results"][0]["transaction_id"] == "abc123"
    assert "description" not in result["results"][0]


def test_companies_house_requires_key_and_rejects_invalid_inputs(monkeypatch):
    monkeypatch.delenv("COMPANIES_HOUSE_API_KEY", raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(companies_house.ProviderError, match="COMPANIES_HOUSE_API_KEY"):
        companies_house.search_companies("Example Ltd")
    monkeypatch.setenv("COMPANIES_HOUSE_API_KEY", "test-key")
    with pytest.raises(companies_house.ProviderError, match="company number"):
        companies_house.get_company("../123")
    with pytest.raises(companies_house.ProviderError, match="1 and 50"):
        companies_house.search_companies("Example Ltd", limit=51)


def test_companies_house_cli_help_exposes_registry_commands():
    import subprocess
    import sys
    cli = Path(__file__).parents[1] / "python" / "aoc" / "cli.py"
    result = subprocess.run([sys.executable, str(cli), "provider", "companies-house", "--help"],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert "search" in result.stdout and "company" in result.stdout and "filings" in result.stdout


def test_sec_company_facts_lookup_uses_standardized_concept_and_bounds_observations(monkeypatch):
    from aoc import sector_runtime

    captured = {}

    def fake(url, headers=None):
        captured["url"] = url
        return {
            "entityName": "Example Corporation",
            "facts": {"us-gaap": {"Revenues": {
                "label": "Revenue",
                "description": "Revenue from contracts with customers",
                "units": {"USD": [
                    {"fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01",
                     "end": "2024-12-31", "val": 100, "frame": "CY2024"},
                    {"fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-01",
                     "end": "2025-12-31", "val": 120, "frame": "CY2025"},
                ]}
            }}}
        }

    monkeypatch.setattr(sector_runtime, "_json", fake)
    provider, url, result = sector_runtime._remote("sec", "facts:320193:Revenues", 1)
    assert provider == "SEC EDGAR Company Facts API"
    assert captured["url"] == url
    assert url.endswith("/CIK0000320193.json")
    assert result["taxonomy"] == "us-gaap"
    assert result["units"]["USD"][0]["val"] == 120
    assert len(result["units"]["USD"]) == 1


def test_sec_company_facts_rejects_custom_taxonomy_and_invalid_cik(monkeypatch):
    from aoc import sector_runtime

    monkeypatch.setattr(sector_runtime, "_json", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(RuntimeError, match="numeric CIK"):
        sector_runtime._remote("sec", "facts:ABC:Revenues", 5)
    with pytest.raises(RuntimeError, match="concept"):
        sector_runtime._remote("sec", "facts:320193:Revenue-Other", 5)


def test_fdic_bankfind_institution_search_uses_official_endpoint_and_minimizes_fields(monkeypatch):
    from aoc.providers import fdic_bankfind

    captured = {}
    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse({"meta": {"total": 1}, "data": [{"data": {
            "NAME": "Example Bank", "CERT": 123, "ACTIVE": 1, "ASSET": 1000,
            "ADDRESS": "DO NOT RETURN", "OFFICER": "DO NOT RETURN"
        }}]})
    monkeypatch.setattr(fdic_bankfind.urllib.request, "urlopen", fake)
    source, result = fdic_bankfind.run("institutions:Example Bank|state=CA|active=true", 5)
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert urllib.parse.urlsplit(captured["url"]).path == "/banks/institutions"
    assert params["search"] == ["NAME:Example Bank"]
    assert params["filters"] == ["STALP:CA AND ACTIVE:1"]
    assert params["limit"] == ["5"]
    assert result["total_count"] == 1
    assert result["records"][0] == {"NAME": "Example Bank", "CERT": 123, "ACTIVE": 1, "ASSET": 1000}
    assert "ADDRESS" not in json.dumps(result)
    assert "OFFICER" not in json.dumps(result)
    assert source.startswith("https://api.fdic.gov/banks/institutions?")


def test_fdic_bankfind_financials_are_bounded_and_allowlisted(monkeypatch):
    from aoc.providers import fdic_bankfind

    captured = {}
    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse({"meta": {"total": 171}, "data": [{"data": {
            "CERT": 628, "NAME": "Example Bank", "REPDTE": "20260930",
            "ASSET": 100000, "DEP": 70000, "ROA": 1.2, "ROE": 9.5,
            "CUSTOMER_NAME": "DO NOT RETURN"
        }}]})
    monkeypatch.setattr(fdic_bankfind.urllib.request, "urlopen", fake)
    source, result = fdic_bankfind.run("financials:628", 3)
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert urllib.parse.urlsplit(captured["url"]).path == "/banks/financials"
    assert params["filters"] == ["CERT:628"]
    assert params["limit"] == ["3"]
    assert result["total_count"] == 171
    assert result["records"][0]["REPDTE"] == "20260930"
    assert "CUSTOMER_NAME" not in json.dumps(result)
    assert "private transactions" in result["scope"]


def test_fdic_bankfind_branch_lookup_omits_street_address(monkeypatch):
    from aoc.providers import fdic_bankfind

    def fake(request, timeout):
        return FakeResponse({"data": [{"data": {
            "CERT": 628, "NAME": "Example Bank", "OFFNAME": "Main Office",
            "OFFNUM": 0, "CITY": "Columbus", "STALP": "OH", "ZIP": "43240",
            "LATITUDE": 40.1, "LONGITUDE": -83.0, "ADDRESS": "PRIVATE STREET"
        }}]})
    monkeypatch.setattr(fdic_bankfind.urllib.request, "urlopen", fake)
    _, result = fdic_bankfind.run("locations:628|state=OH", 2)
    assert result["records"][0]["CITY"] == "Columbus"
    assert result["records"][0]["LATITUDE"] == 40.1
    assert "ADDRESS" not in json.dumps(result)


def test_fdic_bankfind_failures_date_range_is_validated_and_encoded(monkeypatch):
    from aoc.providers import fdic_bankfind

    captured = {}
    def fake(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse({"data": []})
    monkeypatch.setattr(fdic_bankfind.urllib.request, "urlopen", fake)
    _, result = fdic_bankfind.run("failures:all|from=2023-01-01|to=2024-01-01|state=CA", 4)
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(captured["url"]).query)
    assert params["filters"] == ["PSTALP:CA AND FAILDATE:[2023-01-01 TO 2024-01-01]"]
    assert result["records"] == []


def test_fdic_bankfind_rejects_invalid_queries_before_network(monkeypatch):
    from aoc.providers import fdic_bankfind

    monkeypatch.setattr(fdic_bankfind.urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("invalid input must not call network"))
    with pytest.raises(fdic_bankfind.ProviderError, match="certificate"):
        fdic_bankfind.run("financials:0", 5)
    with pytest.raises(fdic_bankfind.ProviderError, match="date filtering"):
        fdic_bankfind.run("financials:628|from=2024-01-01", 5)
    with pytest.raises(fdic_bankfind.ProviderError, match="earlier"):
        fdic_bankfind.run("failures:all|from=2025-01-01|to=2024-01-01", 5)
    with pytest.raises(fdic_bankfind.ProviderError, match="query subject"):
        fdic_bankfind.run('institutions:Bank" OR ACTIVE:1', 5)


def test_bank_intelligence_sector_routes_to_fdic_adapter(monkeypatch):
    from aoc import sector_runtime
    from aoc.providers import fdic_bankfind

    monkeypatch.setattr(fdic_bankfind, "run", lambda query, limit: (
        "https://api.fdic.gov/banks/institutions?limit=1", {"records": [{"CERT": 123}]}
    ))
    provider, source, records = sector_runtime._remote("fdic", "institutions:Example Bank", 1)
    assert provider == "FDIC BankFind Suite API"
    assert source.endswith("limit=1")
    assert records["records"][0]["CERT"] == 123


def _ecb_test_workbook():
    workbook = b'''<?xml version="1.0" encoding="UTF-8"?>
    <workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
      xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
      <sheets><sheet name="Part A" sheetId="1" r:id="rId1"/></sheets></workbook>'''
    rels = b'''<?xml version="1.0" encoding="UTF-8"?>
    <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
      <Relationship Id="rId1" Target="worksheets/sheet1.xml"
       Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"/>
    </Relationships>'''
    sheet = b'''<?xml version="1.0" encoding="UTF-8"?>
    <worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
      <sheetData>
        <row r="1"><c r="A1" t="inlineStr"><is><t>Name</t></is></c><c r="B1" t="inlineStr"><is><t>Country</t></is></c><c r="C1" t="inlineStr"><is><t>LEI</t></is></c></row>
        <row r="2"><c r="A2" t="inlineStr"><is><t>Example Bank</t></is></c><c r="B2" t="inlineStr"><is><t>DE</t></is></c><c r="C2" t="inlineStr"><is><t>549300EXAMPLE00000000</t></is></c></row>
      </sheetData></worksheet>'''
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    return buffer.getvalue()


def test_bis_sdmx_data_query_uses_v2_endpoint_and_parses_aggregate_observations(monkeypatch):
    from aoc.providers import bis_sdmx

    captured = {}
    xml = b'''<StructureSpecificData><DataSet><Series FREQ="Q" REF_AREA="US">
      <Obs TIME_PERIOD="2025-Q4" OBS_VALUE="1.25"/>
    </Series></DataSet></StructureSpecificData>'''
    monkeypatch.setattr(bis_sdmx, "_fetch", lambda url: captured.setdefault("url", url) or xml)
    # setdefault returns the URL, so use a response fixture for the actual body.
    monkeypatch.setattr(bis_sdmx, "_fetch", lambda url: (captured.update(url=url), xml)[1])
    provider, result = bis_sdmx.run("data:WS_LBS_D_PUB:*", 4)
    assert provider == "BIS Statistics SDMX API"
    assert "/data/dataflow/BIS/WS_LBS_D_PUB/+/*" in captured["url"]
    assert "lastNObservations=4" in captured["url"]
    assert result["records"][0]["TIME_PERIOD"] == "2025-Q4"
    assert result["records"][0]["OBS_VALUE"] == "1.25"
    assert result["scope"].startswith("Published aggregate")


def test_bis_sdmx_rejects_unapproved_flow_and_unsafe_key(monkeypatch):
    from aoc.providers import bis_sdmx

    monkeypatch.setattr(bis_sdmx, "_fetch", lambda *_: pytest.fail("invalid query must not call network"))
    with pytest.raises(bis_sdmx.ProviderError, match="supported BIS dataflows"):
        bis_sdmx.run("data:UNKNOWN_FLOW:*", 5)
    with pytest.raises(bis_sdmx.ProviderError, match="SDMX key"):
        bis_sdmx.run("data:WS_LBS_D_PUB:../private", 5)


def test_ecb_supervised_xlsx_parser_extracts_institution_name_country_and_lei():
    from aoc.providers import ecb_supervised

    records = ecb_supervised._parse_xlsx(_ecb_test_workbook())
    assert len(records) == 1
    assert records[0]["Name"] == "Example Bank"
    assert records[0]["Country"] == "DE"
    assert records[0]["LEI"] == "549300EXAMPLE00000000"
    assert records[0]["_sheet"] == "Part A"


def test_ecb_supervised_search_uses_current_official_xlsx_and_cutoff(monkeypatch):
    from aoc.providers import ecb_supervised

    def fake_fetch(url, accept):
        if url == ecb_supervised.LANDING:
            return b'<p>23 October 2026</p><p>Cut-off date 1 September 2026</p><a href="/ecb/pub/pdf/ssm.listofsupervisedentities202610.en.xlsx">XLSX</a>'
        return _ecb_test_workbook()

    monkeypatch.setattr(ecb_supervised, "_fetch", fake_fetch)
    provider, source, result = ecb_supervised.run("ecb:search:Example", 5)
    assert provider == "ECB List of Supervised Entities (official XLSX)"
    assert source.endswith(".xlsx")
    assert result["cut_off_date"] == "1 September 2026"
    assert result["match_count"] == 1
    assert result["records"][0]["Name"] == "Example Bank"


def test_bank_intelligence_runtime_routes_ecb_and_bis_adapters(monkeypatch):
    from aoc import sector_runtime
    from aoc.providers import bis_sdmx, ecb_supervised

    monkeypatch.setattr(ecb_supervised, "run", lambda query, limit: (
        "ECB List of Supervised Entities", "https://example.invalid/list.xlsx", {"records": [{"Name": "Example"}]}
    ))
    monkeypatch.setattr(bis_sdmx, "run", lambda query, limit: (
        "BIS Statistics SDMX API", {"records": [{"OBS_VALUE": "1"}]}
    ))
    assert sector_runtime._remote("fdic", "ecb:list", 1)[0] == "ECB List of Supervised Entities"
    bis_result = sector_runtime._remote("fdic", "bis:data:WS_LBS_D_PUB:*", 1)
    assert bis_result[0] == "BIS Statistics SDMX API"
    assert bis_result[2]["records"][0]["OBS_VALUE"] == "1"


def test_wipo_brand_directory_has_all_194_member_jurisdictions():
    from aoc.providers import wipo_trademark
    provider, source, result = wipo_trademark.search("wipo:coverage", 50)
    assert provider == "WIPO Member State jurisdiction discovery index"
    assert source == "https://www.wipo.int/en/web/about-wipo/member-states"
    assert result["total_jurisdictions"] == 194
    assert result["coverage"]["live_national_registry_connectors"] == 0
    assert len(result["records"]) == 50
    assert result["records"][0]["registry_access_status"] == "not-assessed"


def test_wipo_brand_search_is_manual_and_never_queries_network(monkeypatch):
    from aoc.providers import wipo_trademark
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("WIPO GBD must not be queried automatically"))
    provider, source, result = wipo_trademark.search("wipo:search:Example Brand", 10)
    assert provider == "WIPO-first manual trademark search launcher"
    assert source == "https://branddb.wipo.int/en/"
    assert result["search_term_to_enter_manually"] == "Example Brand"
    assert result["automated_query_performed"] is False
    assert result["access_mode"] == "manual-browser-only"


def test_wipo_country_lookup_is_exact_and_reports_unassessed_registry():
    from aoc.providers import wipo_trademark
    _provider, _source, result = wipo_trademark.search("country:Indonesia", 10)
    assert result["country"]["name"] == "Indonesia"
    assert result["country"]["registry_access_status"] == "not-assessed"


def test_wipo_country_lookup_rejects_unknown_country():
    from aoc.providers import wipo_trademark
    with pytest.raises(wipo_trademark.ProviderError, match="country not found"):
        wipo_trademark.search("country:Atlantis", 10)


def test_brand_trademark_runtime_routes_to_wipo_by_default(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("WIPO search must stay manual"))
    provider, source, result = sector_runtime._remote("brand-trademark", "wipo:search:Example", 5)
    assert provider == "WIPO-first manual trademark search launcher"
    assert source == "https://branddb.wipo.int/en/"
    assert result["automated_query_performed"] is False



def test_euipo_trademark_search_uses_official_oauth_and_bounded_search(monkeypatch):
    monkeypatch.setenv("EUIPO_CLIENT_ID", "test-client")
    monkeypatch.setenv("EUIPO_CLIENT_SECRET", "test-secret")
    captured = []

    class Response:
        def __init__(self, payload):
            self.payload = json.dumps(payload).encode("utf-8")
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def read(self, *_args): return self.payload

    def fake(request, timeout):
        captured.append(request)
        if len(captured) == 1:
            return Response({"access_token": "test-token"})
        return Response({"trademarks": [{"applicationNumber": "018000001"}],
                         "totalElements": 1, "totalPages": 1, "page": 0, "size": 10})

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider, endpoint, result = euipo_trademark.search("euipo:search:Example Mark", 10)
    assert provider == "EUIPO Trademark Search API (eSearch Plus)"
    assert endpoint == "https://api.euipo.europa.eu/trademark-search/trademarks"
    token_form = urllib.parse.parse_qs(captured[0].data.decode("utf-8"))
    assert token_form == {"client_id": ["test-client"], "client_secret": ["test-secret"],
                          "grant_type": ["client_credentials"], "scope": ["uid"]}
    assert captured[1].get_header("Authorization") == "Bearer test-token"
    assert captured[1].get_header("X-ibm-client-id") == "test-client"
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(captured[1].full_url).query)
    assert query["query"] == ['wordMarkSpecification.verbalElement=="Example Mark"']
    assert query["page"] == ["0"] and query["size"] == ["10"]
    assert result["results"][0]["applicationNumber"] == "018000001"
    assert "not the separate TMview API" in result["coverage_note"]


def test_euipo_sandbox_uses_separate_auth_and_api_hosts(monkeypatch):
    monkeypatch.setenv("EUIPO_CLIENT_ID", "test-client")
    monkeypatch.setenv("EUIPO_CLIENT_SECRET", "test-secret")
    urls = []
    class Response:
        def __init__(self, payload): self.payload = json.dumps(payload).encode()
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def read(self, *_args): return self.payload
    def fake(request, timeout):
        urls.append(request.full_url)
        return Response({"access_token": "sandbox-token"} if len(urls) == 1 else {"trademarks": []})
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider, endpoint, result = euipo_trademark.search("euipo:sandbox:search:Example", 5)
    assert urls[0].startswith("https://auth-sandbox.euipo.europa.eu/")
    assert endpoint == "https://api-sandbox.euipo.europa.eu/trademark-search/trademarks"
    assert result["environment"] == "sandbox"


def test_euipo_rejects_invalid_queries_and_missing_credentials_before_network(monkeypatch):
    monkeypatch.delenv("EUIPO_CLIENT_ID", raising=False)
    monkeypatch.delenv("EUIPO_CLIENT_SECRET", raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(euipo_trademark.ProviderError, match="limit must be 1-50"):
        euipo_trademark.search("euipo:search:Example", 0)
    with pytest.raises(euipo_trademark.ProviderError, match="reserved RSQL"):
        euipo_trademark.search("euipo:search:Example;status==REGISTERED", 5)
    with pytest.raises(euipo_trademark.ProviderError, match="EUIPO_CLIENT_ID"):
        euipo_trademark.search("euipo:search:Example", 5)


def test_runtime_routes_euipo_prefix_to_official_adapter(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(euipo_trademark, "search", lambda query, limit: ("EUIPO test", "https://example.test", {"query": query, "limit": limit}))
    provider, url, result = sector_runtime._remote("brand-trademark", "euipo:search:Example", 7)
    assert provider == "EUIPO test"
    assert url == "https://example.test"
    assert result == {"query": "euipo:search:Example", "limit": 7}



def test_ip_australia_trademark_search_uses_oauth_and_official_quick_search(monkeypatch):
    monkeypatch.setenv("IPAUSTRALIA_CLIENT_ID", "test-client")
    monkeypatch.setenv("IPAUSTRALIA_CLIENT_SECRET", "test-secret")
    captured = []

    class Response:
        def __init__(self, payload):
            self.payload = json.dumps(payload).encode("utf-8")
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def read(self, *_args): return self.payload

    def fake(request, timeout):
        captured.append(request)
        if len(captured) == 1:
            return Response({"access_token": "test-token", "expires_in": 3600, "token_type": "Bearer"})
        return Response({"tradeMarkNumbers": ["1234567", "1234568"]})

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider, endpoint, result = ip_australia_trademark.search("ipau:search:Example Mark", 10)
    assert provider == "IP Australia Trade Mark Search API"
    assert endpoint == "https://production.api.ipaustralia.gov.au/public/australian-trade-mark-search-api/v1/search/quick"
    token_form = urllib.parse.parse_qs(captured[0].data.decode("utf-8"))
    assert token_form == {
        "grant_type": ["client_credentials"],
        "client_id": ["test-client"],
        "client_secret": ["test-secret"],
    }
    assert captured[1].get_header("Authorization") == "Bearer test-token"
    body = json.loads(captured[1].data.decode("utf-8"))
    assert body["query"] == "Example Mark"
    assert body["sort"] == {"field": "NUMBER", "direction": "ASCENDING"}
    assert body["filters"]["quickSearchType"] == ["WORD"]
    assert result["upstream_response"]["tradeMarkNumbers"] == ["1234567", "1234568"]
    assert result["pagination"] == "not-documented"


def test_ip_australia_sandbox_uses_test_hosts(monkeypatch):
    monkeypatch.setenv("IPAUSTRALIA_CLIENT_ID", "test-client")
    monkeypatch.setenv("IPAUSTRALIA_CLIENT_SECRET", "test-secret")
    urls = []

    class Response:
        def __init__(self, payload): self.payload = json.dumps(payload).encode()
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def read(self, *_args): return self.payload

    def fake(request, timeout):
        urls.append(request.full_url)
        return Response({"access_token": "sandbox-token"} if len(urls) == 1 else {"tradeMarkNumbers": []})

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider, endpoint, result = ip_australia_trademark.search("ipau:sandbox:search:Example", 5)
    assert urls[0] == "https://test.api.ipaustralia.gov.au/public/external-token-api/v1/access_token"
    assert endpoint.startswith("https://test.api.ipaustralia.gov.au/public/australian-trade-mark-search-api/v1/")
    assert result["environment"] == "sandbox"


def test_ip_australia_rejects_invalid_queries_and_missing_credentials(monkeypatch):
    monkeypatch.delenv("IPAUSTRALIA_CLIENT_ID", raising=False)
    monkeypatch.delenv("IPAUSTRALIA_CLIENT_SECRET", raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("must not call network"))
    with pytest.raises(ip_australia_trademark.ProviderError, match="1-200"):
        ip_australia_trademark.search("ipau:search:", 5)
    with pytest.raises(ip_australia_trademark.ProviderError, match="printable"):
        ip_australia_trademark.search("ipau:search:bad" + chr(10) + "term", 5)
    with pytest.raises(ip_australia_trademark.ProviderError, match="IPAUSTRALIA_CLIENT_ID"):
        ip_australia_trademark.search("ipau:search:Example", 5)


def test_runtime_routes_ip_australia_prefix_to_official_adapter(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(ip_australia_trademark, "search", lambda query, limit: (
        "IP Australia test", "https://example.test", {"query": query, "limit": limit}
    ))
    provider, url, result = sector_runtime._remote("brand-trademark", "ipau:search:Example", 7)
    assert provider == "IP Australia test"
    assert url == "https://example.test"
    assert result == {"query": "ipau:search:Example", "limit": 7}


def test_inpi_wordmark_query_builder_uses_documented_fields_and_rejects_query_injection():
    assert inpi_trademark._query_expression("Maison des innovateurs", "contains") == "[NGram_mark=Maison des innovateurs]"
    assert inpi_trademark._query_expression("archidat", "prefix") == "[Mark_Exp=archidat*]"
    for unsafe in ("name] OU [ApplicantIdentifier=123", "name*", "name;SAUF;owner", "name\nowner", "name OU owner"):
        with pytest.raises(inpi_trademark.ProviderError):
            inpi_trademark._query_expression(unsafe, "contains")


def test_inpi_search_uses_official_csrf_session_and_wordmark_only_fields(monkeypatch):
    monkeypatch.setenv("INPI_API_USERNAME", "test-user")
    monkeypatch.setenv("INPI_API_PASSWORD", "test-password")
    monkeypatch.setenv("INPI_X_FORWARDED_FOR", "8.8.8.8")
    captured = []

    class FakeCookie:
        def __init__(self, name, value):
            self.name = name
            self.value = value

    class FakeJar:
        def __init__(self):
            self.values = {}
        def __iter__(self):
            return iter([FakeCookie(k, v) for k, v in self.values.items()])

    jar = FakeJar()
    monkeypatch.setattr(inpi_trademark, "_build_session", lambda: (object(), jar))

    def fake_request(_opener, url, data=None, headers=None, method=None):
        captured.append({"url": url, "data": data, "headers": headers or {}, "method": method})
        if url == inpi_trademark.AUTH_URL:
            jar.values["XSRF-TOKEN"] = "csrf-token"
            return b""
        if url == inpi_trademark.LOGIN_URL:
            jar.values["access_token"] = "access-token"
            jar.values["refresh_token"] = "refresh-token"
            return b"{}"
        assert url == inpi_trademark.SEARCH_URL
        return json.dumps({"results": [{
            "ApplicationNumber": "FR123",
            "Mark": "EXAMPLE",
            "ClassNumber": "9",
            "MarkCurrentStatusCode": "Registered",
            "DEPOSANT": "must-not-be-returned",
        }]}).encode("utf-8")

    monkeypatch.setattr(inpi_trademark, "_request", fake_request)
    provider, endpoint, result = inpi_trademark.search("inpi:search:Example Brand", 5)

    assert provider == "INPI API PI Marques (official FR/EU/WO word-mark search)"
    assert endpoint == inpi_trademark.SEARCH_URL
    assert [call["url"] for call in captured] == [
        inpi_trademark.AUTH_URL, inpi_trademark.LOGIN_URL, inpi_trademark.SEARCH_URL
    ]
    login = json.loads(captured[1]["data"].decode("utf-8"))
    assert login == {"username": "test-user", "password": "test-password", "rememberMe": True}
    search_call = captured[2]
    assert search_call["headers"]["X-XSRF-TOKEN"] == "csrf-token"
    assert search_call["headers"]["X-Forwarded-For"] == "8.8.8.8"
    cookie = dict(part.strip().split("=", 1) for part in search_call["headers"]["Cookie"].split(";"))
    assert cookie == {"XSRF-TOKEN": "csrf-token", "access_token": "access-token", "session_token": "refresh-token"}
    body = json.loads(search_call["data"].decode("utf-8"))
    assert body["collections"] == ["FR", "EU", "WO"]
    assert body["query"] == "[NGram_mark=Example Brand]"
    assert body["fields"] == "ApplicationNumber,Mark,ClassNumber,MarkCurrentStatusCode"
    assert body["position"] == 0 and body["size"] == 5
    assert result["upstream_response"]["results"][0]["Mark"] == "EXAMPLE"
    assert "DEPOSANT" not in result["upstream_response"]["results"][0]


def test_inpi_rejects_invalid_limit_query_and_missing_credentials_before_network(monkeypatch):
    monkeypatch.delenv("INPI_API_USERNAME", raising=False)
    monkeypatch.delenv("INPI_API_PASSWORD", raising=False)
    monkeypatch.setattr(inpi_trademark, "_build_session", lambda: pytest.fail("must not start a session"))
    with pytest.raises(inpi_trademark.ProviderError, match="limit must be 1-200"):
        inpi_trademark.search("inpi:search:Example", 201)
    with pytest.raises(inpi_trademark.ProviderError, match="reserved INPI query syntax"):
        inpi_trademark.search("inpi:search:Example*")
    with pytest.raises(inpi_trademark.ProviderError, match="INPI_API_USERNAME"):
        inpi_trademark.search("inpi:search:Example", 5)


def test_runtime_routes_inpi_prefix_to_official_adapter(monkeypatch):
    from aoc import sector_runtime
    monkeypatch.setattr(inpi_trademark, "search", lambda query, limit: (
        "INPI test", "https://example.test", {"query": query, "limit": limit}
    ))
    provider, url, result = sector_runtime._remote("brand-trademark", "inpi:search:Example", 7)
    assert provider == "INPI test"
    assert url == "https://example.test"
    assert result == {"query": "inpi:search:Example", "limit": 7}


def test_inpi_requires_a_public_forwarded_for_ip_before_network(monkeypatch):
    monkeypatch.setenv("INPI_API_USERNAME", "test-user")
    monkeypatch.setenv("INPI_API_PASSWORD", "test-password")
    monkeypatch.delenv("INPI_X_FORWARDED_FOR", raising=False)
    monkeypatch.setattr(inpi_trademark, "_build_session", lambda: pytest.fail("must not start a session"))
    with pytest.raises(inpi_trademark.ProviderError, match="INPI_X_FORWARDED_FOR"):
        inpi_trademark.search("inpi:search:Example", 5)
    monkeypatch.setenv("INPI_X_FORWARDED_FOR", "192.168.1.20")
    with pytest.raises(inpi_trademark.ProviderError, match="globally routable"):
        inpi_trademark.search("inpi:search:Example", 5)
