"""EGMR-Rechtsprechung (HUDOC) zu Datenschutz (Art. 8 EMRK) und sozialen
Leistungen (Art. 6, 8, 14 EMRK, Art. 1 ZP 1) beziehen und normalisieren.

Quelle: offizielle HUDOC-API des Europäischen Gerichtshofs für Menschenrechte
(`hudoc.echr.coe.int`) — Such-API für Metadaten, Konvertierungs-Endpunkt für
Volltexte. Kein Umgehen von Schutzmaßnahmen; nur die öffentliche Suchoberfläche.

Erzeugt `corpus/echr_json/<slug>.json` + `corpus/echr_manifest.json`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional

from corpus.fetch_legal_corpus import BASE_DIR

RAW_DIR = os.path.join(BASE_DIR, "raw", "echr")
JSON_DIR = os.path.join(BASE_DIR, "echr_json")
MANIFEST_PATH = os.path.join(BASE_DIR, "echr_manifest.json")

_UA = {
    "User-Agent": "code-as-law-echr-corpus/1.0 (research; official HUDOC API)",
    "Accept": "application/json,text/html;q=0.9",
}
_SEARCH_URL = "https://hudoc.echr.coe.int/app/query/results"
_BODY_URL = "https://hudoc.echr.coe.int/app/conversion/docx/html/body"

# Two thematic buckets: data protection / surveillance (Art. 8) and social security.
ECHER_TOPICS: List[Dict[str, str]] = [
    {
        "slug": "echr_art8_datenschutz",
        "bucket": "EGMR_ART8_DATENSCHUTZ",
        "title": "EGMR — Art. 8 EMRK: Datenschutz, Überwachung, Sozialdaten",
        "abbreviation": "EGMR Art. 8",
        # Klass, S. & Marper, Breyer, Big Brother Watch, Centrum för Rättvisa,
        # M.S. v. Sweden, L.H. v. Latvia, Vukota-Bojić, Szabó and Vissy, Trabajo Rueda
        "appnos": [
            "51346/99", "30562/04", "50001/12", "58170/13", "35252/08",
            "20837/92", "62120/13", "61838/10", "37138/14", "32600/08",
        ],
    },
    {
        "slug": "echr_art14_sozialrecht",
        "bucket": "EGMR_ART14_SOZIALRECHT",
        "title": "EGMR — Art. 6/8/14 EMRK & Art. 1 ZP 1: soziale Leistungen",
        "abbreviation": "EGMR Sozialrecht",
        # Stec, Koufaki, Béláné Nagy, Di Trizio, Gaygusuz, Koua Poirrez,
        # Andrejeva, Grudić, Schuitemaker
        "appnos": [
            "65731/01", "74258/01", "53080/13", "7186/06", "17371/90",
            "35726/97", "55707/00", "31925/96", "15906/08",
        ],
    },
]

_WS_RE = re.compile(r"[ \t\u00a0]+")


class _TextExtractor(HTMLParser):
    """Linear-time HTML→lines extractor (no regex backtracking)."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: List[str] = []
        self._buf: List[str] = []
        self._skip = 0

    def _flush(self) -> None:
        text = _WS_RE.sub(" ", "".join(self._buf)).strip()
        if text:
            self.lines.append(text)
        self._buf = []

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "td"):
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "tr", "td"):
            self._flush()

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self._buf.append(data)


def _fetch(url: str, timeout: int = 45, attempts: int = 3) -> bytes:
    last: Optional[Exception] = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers=_UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - network failures are expected and retried
            last = exc
            if attempt + 1 < attempts:
                continue
            raise RuntimeError(f"Unable to fetch {url}: {exc}") from exc
    raise RuntimeError(f"Unable to fetch {url}: {last}")


def search_items(appnos: List[str]) -> List[Dict[str, Any]]:
    """Query HUDOC metadata for the given application numbers (judgments only)."""
    clauses = " OR ".join(f'appno:"{a}"' for a in appnos)
    query = f"contentsitename:ECHR AND (NOT (doctype=PR OR doctype=HFCOMOLD OR doctype=HECOMOLD)) AND ({clauses})"
    params = {
        "query": query,
        "select": "itemid,docname,appno,judgementdate,article,doctypebranch,conclusion,importance,originatingbody",
        "sort": "",
        "start": "0",
        "length": "100",
    }
    url = f"{_SEARCH_URL}?{urllib.parse.urlencode(params)}"
    payload = json.loads(_fetch(url).decode("utf-8", errors="replace"))
    results = payload.get("results") or []
    out: List[Dict[str, Any]] = []
    for entry in results:
        cols = entry.get("columns") or {}
        if not cols.get("itemid"):
            continue
        out.append(
            {
                "itemid": cols.get("itemid", ""),
                "docname": cols.get("docname", ""),
                "appno": cols.get("appno", ""),
                "judgementdate": cols.get("judgementdate", ""),
                "article": cols.get("article", ""),
                "doc_type": cols.get("doctypebranch", ""),
                "conclusion": cols.get("conclusion", ""),
                "importance": cols.get("importance", ""),
                "chamber": cols.get("originatingbody", ""),
            }
        )
    return out


def fetch_body(itemid: str) -> str:
    """Fetch the HTML body of one HUDOC document and linearize it to plain text."""
    url = f"{_BODY_URL}?{urllib.parse.urlencode({'library': 'ECHR', 'id': itemid})}"
    html_text = _fetch(url).decode("utf-8", errors="replace")
    parser = _TextExtractor()
    parser.feed(html_text)
    return "\n".join(parser.lines)


def _normalize_date(raw: str) -> str:
    """Convert HUDOC `DD/MM/YYYY 00:00:00` to ISO `YYYY-MM-DD`; pass through ISO."""
    text = (raw or "").strip()
    if not text:
        return ""
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", text)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
    return f"{m_iso.group(1)}-{m_iso.group(2)}-{m_iso.group(3)}" if m_iso else text


_TRANSLATION_MARKERS = (
    "traduction", "translation", ", traduction", "übersetzung", "cumhuriyeti",
    "[german translation]", "[french translation]", "[russian translation]",
    "[turkish translation]", "[italian translation]", "[spanish translation]",
)


def _prefer_original(case: Dict[str, Any]) -> bool:
    """Keep English/French originals; drop machine/secondary translations."""
    title = (case.get("title") or "").lower()
    return not any(marker in title for marker in _TRANSLATION_MARKERS)


def build_bucket(topic: Dict[str, str]) -> Dict[str, Any]:
    """Collect metadata + full text for one thematic ECHR bucket."""
    os.makedirs(RAW_DIR, exist_ok=True)
    items = search_items(topic["appnos"])
    if not items:
        raise RuntimeError(f"No HUDOC results for {topic['slug']}")

    cases: List[Dict[str, Any]] = []
    for item in items:
        date_iso = _normalize_date(item["judgementdate"])
        try:
            body = fetch_body(item["itemid"])
        except Exception:  # noqa: BLE001 - one unavailable document must not abort the bucket
            body = ""
        raw_path = os.path.join(RAW_DIR, f"{topic['slug']}_{item['itemid']}.txt")
        with open(raw_path, "w", encoding="utf-8") as fh:
            fh.write(body)
        cases.append(
            {
                "id": f"EGMR_{item['itemid']}",
                "court": "EGMR",
                "court_slug": "egmr",
                "file_number": item["appno"],
                "decision_date": date_iso,
                "title": item["docname"],
                "cited_norms": [a for a in str(item["article"]).split(";") if a],
                "doc_type": item["doc_type"],
                "conclusion": item["conclusion"],
                "importance": item["importance"],
                "chamber": item["chamber"],
                "hudoc_itemid": item["itemid"],
                "hudoc_url": f"https://hudoc.echr.coe.int/eng?i={item['itemid']}",
                "full_text": body,
                "text_chars": len(body),
            }
        )

    # One document per application: keep the version with the most text (the original,
    # not a translation) so norm/ratio counts are not double-counted.
    best: Dict[str, Dict[str, Any]] = {}
    for case in cases:
        if not _prefer_original(case):
            continue
        key = case["file_number"] or case["id"]
        current = best.get(key)
        if current is None or case["text_chars"] > current["text_chars"]:
            best[key] = case
    cases = sorted(best.values(), key=lambda c: (c["decision_date"], c["file_number"]))

    return {
        "instrument_id": topic["bucket"],
        "abbreviation": topic["abbreviation"],
        "title_de": topic["title"],
        "title_en": topic["title"],
        "bucket": topic["bucket"],
        "jurisdiction": "COE",
        "language": "en",
        "norm_rank": "international_court",
        "total_cases": len(cases),
        "cases": cases,
    }


def main() -> Dict[str, Any]:
    """Fetch all configured ECHR buckets, write JSON + manifest."""
    os.makedirs(JSON_DIR, exist_ok=True)
    entries: Dict[str, Any] = {}

    for topic in ECHER_TOPICS:
        bucket = build_bucket(topic)
        json_path = os.path.join(JSON_DIR, f"{topic['slug']}.json")
        payload = json.dumps(bucket, indent=2, ensure_ascii=False).encode("utf-8")
        with open(json_path, "wb") as fh:
            fh.write(payload)
        entries[topic["slug"]] = {
            "bucket": bucket["bucket"],
            "abbreviation": bucket["abbreviation"],
            "title_de": bucket["title_de"],
            "path": os.path.relpath(json_path, BASE_DIR),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "total_cases": bucket["total_cases"],
            "with_full_text": sum(1 for c in bucket["cases"] if c["text_chars"] > 500),
            "source": "https://hudoc.echr.coe.int (official HUDOC query + body API)",
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": "European Court of Human Rights — HUDOC",
        "total_buckets": len(entries),
        "total_cases": sum(e["total_cases"] for e in entries.values()),
        "normalized_caselaw_json": entries,
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


if __name__ == "__main__":
    result = main()
    print(
        json.dumps(
            {
                "total_buckets": result["total_buckets"],
                "total_cases": result["total_cases"],
                "buckets": {
                    s: {"cases": e["total_cases"], "fulltext": e["with_full_text"]}
                    for s, e in result["normalized_caselaw_json"].items()
                },
            },
            indent=2,
            ensure_ascii=False,
        )
    )
