"""Fehlende Bundesgesetze ergänzen: StPO, RVG, GKG.

Der BVerfG-Normindex zitiert 2.604 distinkte Normen. Gemessen am 2025-09-Korpus
hatten 934 davon keinen Volltext im Haus — 11,1 % aller Zitatstellen zeigten ins
Leere. Drei Gesetze erklären den größten Teil davon:

    StPO   2.158 Zitatstellen / 339 zitierte Normen
    RVG      566 Zitatstellen /  25 zitierte Normen
    GKG       66 Zitatstellen /  33 zitierte Normen

Warum ein eigenes Modul und keine Erweiterung von `fetch_de_social_privacy`:
jener Fetcher schreibt sein Manifest vollständig neu. Ein Nachtrag dort würde die
16 bestehenden Instrumente erneut herunterladen und ihre Digests neu datieren —
eine Änderung ohne inhaltlichen Grund. Dieses Modul lädt nur die fehlenden drei
und schreibt ein separates Manifest, das der Loader zusätzlich liest.

Kein BGB: Buch 4 (Familienrecht, §§ 1297–1888) liegt bereits als `bgb_fam` vor.
Ein volles BGB würde diese 491 Paragraphen ein zweites Mal in den Korpus legen —
genau die Redundanz, die dieser Auftrag beseitigen soll. Die verbleibenden
BGB-Lücken (§§ 1–1296, 1889–2385) sind überwiegend Schuld-, Sachen- und
Erbrecht und für die verfassungsrechtliche Frage nachrangig.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from corpus.fetch_legal_corpus import BASE_DIR, download_file
from corpus.fetch_statutory_sources import parse_gii_paragraphs

RAW_DIR = os.path.join(BASE_DIR, "raw", "supplemental")
JSON_DIR = os.path.join(BASE_DIR, "supplemental_json")
MANIFEST_PATH = os.path.join(BASE_DIR, "supplemental_manifest.json")

_URL_TEMPLATE = "https://www.gesetze-im-internet.de/{slug}/xml.zip"

# (slug, instrument_id, abbreviation, title_de, title_en, norm_rank)
# Alle Slugs wurden per HTTP-HEAD gegen `<slug>/xml.zip` verifiziert (HTTP 200,
# application/zip). `gkg` liefert 404, der amtliche Slug lautet `gkg_2004`.
SUPPLEMENTAL_SOURCES: List[Dict[str, str]] = [
    {
        "slug": "stpo", "instrument_id": "STPO", "abbreviation": "StPO",
        "title_de": "Strafprozessordnung",
        "title_en": "Code of Criminal Procedure",
        "norm_rank": "FEDERAL_STATUTORY_LAW",
    },
    {
        "slug": "rvg", "instrument_id": "RVG", "abbreviation": "RVG",
        "title_de": "Gesetz über die Vergütung der Rechtsanwältinnen und Rechtsanwälte",
        "title_en": "Lawyers' Compensation Act",
        "norm_rank": "FEDERAL_STATUTORY_LAW",
    },
    {
        "slug": "gkg_2004", "instrument_id": "GKG", "abbreviation": "GKG",
        "title_de": "Gerichtskostengesetz",
        "title_en": "Court Fees Act",
        "norm_rank": "FEDERAL_STATUTORY_LAW",
    },
]


def fetch_statute(spec: Dict[str, str]) -> Dict[str, Any]:
    """Download, hash and normalize one BMJ statute."""
    os.makedirs(RAW_DIR, exist_ok=True)
    raw_path = os.path.join(RAW_DIR, f"{spec['slug']}.xml.zip")
    raw_meta = download_file(_URL_TEMPLATE.format(slug=spec["slug"]), raw_path)

    doc = parse_gii_paragraphs(
        raw_path,
        instrument_id=spec["instrument_id"],
        abbreviation=spec["abbreviation"],
        title_de=spec["title_de"],
        title_en=spec["title_en"],
        raw_meta=raw_meta,
    )
    doc["norm_rank"] = spec["norm_rank"]
    doc["source"]["retrieved_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc["source"]["provider"] = (
        "Bundesministerium der Justiz — gesetze-im-internet.de (gii-norm XML)"
    )
    if not doc.get("articles"):
        raise RuntimeError(f"keine Paragraphen geparst für {spec['slug']}")
    return doc


def main() -> Dict[str, Any]:
    os.makedirs(JSON_DIR, exist_ok=True)
    entries: Dict[str, Any] = {}

    for spec in SUPPLEMENTAL_SOURCES:
        doc = fetch_statute(spec)
        json_path = os.path.join(JSON_DIR, f"{spec['slug']}.json")
        payload = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
        with open(json_path, "wb") as fh:
            fh.write(payload)
        entries[spec["slug"]] = {
            "instrument_id": doc["instrument_id"],
            "abbreviation": doc["abbreviation"],
            "title_de": doc["title_de"],
            "path": os.path.relpath(json_path, BASE_DIR),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "total_articles": doc["total_articles"],
            "source": {
                "url": doc["source"]["url"],
                "raw_sha256": doc["source"]["sha256"],
                "raw_bytes": doc["source"]["bytes"],
                "provider": doc["source"]["provider"],
            },
        }

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": "Bundesministerium der Justiz — gesetze-im-internet.de",
        "note": (
            "Ergänzung des Korpus um zitierte, aber fehlende Bundesgesetze. "
            "Separates Manifest, damit die bestehenden Digests unverändert bleiben."
        ),
        "total_instruments": len(entries),
        "total_articles": sum(e["total_articles"] for e in entries.values()),
        "normalized_json": entries,
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


if __name__ == "__main__":
    result = main()
    print(json.dumps(
        {
            "total_instruments": result["total_instruments"],
            "total_articles": result["total_articles"],
            "instruments": {
                s: e["total_articles"] for s, e in result["normalized_json"].items()
            },
        },
        indent=2,
        ensure_ascii=False,
    ))
