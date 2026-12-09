"""Bounded parser for the ECB's public supervised-entities XLSX list."""
from __future__ import annotations

import io
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

LANDING = "https://www.bankingsupervision.europa.eu/framework/supervised-banks/html/index.en.html"
UA = "Alpine-OSINT-Collection/0.8.0 (+https://github.com/Hanzet22/hg-alpine-packages)"
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT = 20
MAX_LIMIT = 50


class ProviderError(RuntimeError):
    """Invalid query or unavailable upstream response."""


def _fetch(url: str, accept: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        raise ProviderError(f"ECB supervised-entities source returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ProviderError("ECB supervised-entities source is unreachable or timed out") from None
    if len(raw) > MAX_BYTES:
        raise ProviderError("ECB response exceeds the 5 MiB safety limit")
    return raw


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _column_index(reference: str) -> int:
    letters = re.match(r"[A-Z]+", reference.upper())
    if not letters:
        return 0
    value = 0
    for char in letters.group(0):
        value = value * 26 + ord(char) - 64
    return value - 1


def _parse_xlsx(raw: bytes) -> list[dict]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = ["".join(node.itertext()) for node in root if _local(node.tag) == "si"]
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {item.attrib.get("Id"): item.attrib.get("Target", "") for item in rels}
        sheets = []
        for sheet in workbook.iter():
            if _local(sheet.tag) == "sheet":
                name = sheet.attrib.get("name", "Sheet")
                rel_id = next((v for k, v in sheet.attrib.items() if _local(k) == "id"), "")
                target = targets.get(rel_id, "")
                path = target.lstrip("/") if target.startswith("/") else "xl/" + target
                path = path.replace("xl/xl/", "xl/")
                if path in archive.namelist():
                    sheets.append((name, path))
        output = []
        for sheet_name, path in sheets:
            root = ET.fromstring(archive.read(path))
            matrix = []
            for row in root.iter():
                if _local(row.tag) != "row":
                    continue
                cells = {}
                for cell in row:
                    if _local(cell.tag) != "c":
                        continue
                    idx = _column_index(cell.attrib.get("r", ""))
                    value = ""
                    cell_type = cell.attrib.get("t")
                    for child in cell:
                        kind = _local(child.tag)
                        if kind == "v":
                            value = child.text or ""
                        elif kind == "is":
                            value = "".join(child.itertext())
                    if cell_type == "s" and value:
                        try:
                            value = shared[int(value)]
                        except (ValueError, IndexError):
                            value = ""
                    if value != "":
                        cells[idx] = value
                if cells:
                    matrix.append(cells)
            if not matrix:
                continue
            header_index = 0
            best_score = -1
            for index, row in enumerate(matrix[:20]):
                tokens = " ".join(str(v).lower() for v in row.values())
                score = sum(term in tokens for term in ("name", "lei", "country", "institution", "entity"))
                if score > best_score:
                    best_score, header_index = score, index
            headers = matrix[header_index]
            names = {idx: re.sub(r"\s+", " ", str(value)).strip()[:120] or f"column_{idx+1}" for idx, value in headers.items()}
            for row in matrix[header_index + 1:]:
                record = {names[idx]: str(value).strip() for idx, value in row.items() if idx in names and str(value).strip()}
                if record:
                    record["_sheet"] = sheet_name
                    output.append(record)
        archive.close()
        return output
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError):
        raise ProviderError("ECB XLSX workbook is invalid or uses an unsupported layout") from None


def run(query: str, limit: int = 20) -> tuple[str, str, dict]:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_LIMIT:
        raise ProviderError("limit must be 1-50")
    raw = query.strip()
    if raw.lower() == "ecb:list":
        term = ""
    elif raw.lower().startswith("ecb:search:"):
        term = raw.split(":", 2)[2].strip().casefold()
        if not term or len(term) > 120 or any(ord(ch) < 32 for ch in term):
            raise ProviderError("use ecb:search:TEXT with 1-120 printable characters")
    else:
        raise ProviderError("use ecb:list or ecb:search:TEXT")
    landing = _fetch(LANDING, "text/html")
    html = landing.decode("utf-8", "replace")
    links = re.findall(r"""href\s*=\s*["']([^"']+\.xlsx(?:\?[^"']*)?)["']""", html, re.I)
    if not links:
        raise ProviderError("ECB landing page did not expose a current XLSX download link")
    xlsx_url = urllib.parse.urljoin(LANDING, links[0])
    records = _parse_xlsx(_fetch(xlsx_url, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
    if term:
        records = [row for row in records if term in " ".join(str(value) for value in row.values()).casefold()]
    cut_off = re.search(r"cut-off date\s*([^<\r\n]+)", html, re.I)
    published = re.search(r"\b(\d{1,2} [A-Za-z]+ 20\d{2})\b", html)
    return "ECB List of Supervised Entities (official XLSX)", xlsx_url, {
        "landing_page": LANDING,
        "cut_off_date": cut_off.group(1).strip() if cut_off else None,
        "page_date": published.group(1) if published else None,
        "match_count": len(records),
        "records": records[:limit],
        "scope": "Public supervised institution and entity metadata only; the workbook is a periodically updated regulatory list, not a live account or customer database.",
        "note": "The official workbook may contain separate parts/sheets and the cut-off date is authoritative for interpreting supervision status. LEI/name matches are candidate links, not proof of identity.",
    }
