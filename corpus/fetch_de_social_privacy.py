"""Deutsche Sozial-, Datenschutz-, Informationsfreiheits- und Verfahrensgesetze
aus dem amtlichen BMJ-Angebot `gesetze-im-internet.de` beziehen und normalisieren.

Alle Slugs wurden zuvor per HTTP-HEAD gegen das amtliche XML-Archiv verifiziert
(`<slug>/xml.zip`, `application/zip`, HTTP 200).

Erzeugt `corpus/de_social_privacy_json/<slug>.json` + `corpus/de_social_privacy_manifest.json`
mit SHA-256-Digests über Roh- und Normalisierungsartefakte.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from corpus.fetch_legal_corpus import BASE_DIR, download_file
from corpus.fetch_statutory_sources import parse_gii_paragraphs

RAW_DIR = os.path.join(BASE_DIR, "raw", "de_social_privacy")
JSON_DIR = os.path.join(BASE_DIR, "de_social_privacy_json")
MANIFEST_PATH = os.path.join(BASE_DIR, "de_social_privacy_manifest.json")

# (slug, instrument_id, abbreviation, title_de, title_en)
DE_SOURCES: List[Dict[str, str]] = [
    {"slug": "bdsg_2018", "instrument_id": "BDSG", "abbreviation": "BDSG",
     "title_de": "Bundesdatenschutzgesetz", "title_en": "Federal Data Protection Act"},
    {"slug": "ttdsg", "instrument_id": "TDDDG", "abbreviation": "TDDDG",
     "title_de": "Telekommunikation-Digitale-Dienste-Datenschutz-Gesetz",
     "title_en": "Telecommunications Digital Services Data Protection Act"},
    {"slug": "ifg", "instrument_id": "IFG", "abbreviation": "IFG",
     "title_de": "Informationsfreiheitsgesetz", "title_en": "Freedom of Information Act"},
    {"slug": "vwvfg", "instrument_id": "VWVFG", "abbreviation": "VwVfG",
     "title_de": "Verwaltungsverfahrensgesetz", "title_en": "Administrative Procedure Act"},
    {"slug": "vwgo", "instrument_id": "VWGO", "abbreviation": "VwGO",
     "title_de": "Verwaltungsgerichtsordnung", "title_en": "Administrative Court Code"},
    {"slug": "sgg", "instrument_id": "SGG", "abbreviation": "SGG",
     "title_de": "Sozialgerichtsgesetz", "title_en": "Social Court Act"},
    {"slug": "sgb_2", "instrument_id": "SGB_II", "abbreviation": "SGB II",
     "title_de": "Sozialgesetzbuch Zweites Buch — Grundsicherung für Arbeitsuchende",
     "title_en": "Social Code Book II"},
    {"slug": "sgb_3", "instrument_id": "SGB_III", "abbreviation": "SGB III",
     "title_de": "Sozialgesetzbuch Drittes Buch — Arbeitsförderung", "title_en": "Social Code Book III"},
    {"slug": "sgb_4", "instrument_id": "SGB_IV", "abbreviation": "SGB IV",
     "title_de": "Sozialgesetzbuch Viertes Buch — Gemeinsame Vorschriften für die Sozialversicherung",
     "title_en": "Social Code Book IV"},
    {"slug": "sgb_5", "instrument_id": "SGB_V", "abbreviation": "SGB V",
     "title_de": "Sozialgesetzbuch Fünftes Buch — Gesetzliche Krankenversicherung",
     "title_en": "Social Code Book V"},
    {"slug": "sgb_6", "instrument_id": "SGB_VI", "abbreviation": "SGB VI",
     "title_de": "Sozialgesetzbuch Sechstes Buch — Gesetzliche Rentenversicherung",
     "title_en": "Social Code Book VI"},
    {"slug": "sgb_7", "instrument_id": "SGB_VII", "abbreviation": "SGB VII",
     "title_de": "Sozialgesetzbuch Siebtes Buch — Gesetzliche Unfallversicherung",
     "title_en": "Social Code Book VII"},
    {"slug": "sgb_10", "instrument_id": "SGB_X", "abbreviation": "SGB X",
     "title_de": "Sozialgesetzbuch Zehntes Buch — Sozialverwaltungsverfahren und Sozialdatenschutz",
     "title_en": "Social Code Book X"},
    {"slug": "sgb_11", "instrument_id": "SGB_XI", "abbreviation": "SGB XI",
     "title_de": "Sozialgesetzbuch Elftes Buch — Soziale Pflegeversicherung",
     "title_en": "Social Code Book XI"},
    {"slug": "sgb_12", "instrument_id": "SGB_XII", "abbreviation": "SGB XII",
     "title_de": "Sozialgesetzbuch Zwölftes Buch — Sozialhilfe", "title_en": "Social Code Book XII"},
    {"slug": "asylblg", "instrument_id": "ASYLBLG", "abbreviation": "AsylbLG",
     "title_de": "Asylbewerberleistungsgesetz", "title_en": "Asylum Seekers Benefits Act"},
]

_URL_TEMPLATE = "https://www.gesetze-im-internet.de/{slug}/xml.zip"


def fetch_statute(spec: Dict[str, str]) -> Dict[str, Any]:
    """Download, hash and normalize one BMJ statute into the corpus article schema."""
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
    doc["source"]["retrieved_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc["source"]["provider"] = "Bundesministerium der Justiz — gesetze-im-internet.de (gii-norm XML)"
    if not doc.get("articles"):
        raise RuntimeError(f"No paragraphs parsed for {spec['slug']}")
    return doc


def main() -> Dict[str, Any]:
    """Fetch all configured German statutes, write JSON + manifest, return the manifest."""
    os.makedirs(JSON_DIR, exist_ok=True)
    entries: Dict[str, Any] = {}

    for spec in DE_SOURCES:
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
