"""
Download and normalize the German statutory & EU AI Act reference sources needed
for societal AI governance scenarios and the separation-of-powers / Jugendamt audit:
  - SGB VIII (Kinder- und Jugendhilfe, §§ 1, 8a, 36, 42, 50, 70 ff.)
  - FamFG (Familienverfahrensgesetz, §§ 26, 64, 155, 158, 162 ff.)
  - BGB Buch 4 Familienrecht (§§ 1626, 1666, 1666a, 1684 ff.)
  - SGB IX (Rehabilitation & Teilhabe) & BGG (Behindertengleichstellungsgesetz)
  - EU AI Act machine-readable JSON schema & GOPAL coverage reference
"""

from __future__ import annotations

import json
import os
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from corpus.fetch_legal_corpus import BASE_DIR, download_file, extract_text, sha256_bytes


RAW_DIR = os.path.join(BASE_DIR, "raw")
STATUTORY_JSON_DIR = os.path.join(BASE_DIR, "statutory_json")
STATUTORY_MANIFEST_PATH = os.path.join(BASE_DIR, "statutory_manifest.json")

STATUTORY_SOURCES = {
    "sgb_8_xml_zip": "https://www.gesetze-im-internet.de/sgb_8/xml.zip",
    "sgb_8_bundestag_md": "https://raw.githubusercontent.com/bundestag/gesetze/master/s/sgb_8/index.md",
    "famfg_xml_zip": "https://www.gesetze-im-internet.de/famfg/xml.zip",
    "famfg_bundestag_md": "https://raw.githubusercontent.com/bundestag/gesetze/master/f/famfg/index.md",
    "bgb_xml_zip": "https://www.gesetze-im-internet.de/bgb/xml.zip",
    "sgb_9_xml_zip": "https://www.gesetze-im-internet.de/sgb_9_2018/xml.zip",
    "bgg_xml_zip": "https://www.gesetze-im-internet.de/bgg/xml.zip",
    "ao_xml_zip": "https://www.gesetze-im-internet.de/ao_1977/xml.zip",
    "eu_ai_act_schema_json": "https://raw.githubusercontent.com/organicmom/eu-ai-act-rego/main/schemas/ai-system.schema.json",
    "eu_ai_act_gopal_coverage": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/docs/coverage/eu-ai-act.md",
}


def parse_gii_paragraphs(
    zip_path: str,
    instrument_id: str,
    abbreviation: str,
    title_de: str,
    title_en: str,
    raw_meta: Dict[str, Any],
    book_start: Optional[str] = None,
    book_end: Optional[str] = None,
    ref_mirror: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Parse a German Federal Ministry of Justice (`gii-norm`) XML zip into normalized sections."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        xml_names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
        if not xml_names:
            raise ValueError(f"No XML payload inside {zip_path}")
        xml_bytes = zf.read(xml_names[0])

    root = ET.fromstring(xml_bytes)
    builddate = root.attrib.get("builddate", "")
    articles: List[Dict[str, Any]] = []
    current_section = ""
    in_target_book = book_start is None

    for norm in root.findall(".//norm"):
        if not builddate and norm.attrib.get("builddate"):
            builddate = norm.attrib["builddate"]
        meta = norm.find("metadaten")
        if meta is None:
            continue

        glied = meta.find("gliederungseinheit")
        if glied is not None:
            bez = extract_text(glied.find("gliederungsbez"))
            gtit = extract_text(glied.find("gliederungstitel"))
            if book_start and bez == book_start:
                in_target_book = True
            elif book_end and bez == book_end:
                in_target_book = False
            if bez or gtit:
                current_section = f"{bez} {gtit}".strip()

        enbez = extract_text(meta.find("enbez"))
        if not enbez.startswith("§") or not in_target_book:
            continue

        titel = extract_text(meta.find("titel"))
        content = norm.find("./textdaten/text/Content")
        paras = [extract_text(p) for p in content.findall("P")] if content is not None else []
        paras = [p for p in paras if p]

        sec_num = enbez.lstrip("§").strip()
        clean_num = "".join(c if c.isalnum() else "_" for c in sec_num).strip("_")
        articles.append(
            {
                "id": f"{instrument_id}_Sec_{clean_num}",
                "label": enbez,
                "article_number": sec_num,
                "section": current_section,
                "title_de": titel or enbez,
                "paragraphs": paras,
                "text_de": "\n".join(paras),
            }
        )

    out: Dict[str, Any] = {
        "instrument_id": instrument_id,
        "abbreviation": abbreviation,
        "title_de": title_de,
        "title_en": title_en,
        "jurisdiction": "DE",
        "language": "de",
        "norm_rank": "federal_statute",
        "builddate": builddate,
        "source": raw_meta,
        "total_articles": len(articles),
        "articles": articles,
    }
    if ref_mirror is not None:
        out["reference_mirror"] = ref_mirror
    return out


def main() -> Dict[str, Any]:
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(STATUTORY_JSON_DIR, exist_ok=True)

    raw_paths = {
        "sgb_8_xml_zip": os.path.join(RAW_DIR, "sgb_8_xml.zip"),
        "sgb_8_bundestag_md": os.path.join(RAW_DIR, "sgb_8_bundestag.md"),
        "famfg_xml_zip": os.path.join(RAW_DIR, "famfg_xml.zip"),
        "famfg_bundestag_md": os.path.join(RAW_DIR, "famfg_bundestag.md"),
        "bgb_xml_zip": os.path.join(RAW_DIR, "bgb_xml.zip"),
        "sgb_9_xml_zip": os.path.join(RAW_DIR, "sgb_9_xml.zip"),
        "bgg_xml_zip": os.path.join(RAW_DIR, "bgg_xml.zip"),
        "ao_xml_zip": os.path.join(RAW_DIR, "ao_xml.zip"),
        "eu_ai_act_schema_json": os.path.join(RAW_DIR, "eu_ai_act_schema.json"),
        "eu_ai_act_gopal_coverage": os.path.join(RAW_DIR, "eu_ai_act_gopal_coverage.md"),
    }

    raw_meta: Dict[str, Any] = {}
    for key, url in STATUTORY_SOURCES.items():
        raw_meta[key] = download_file(url, raw_paths[key])

    outputs: Dict[str, Dict[str, Any]] = {
        "sgb_8": parse_gii_paragraphs(
            raw_paths["sgb_8_xml_zip"],
            "SGB_VIII",
            "SGB VIII",
            "Sozialgesetzbuch (SGB) Achtes Buch - Kinder- und Jugendhilfe",
            "German Social Code Book VIII - Child and Youth Welfare",
            raw_meta["sgb_8_xml_zip"],
            ref_mirror=raw_meta["sgb_8_bundestag_md"],
        ),
        "famfg": parse_gii_paragraphs(
            raw_paths["famfg_xml_zip"],
            "FAMFG",
            "FamFG",
            "Gesetz über das Verfahren in Familiensachen und in den Angelegenheiten der freiwilligen Gerichtsbarkeit",
            "Act on Proceedings in Family Matters and in Matters of Non-contentious Jurisdiction",
            raw_meta["famfg_xml_zip"],
            ref_mirror=raw_meta["famfg_bundestag_md"],
        ),
        "bgb_fam": parse_gii_paragraphs(
            raw_paths["bgb_xml_zip"],
            "BGB_FAM",
            "BGB Buch 4",
            "Bürgerliches Gesetzbuch - Buch 4 Familienrecht",
            "German Civil Code - Book 4 Family Law",
            raw_meta["bgb_xml_zip"],
            book_start="Buch 4",
            book_end="Buch 5",
        ),
        "sgb_9": parse_gii_paragraphs(
            raw_paths["sgb_9_xml_zip"],
            "SGB_IX",
            "SGB IX",
            "Sozialgesetzbuch (SGB) Neuntes Buch - Rehabilitation und Teilhabe von Menschen mit Behinderungen",
            "German Social Code Book IX - Rehabilitation and Participation of Persons with Disabilities",
            raw_meta["sgb_9_xml_zip"],
        ),
        "bgg": parse_gii_paragraphs(
            raw_paths["bgg_xml_zip"],
            "BGG",
            "BGG",
            "Gesetz zur Gleichstellung von Menschen mit Behinderungen",
            "German Act on Equal Opportunities for Persons with Disabilities",
            raw_meta["bgg_xml_zip"],
        ),
        "ao": parse_gii_paragraphs(
            raw_paths["ao_xml_zip"],
            "AO",
            "AO",
            "Abgabenordnung",
            "German Fiscal Code",
            raw_meta["ao_xml_zip"],
        ),
    }

    norm_manifest: Dict[str, Any] = {}
    for slug, payload in outputs.items():
        out_path = os.path.join(STATUTORY_JSON_DIR, f"{slug}.json")
        encoded = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        with open(out_path, "wb") as fh:
            fh.write(encoded)
        norm_manifest[slug] = {
            "path": os.path.relpath(out_path, BASE_DIR),
            "instrument_id": payload["instrument_id"],
            "abbreviation": payload["abbreviation"],
            "total_articles": payload["total_articles"],
            "sha256": sha256_bytes(encoded),
        }

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_sources": raw_meta,
        "normalized_json": norm_manifest,
        "total_sections_all_statutes": sum(p["total_articles"] for p in outputs.values()),
    }
    with open(STATUTORY_MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    return manifest


if __name__ == "__main__":
    m = main()
    print(f"Normalized 5 German statutes ({m['total_sections_all_statutes']} sections):")
    for slug, info in m["normalized_json"].items():
        print(f"  {slug:10s} | {info['abbreviation']:12s} | sections={info['total_articles']:4d} | sha256={info['sha256'][:12]}...")
