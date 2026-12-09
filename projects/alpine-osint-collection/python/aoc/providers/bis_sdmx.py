"""Bounded reader for public BIS SDMX aggregate banking statistics."""
from __future__ import annotations

import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://stats.bis.org/api/v2"
DOCS = "https://stats.bis.org/api-doc/v2/"
UA = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 20
MAX_LIMIT = 50
FLOWS = {"WS_LBS_D_PUB", "WS_CBS_PUB"}


class ProviderError(RuntimeError):
    """Invalid query or unavailable upstream response."""


def _fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.sdmx.data+XML;version=2.1.0, application/vnd.sdmx.structure+XML;version=2.1.0"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        raise ProviderError(f"BIS SDMX API returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ProviderError("BIS SDMX API is unreachable or timed out") from None
    if len(raw) > MAX_BYTES:
        raise ProviderError("BIS SDMX response exceeds the 5 MiB safety limit")
    return raw


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def _text(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def _parse_structure(raw: bytes, flow: str) -> dict:
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise ProviderError("BIS SDMX returned invalid XML structure metadata") from None
    flows = []
    for item in root.iter():
        if _local(item.tag).lower() != "dataflow":
            continue
        identifier = item.attrib.get("id") or item.attrib.get("ID")
        name = ""
        for child in item.iter():
            if _local(child.tag).lower() == "name":
                name = _text(child)
                if name:
                    break
        if identifier or name:
            flows.append({"id": identifier, "name": name or None})
    if not flows:
        flows = [{"id": flow, "name": None}]
    return {
        "dataflow": flow,
        "agency": "BIS",
        "version": "latest stable (+)",
        "metadata": flows[:MAX_LIMIT],
        "documentation": DOCS,
        "note": "SDMX structural metadata only; it does not identify individual bank customers or accounts.",
    }


def _parse_data(raw: bytes, flow: str, limit: int) -> dict:
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise ProviderError("BIS SDMX returned invalid XML data") from None
    rows = []
    for series in root.iter():
        if _local(series.tag).lower() != "series":
            continue
        dimensions = {str(k): str(v) for k, v in series.attrib.items()}
        # Generic SDMX 2.1 messages encode series dimensions as child Value nodes.
        for child in series:
            if _local(child.tag).lower() == "serieskey":
                for value in child:
                    if _local(value.tag).lower() == "value":
                        dimension_id = value.attrib.get("id")
                        dimension_value = value.attrib.get("value")
                        if dimension_id and dimension_value is not None:
                            dimensions[dimension_id] = dimension_value
        for obs in series.iter():
            if _local(obs.tag).lower() != "obs":
                continue
            row = {"dimensions": dimensions}
            row.update({str(k): str(v) for k, v in obs.attrib.items()})
            for child in obs:
                key = _local(child.tag).lower()
                if key in {"obsdimension", "obsvalue", "attributes"}:
                    for attr, value in child.attrib.items():
                        row["time_period" if key == "obsdimension" else ("obs_value" if key == "obsvalue" else attr)] = value
            if len(row) > 1:
                rows.append(row)
            if len(rows) >= limit:
                break
        if len(rows) >= limit:
            break
    if not rows:
        for obs in root.iter():
            if _local(obs.tag).lower() != "obs":
                continue
            row = {str(k): str(v) for k, v in obs.attrib.items()}
            for child in obs:
                key = _local(child.tag).lower()
                if key in {"obsdimension", "obsvalue"}:
                    for attr, value in child.attrib.items():
                        row["time_period" if key == "obsdimension" else "obs_value"] = value
            if row:
                rows.append(row)
            if len(rows) >= limit:
                break
    return {
        "dataflow": flow,
        "agency": "BIS",
        "format": "SDMX 2.1 XML",
        "records": rows[:limit],
        "record_count": len(rows[:limit]),
        "scope": "Published aggregate international banking statistics only; no individual institution account, depositor, payment, or customer records.",
        "documentation": DOCS,
    }


def run(query: str, limit: int = 20) -> tuple[str, dict]:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_LIMIT:
        raise ProviderError("limit must be 1-50")
    parts = query.strip().split(":")
    if len(parts) == 2 and parts[0].lower() == "structure":
        action, flow = parts
        key = None
    elif len(parts) == 3 and parts[0].lower() == "data":
        action, flow, key = parts
    else:
        raise ProviderError("use bis:structure:FLOW or bis:data:FLOW:SDMX_KEY")
    flow = flow.strip().upper()
    if flow not in FLOWS:
        raise ProviderError("supported BIS dataflows: WS_LBS_D_PUB (locational banking) or WS_CBS_PUB (consolidated banking)")
    if action.lower() == "structure":
        url = f"{BASE}/structure/dataflow/BIS/{flow}/+"
        return "BIS Statistics SDMX API", _parse_structure(_fetch(url), flow)
    key = (key or "").strip()
    if not key or len(key) > 300 or not re.fullmatch(r"(?:\*|[A-Za-z0-9_-]+)(?:\.(?:\*|[A-Za-z0-9_-]+))*", key):
        raise ProviderError("SDMX key must be '*' or dot-separated dimension codes containing letters, digits, '_' or '-'")
    url = f"{BASE}/data/dataflow/BIS/{flow}/+/{urllib.parse.quote(key, safe='.*_-')}"
    url += "?" + urllib.parse.urlencode({"lastNObservations": str(limit)})
    return "BIS Statistics SDMX API", _parse_data(_fetch(url), flow, limit)


import urllib.error
