"""Vollständige UN-Kernverträge und Zusatzprotokolle aus `lawchat-oss/open-treaties`
beziehen (strukturierte JSON-Quelle mit offiziellen Vertragstexten).

Ergänzt die sechs bereits vorhandenen Verträge (CRPD, CRC, UDHR, UN-Charta,
ICCPR, ICESCR) um die übrigen Kerninstrumente des UN-Menschenrechtssystems:

- CAT      — Übereinkommen gegen Folter
- CEDAW    — Übereinkommen zur Beseitigung jeder Form von Diskriminierung der Frau
- ICERD    — Internationales Übereinkommen zur Beseitigung jeder Form von Rassendiskriminierung
- ICCPR-OP1/OP2 — Fakultativprotokolle zum Zivilpakt
- OP-ICESCR — Fakultativprotokoll zum Sozialpakt
- Refugee  — Genfer Flüchtlingskonvention
- Genocide — Völkermordkonvention
- Rome Statute — Römisches Statut des Internationalen Strafgerichtshofs

Erzeugt `corpus/un_expanded_json/<slug>.json` + `corpus/un_expanded_manifest.json`.
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from corpus.fetch_legal_corpus import BASE_DIR

RAW_DIR = os.path.join(BASE_DIR, "raw", "un_expanded")
JSON_DIR = os.path.join(BASE_DIR, "un_expanded_json")
MANIFEST_PATH = os.path.join(BASE_DIR, "un_expanded_manifest.json")

_BASE_URL = "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data"

# (file slug, instrument_id, abbreviation, title_de, title_en)
UN_SOURCES: List[Dict[str, str]] = [
    {"file": "cat", "instrument_id": "CAT", "abbreviation": "CAT",
     "title_de": "Übereinkommen gegen Folter und andere grausame, unmenschliche oder erniedrigende Behandlung oder Strafe",
     "title_en": "Convention against Torture"},
    {"file": "cedaw", "instrument_id": "CEDAW", "abbreviation": "CEDAW",
     "title_de": "Übereinkommen zur Beseitigung jeder Form von Diskriminierung der Frau",
     "title_en": "Convention on the Elimination of All Forms of Discrimination against Women"},
    {"file": "icerd", "instrument_id": "ICERD", "abbreviation": "ICERD",
     "title_de": "Internationales Übereinkommen zur Beseitigung jeder Form von Rassendiskriminierung",
     "title_en": "International Convention on the Elimination of All Forms of Racial Discrimination"},
    {"file": "iccpr-op1", "instrument_id": "ICCPR_OP1", "abbreviation": "IPbpR-OP1",
     "title_de": "Erstes Fakultativprotokoll zum Internationalen Pakt über bürgerliche und politische Rechte",
     "title_en": "First Optional Protocol to the ICCPR"},
    {"file": "iccpr-op2", "instrument_id": "ICCPR_OP2", "abbreviation": "IPbpR-OP2",
     "title_de": "Zweites Fakultativprotokoll zum Internationalen Pakt über bürgerliche und politische Rechte (Abschaffung der Todesstrafe)",
     "title_en": "Second Optional Protocol to the ICCPR"},
    {"file": "op-icescr", "instrument_id": "OP_ICESCR", "abbreviation": "IPwskR-OP",
     "title_de": "Fakultativprotokoll zum Internationalen Pakt über wirtschaftliche, soziale und kulturelle Rechte",
     "title_en": "Optional Protocol to the ICESCR"},
    {"file": "refugee", "instrument_id": "REFUGEE_CONV", "abbreviation": "GFK",
     "title_de": "Abkommen über die Rechtsstellung der Flüchtlinge (Genfer Flüchtlingskonvention)",
     "title_en": "Convention relating to the Status of Refugees"},
    {"file": "genocide", "instrument_id": "GENOCIDE_CONV", "abbreviation": "Völkermord-Konv",
     "title_de": "Konvention über die Verhütung und Bestrafung des Völkermordes",
     "title_en": "Convention on the Prevention and Punishment of the Crime of Genocide"},
    {"file": "rome-statute", "instrument_id": "ROME_STATUTE", "abbreviation": "IStGH-Statut",
     "title_de": "Römisches Statut des Internationalen Strafgerichtshofs",
     "title_en": "Rome Statute of the International Criminal Court"},
]

_ZH_DIGITS = {
    "零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}
_ZH_UNITS = {"十": 10, "百": 100, "千": 1000}


def _to_arabic(raw: str) -> str:
    """Convert a Chinese numeral (`二十一`) to its Arabic form (`21`).

    Anything already numeric, or not parseable, is returned unchanged: the
    converter never guesses an ordinal it cannot read.
    """
    if not raw or raw.isdigit():
        return raw
    if not any(ch in _ZH_DIGITS or ch in _ZH_UNITS for ch in raw):
        return raw

    total = 0
    current = 0
    for ch in raw:
        if ch in _ZH_DIGITS:
            current = _ZH_DIGITS[ch]
        elif ch in _ZH_UNITS:
            total += (current or 1) * _ZH_UNITS[ch]
            current = 0
        else:
            return raw
    return str(total + current)


def _fetch_json(url: str, timeout: int = 40, attempts: int = 3) -> bytes:
    last: Optional[Exception] = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "code-as-law-un-corpus/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - network failures are expected and retried
            last = exc
            if attempt + 1 < attempts:
                continue
            raise RuntimeError(f"Unable to fetch {url}: {exc}") from exc
    raise RuntimeError(f"Unable to fetch {url}: {last}")


def _normalize_article(
    entry: Dict[str, Any],
    prefix: str = "ART",
    spec_language: str = "en",
) -> Dict[str, Any]:
    """Map an open-treaties article object onto the corpus article schema.

    `open-treaties` ships the official English (and Chinese) text of each treaty;
    German translations exist only for the six instruments fetched by
    `fetch_legal_corpus.py`. Language is therefore tracked per instrument.

    The source numbers its articles with Chinese numerals (`一`, `二十一`). Those
    are converted to Arabic numerals, otherwise no citation could ever resolve.
    """
    number = _to_arabic(str(entry.get("article_number") or entry.get("number") or entry.get("article") or "").strip())
    paragraphs = entry.get("paragraphs") or []
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    text = (
        entry.get("text_de")
        or entry.get("content_en")
        or entry.get("text")
        or entry.get("content")
        or ""
    )
    if not paragraphs and text:
        paragraphs = [line for line in str(text).split("\n") if line.strip()]
    title = entry.get("title_de") or entry.get("title_en") or entry.get("title") or ""
    # The field name must not lie about the language. `open-treaties` supplies
    # English text only; writing it into `text_de` made every downstream reader
    # (`export_corpus_dsls`, `export_all_to_lex`, `filing_audit`) treat English as
    # the German authoritative wording. The article keeps `text` as the neutral
    # body and states its language explicitly.
    language = spec_language
    body = "\n".join(str(p) for p in paragraphs if str(p).strip())
    record: Dict[str, Any] = {
        "id": f"{prefix}_Art_{number}" if number else f"{prefix}_Art_{hashlib.sha256(str(text).encode()).hexdigest()[:8]}",
        "label": f"Artikel {number}" if number else "Artikel",
        "article_number": number,
        "title_de": str(title) if language == "de" else "",
        "title_en": str(title) if language != "de" else "",
        "language": language,
        "paragraphs": [str(p) for p in paragraphs if str(p).strip()],
        "text": body,
    }
    if language == "de":
        record["text_de"] = body
    else:
        record["text_en"] = body
    return record


def fetch_treaty(spec: Dict[str, str]) -> Dict[str, Any]:
    """Download and normalize one UN treaty into the corpus article schema."""
    os.makedirs(RAW_DIR, exist_ok=True)
    raw_path = os.path.join(RAW_DIR, f"{spec['file']}.json")
    data = _fetch_json(f"{_BASE_URL}/{spec['file']}.json")
    with open(raw_path, "wb") as fh:
        fh.write(data)

    payload = json.loads(data.decode("utf-8"))
    raw_articles = payload.get("articles") or payload.get("provisions") or []

    articles: List[Dict[str, Any]] = []
    seen: set = set()
    for entry in raw_articles:
        if not isinstance(entry, dict):
            continue
        art = _normalize_article(
            entry,
            prefix=spec["instrument_id"],
            spec_language=spec.get("language", "en"),
        )
        if art["id"] in seen or not art.get("text"):
            continue
        seen.add(art["id"])
        articles.append(art)

    if not articles:
        raise RuntimeError(f"No articles normalized for {spec['file']}")

    return {
        "instrument_id": spec["instrument_id"],
        "abbreviation": spec["abbreviation"],
        "title_de": spec["title_de"],
        "title_en": spec["title_en"],
        "jurisdiction": "UN",
        "language": "en",
        "norm_rank": "un_treaty",
        "source": {
            "url": f"{_BASE_URL}/{spec['file']}.json",
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "raw_file": os.path.relpath(raw_path, BASE_DIR),
            "raw_sha256": hashlib.sha256(data).hexdigest(),
            "raw_bytes": len(data),
            "provider": "lawchat-oss/open-treaties",
        },
        "total_articles": len(articles),
        "articles": articles,
    }


def main() -> Dict[str, Any]:
    """Fetch all configured UN instruments, write JSON + manifest, return the manifest."""
    os.makedirs(JSON_DIR, exist_ok=True)
    entries: Dict[str, Any] = {}

    for spec in UN_SOURCES:
        doc = fetch_treaty(spec)
        json_path = os.path.join(JSON_DIR, f"{spec['file']}.json")
        payload = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
        with open(json_path, "wb") as fh:
            fh.write(payload)
        entries[spec["file"]] = {
            "instrument_id": doc["instrument_id"],
            "abbreviation": doc["abbreviation"],
            "title_de": doc["title_de"],
            "path": os.path.relpath(json_path, BASE_DIR),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "total_articles": doc["total_articles"],
            "source": doc["source"],
        }

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": "lawchat-oss/open-treaties (GitHub, open treaty texts)",
        "total_instruments": len(entries),
        "total_articles": sum(e["total_articles"] for e in entries.values()),
        "normalized_json": entries,
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


if __name__ == "__main__":
    result = main()
    print(
        json.dumps(
            {
                "total_instruments": result["total_instruments"],
                "total_articles": result["total_articles"],
                "instruments": {s: e["total_articles"] for s, e in result["normalized_json"].items()},
            },
            indent=2,
            ensure_ascii=False,
        )
    )
