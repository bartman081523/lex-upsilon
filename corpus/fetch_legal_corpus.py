"""
Download and normalize official/established German & UN legal texts into
structured JSON with SHA-256 provenance for LEX-℧ (p2-stable).

Sources:
- Grundgesetz (GG): https://www.gesetze-im-internet.de/gg/xml.zip (official BMJ XML)
  + reference mirror https://raw.githubusercontent.com/bundestag/gesetze/master/g/gg/index.md
- UN Treaties (JSON): https://github.com/lawchat-oss/open-treaties
  (crpd, crc, udhr, un-charter, iccpr, icescr)
- AEMR / UDHR German (1996): https://github.com/wooorm/udhr (deu_1996.html)
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "raw")
JSON_DIR = os.path.join(BASE_DIR, "json")

SOURCES = {
    "gg_xml_zip": "https://www.gesetze-im-internet.de/gg/xml.zip",
    "gg_bundestag_md": "https://raw.githubusercontent.com/bundestag/gesetze/master/g/gg/index.md",
    "crpd": "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data/crpd.json",
    "crc": "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data/crc.json",
    "udhr": "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data/udhr.json",
    "udhr_deu_1996": "https://raw.githubusercontent.com/wooorm/udhr/main/declaration/deu_1996.html",
    "un-charter": "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data/un-charter.json",
    "iccpr": "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data/iccpr.json",
    "icescr": "https://raw.githubusercontent.com/lawchat-oss/open-treaties/main/data/icescr.json",
}

TREATY_META = {
    "crpd": ("UN-BRK", "Übereinkommen über die Rechte von Menschen mit Behinderungen", "CRPD"),
    "crc": ("UN-KRK", "Übereinkommen über die Rechte des Kindes", "CRC"),
    "udhr": ("AEMR", "Allgemeine Erklärung der Menschenrechte", "UDHR"),
    "un-charter": ("UN-Charta", "Charta der Vereinten Nationen", "UN_CHARTER"),
    "iccpr": ("IPbpR", "Internationaler Pakt über bürgerliche und politische Rechte", "ICCPR"),
    "icescr": ("IPwskR", "Internationaler Pakt über wirtschaftliche, soziale und kulturelle Rechte", "ICESCR"),
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download_file(url: str, dest_path: str) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "lex-upsilon-corpus-fetcher/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    with open(dest_path, "wb") as fh:
        fh.write(data)
    return {"url": url, "path": os.path.relpath(dest_path, BASE_DIR), "bytes": len(data), "sha256": sha256_bytes(data)}


def extract_text(el: Optional[ET.Element]) -> str:
    if el is None:
        return ""
    return " ".join("".join(el.itertext()).split())


def parse_gg_xml(zip_path: str, raw_meta: Dict[str, Any], bundestag_meta: Dict[str, Any]) -> Dict[str, Any]:
    with zipfile.ZipFile(zip_path, "r") as zf:
        xml_names = [n for n in zf.namelist() if n.endswith(".xml")]
        if not xml_names:
            raise ValueError("No XML file found in gg/xml.zip")
        xml_bytes = zf.read(xml_names[0])

    root = ET.fromstring(xml_bytes)
    builddate = root.attrib.get("builddate", "")
    preamble_paras: List[str] = []
    articles: List[Dict[str, Any]] = []
    current_section: Optional[str] = None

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
            if bez or gtit:
                current_section = f"{bez} {gtit}".strip()

        enbez = extract_text(meta.find("enbez"))
        titel = extract_text(meta.find("titel"))
        content = norm.find("./textdaten/text/Content")
        paras = [extract_text(p) for p in content.findall("P")] if content is not None else []
        paras = [p for p in paras if p]

        if enbez == "Präambel":
            preamble_paras = paras
            continue

        if enbez.startswith("(XXXX)"):
            # BMJ marks repealed articles by prefixing the number, e.g.
            # "(XXXX) Art 74a und 75" (Föderalismusreform I, BGBl. I S. 2034).
            # They carry no text; keeping them would add empty norms that no
            # citation can resolve. Articles repealed individually ("Art 49")
            # keep their "(weggefallen)" title and are indexed as empty.
            continue

        if enbez.startswith("Art ") or enbez.startswith("Art."):
            art_num = enbez.replace("Art ", "").replace("Art.", "").strip()
            articles.append(
                {
                    "id": f"GG_Art_{art_num.replace(' ', '_')}",
                    "label": enbez,
                    "article_number": art_num,
                    "section": current_section,
                    "title": titel or enbez,
                    "paragraphs": paras,
                    "text": "\n".join(paras),
                }
            )

    return {
        "instrument_id": "GG",
        "abbreviation": "GG",
        "title_de": "Grundgesetz für die Bundesrepublik Deutschland",
        "title_en": "Basic Law for the Federal Republic of Germany",
        "jurisdiction": "DE",
        "language": "de",
        "norm_rank": "constitutional",
        "builddate": builddate,
        "source": raw_meta,
        "reference_mirror": bundestag_meta,
        "total_articles": len(articles),
        "preamble": "\n".join(preamble_paras),
        "articles": articles,
    }


class UdhrGermanParser(HTMLParser):
    """Linear-time HTML parser for wooorm/udhr deu_1996.html."""

    def __init__(self) -> None:
        super().__init__()
        self.in_header = False
        self.in_article = False
        self.current_article_num: Optional[str] = None
        self.in_h2 = False
        self.in_p = False
        self._buf: List[str] = []
        self.preamble_paras: List[str] = []
        self.articles: Dict[str, Dict[str, Any]] = {}

    def handle_starttag(self, tag: str, attrs: List[tuple[str, Optional[str]]]) -> None:
        attr_map = dict(attrs)
        if tag == "header":
            self.in_header = True
        elif tag == "article" and "data-number" in attr_map:
            self.in_article = True
            self.current_article_num = attr_map["data-number"]
            if self.current_article_num is not None:
                self.articles[self.current_article_num] = {"title_de": "", "paragraphs_de": []}
        elif tag == "h2":
            self.in_h2 = True
            self._buf = []
        elif tag == "p":
            self.in_p = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "header":
            self.in_header = False
        elif tag == "article":
            self.in_article = False
            self.current_article_num = None
        elif tag == "h2":
            self.in_h2 = False
            text = " ".join("".join(self._buf).split())
            if self.in_article and self.current_article_num is not None:
                self.articles[self.current_article_num]["title_de"] = text
        elif tag == "p":
            self.in_p = False
            text = " ".join("".join(self._buf).split())
            if not text:
                return
            if self.in_header:
                self.preamble_paras.append(text)
            elif self.in_article and self.current_article_num is not None:
                self.articles[self.current_article_num]["paragraphs_de"].append(text)

    def handle_data(self, data: str) -> None:
        if self.in_h2 or self.in_p:
            self._buf.append(data)


def normalize_treaty(
    slug: str,
    raw_path: str,
    raw_meta: Dict[str, Any],
    udhr_de_parser: Optional[UdhrGermanParser] = None,
    udhr_de_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    with open(raw_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    abbr_de, title_de, inst_id = TREATY_META[slug]
    norm_articles: List[Dict[str, Any]] = []

    for idx, art in enumerate(data.get("articles", []), start=1):
        num_str = str(idx)
        entry: Dict[str, Any] = {
            "id": f"{inst_id}_Art_{num_str}",
            "label": f"Art. {num_str}",
            "article_number": num_str,
            "title_en": art.get("title_en", ""),
            "content_en": art.get("content_en", ""),
        }
        if udhr_de_parser is not None and num_str in udhr_de_parser.articles:
            de_art = udhr_de_parser.articles[num_str]
            entry["title_de"] = de_art["title_de"]
            entry["content_de"] = "\n".join(de_art["paragraphs_de"])
        norm_articles.append(entry)

    out: Dict[str, Any] = {
        "instrument_id": inst_id,
        "abbreviation": abbr_de,
        "title_de": title_de,
        "title_en": data.get("treaty_en", ""),
        "jurisdiction": "UN",
        # The language field must describe the text that is actually there.
        # These instruments come from `open-treaties` in English; only UDHR also
        # carries a German text. Declaring "de" unconditionally would be a lie,
        # and declaring nothing leaves readers guessing.
        "language": "de" if (udhr_de_parser is not None
                             or any(a.get("content_de") for a in norm_articles))
                    else "en",
        "norm_rank": "international_human_rights" if slug != "un-charter" else "un_charter",
        "source": raw_meta,
        "total_articles": len(norm_articles),
        "preamble_en": data.get("preamble_en", ""),
        "articles": norm_articles,
    }
    if udhr_de_parser is not None and udhr_de_meta is not None:
        out["source_de"] = udhr_de_meta
        out["preamble_de"] = "\n".join(udhr_de_parser.preamble_paras)
    return out


def main() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(JSON_DIR, exist_ok=True)

    raw_meta: Dict[str, Dict[str, Any]] = {}
    raw_paths = {
        "gg_xml_zip": os.path.join(RAW_DIR, "gg_xml.zip"),
        "gg_bundestag_md": os.path.join(RAW_DIR, "gg_bundestag.md"),
        "crpd": os.path.join(RAW_DIR, "crpd.json"),
        "crc": os.path.join(RAW_DIR, "crc.json"),
        "udhr": os.path.join(RAW_DIR, "udhr.json"),
        "udhr_deu_1996": os.path.join(RAW_DIR, "udhr_deu_1996.html"),
        "un-charter": os.path.join(RAW_DIR, "un-charter.json"),
        "iccpr": os.path.join(RAW_DIR, "iccpr.json"),
        "icescr": os.path.join(RAW_DIR, "icescr.json"),
    }

    for key, url in SOURCES.items():
        raw_meta[key] = download_file(url, raw_paths[key])

    # Parse German UDHR
    with open(raw_paths["udhr_deu_1996"], "r", encoding="utf-8") as fh:
        udhr_parser = UdhrGermanParser()
        udhr_parser.feed(fh.read())

    outputs: Dict[str, Dict[str, Any]] = {}
    outputs["gg"] = parse_gg_xml(raw_paths["gg_xml_zip"], raw_meta["gg_xml_zip"], raw_meta["gg_bundestag_md"])

    for slug in ("crpd", "crc", "udhr", "un-charter", "iccpr", "icescr"):
        if slug == "udhr":
            outputs[slug] = normalize_treaty(slug, raw_paths[slug], raw_meta[slug], udhr_parser, raw_meta["udhr_deu_1996"])
        else:
            outputs[slug] = normalize_treaty(slug, raw_paths[slug], raw_meta[slug])

    json_manifest: Dict[str, Any] = {}
    index_summary: List[Dict[str, Any]] = []

    for slug, payload in outputs.items():
        out_path = os.path.join(JSON_DIR, f"{slug}.json")
        encoded = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        with open(out_path, "wb") as fh:
            fh.write(encoded)
        json_manifest[slug] = {
            "path": os.path.relpath(out_path, BASE_DIR),
            "instrument_id": payload["instrument_id"],
            "abbreviation": payload["abbreviation"],
            "total_articles": payload["total_articles"],
            "sha256": sha256_bytes(encoded),
        }
        index_summary.append(
            {
                "slug": slug,
                "instrument_id": payload["instrument_id"],
                "abbreviation": payload["abbreviation"],
                "title_de": payload["title_de"],
                "title_en": payload["title_en"],
                "total_articles": payload["total_articles"],
                "json_file": f"{slug}.json",
            }
        )

    index_path = os.path.join(JSON_DIR, "index.json")
    index_bytes = json.dumps({"instruments": index_summary}, ensure_ascii=False, indent=2).encode("utf-8")
    with open(index_path, "wb") as fh:
        fh.write(index_bytes)

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_sources": raw_meta,
        "normalized_json": json_manifest,
        "total_articles_all_instruments": sum(p["total_articles"] for p in outputs.values()),
    }
    manifest_path = os.path.join(BASE_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    print(
        f"Downloaded & normalized {len(outputs)} instruments "
        f"({manifest['total_articles_all_instruments']} total articles)."
    )
    for slug, info in json_manifest.items():
        print(f"  {slug:12s} | {info['instrument_id']:10s} | articles={info['total_articles']:3d} | sha256={info['sha256'][:12]}...")


if __name__ == "__main__":
    main()
