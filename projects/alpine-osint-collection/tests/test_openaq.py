import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "python"))
from aoc.providers import openaq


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


def measurement_payload():
    return {
        "meta": {"page": 2, "limit": 50, "found": 125},
        "results": [{
            "value": 12.4,
            "flagInfo": {"hasFlags": False},
            "parameter": {"id": 2, "name": "pm25", "units": "µg/m³", "displayName": "PM2.5"},
            "period": {
                "label": "raw",
                "interval": "01:00:00",
                "datetimeFrom": {"utc": "2026-01-01T00:00:00Z", "local": "2026-01-01T07:00:00+07:00"},
                "datetimeTo": {"utc": "2026-01-01T01:00:00Z", "local": "2026-01-01T08:00:00+07:00"},
            },
            "coordinates": None,
            "summary": None,
            "coverage": {
                "expectedCount": 1,
                "expectedInterval": "01:00:00",
                "observedCount": 1,
                "observedInterval": "01:00:00",
                "percentComplete": 100.0,
                "percentCoverage": 100.0,
                "datetimeFrom": {"utc": "2026-01-01T00:00:00Z", "local": "2026-01-01T07:00:00+07:00"},
                "datetimeTo": {"utc": "2026-01-01T01:00:00Z", "local": "2026-01-01T08:00:00+07:00"},
            },
        }],
    }


def test_measurements_calls_v3_endpoint_and_normalizes_response(monkeypatch):
    monkeypatch.setenv("OPENAQ_API_KEY", "test-key-not-a-real-credential")
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["key"] = request.get_header("X-api-key")
        captured["timeout"] = timeout
        return FakeResponse(measurement_payload())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    result = openaq.get_measurements(
        3917,
        datetime_from="2026-01-01",
        datetime_to="2026-01-31",
        limit=50,
        page=2,
    )

    parsed = urllib.parse.urlsplit(captured["url"])
    query = urllib.parse.parse_qs(parsed.query)
    assert parsed.path == "/v3/sensors/3917/measurements"
    assert query == {
        "datetime_from": ["2026-01-01"],
        "datetime_to": ["2026-01-31"],
        "limit": ["50"],
        "page": ["2"],
    }
    assert captured["key"] == "test-key-not-a-real-credential"
    assert captured["timeout"] == openaq.DEFAULT_TIMEOUT
    assert result["sensor_id"] == 3917
    assert result["meta"]["found"] == 125
    assert result["results"][0]["value"] == 12.4
    assert result["results"][0]["parameter"]["name"] == "pm25"
    assert result["results"][0]["period"]["datetime_from"]["utc"] == "2026-01-01T00:00:00Z"
    assert result["results"][0]["coverage"]["percent_complete"] == 100.0
    assert result["results"][0]["source_url"].endswith("/sensors/3917/measurements")


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"sensor_id": 0}, "positive integer"),
        ({"sensor_id": 1, "limit": 1001}, "between 1 and 1000"),
        ({"sensor_id": 1, "page": 0}, "at least 1"),
        ({"sensor_id": 1, "datetime_from": "not-a-date"}, "ISO date"),
        ({"sensor_id": 1, "datetime_from": "2026-02-01", "datetime_to": "2026-01-01"}, "earlier than"),
    ],
)
def test_measurements_reject_invalid_inputs_before_network(monkeypatch, kwargs, message):
    monkeypatch.setenv("OPENAQ_API_KEY", "test-key")
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: pytest.fail("invalid input must not make a network request"),
    )
    with pytest.raises(openaq.ProviderError, match=message):
        values = dict(kwargs)
        sensor_id = values.pop("sensor_id")
        openaq.get_measurements(sensor_id, **values)


def test_measurements_requires_key(monkeypatch):
    monkeypatch.delenv("OPENAQ_API_KEY", raising=False)
    with pytest.raises(openaq.ProviderError, match="OPENAQ_API_KEY"):
        openaq.get_measurements(3917)


def test_measurements_cli_dispatches_to_adapter(monkeypatch):
    from aoc import cli

    captured = {}
    monkeypatch.setattr(sys, "argv", [
        "osint", "provider", "openaq", "measurements", "3917",
        "--datetime-from", "2026-01-01",
        "--datetime-to", "2026-01-31",
        "--limit", "25",
    ])

    def fake_print_measurements(sensor_id, **kwargs):
        captured["sensor_id"] = sensor_id
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(openaq, "print_measurements", fake_print_measurements)
    assert cli.main() == 0
    assert captured == {
        "sensor_id": 3917,
        "datetime_from": "2026-01-01",
        "datetime_to": "2026-01-31",
        "limit": 25,
        "page": 1,
    }
