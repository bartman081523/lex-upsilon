"""
Download and normalize official German jurisprudence (`Rechtsprechung`) from:
1. Open Legal Data JSON REST API (`https://de.openlegaldata.io/api/cases/<id>/`)
   covering BVerfG, BGH, BVerwG, BSG, EuGH, VGH/OVG, and OLG rulings across:
   - Art. 6 GG parental rights & proportionality (§§ 1666, 1666a BGB)
   - Youth Welfare emergency custody & separation of powers (§ 42 SGB VIII, §§ 26, 158, 162 FamFG)
   - UN-CRPD / Disability rights (§§ BVerfG, BSG)
   - Automated administrative / GDPR Art. 22 & § 35a VwVfG decisions
2. Official Federal Ministry of Justice (`rechtsprechung-im-internet.de`) raw XML ZIP archives.

Saves raw artifacts to `corpus/raw/caselaw/`, normalized structured JSONs to
`corpus/caselaw_json/`, and cryptographic digests to `corpus/caselaw_manifest.json`.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Tuple

CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_CASELAW_DIR = os.path.join(CORPUS_DIR, "raw", "caselaw")
CASELAW_JSON_DIR = os.path.join(CORPUS_DIR, "caselaw_json")
CASELAW_MANIFEST_PATH = os.path.join(CORPUS_DIR, "caselaw_manifest.json")

OLD_CURATED_CASES: List[Dict[str, Any]] = [
    # Bucket 1: BVerfG (Parental rights Art. 6 GG, §§ 1666/1666a BGB, UN-BRK / CRPD)
    {"id": 401853, "bucket": "bverfg", "topic": "Art. 6 GG / § 1666 BGB Elternrecht & Kindeswohl"},
    {"id": 402072, "bucket": "bverfg", "topic": "Art. 6 GG Elternrecht Trennungsgrundsatz"},
    {"id": 340894, "bucket": "bverfg", "topic": "Art. 6 GG Kindeswohlgefährdung & Verhältnismäßigkeit"},
    {"id": 481891, "bucket": "bverfg", "topic": "Art. 6 GG / Familiengerichtliche Aufklärungspflicht"},
    {"id": 64761, "bucket": "bverfg", "topic": "Art. 6 Abs. 3 GG Trennung von Eltern und Kind"},
    {"id": 61013, "bucket": "bverfg", "topic": "Art. 6 GG / Jugendamt & Umgangsrecht"},
    {"id": 63948, "bucket": "bverfg", "topic": "UN-BRK Art. 12 / BVerfG 1 BvL 8/15 Zwangsbehandlung"},
    {"id": 215860, "bucket": "bverfg", "topic": "UN-BRK Art. 29 / BVerfG 2 BvC 62/14 Inklusion & Wahlrecht"},
    {"id": 325800, "bucket": "bverfg", "topic": "UN-BRK / BVerfG 2 BvR 1005/18"},
    # Bucket 2: BGH (Family Senate XII ZB & State Liability III ZR)
    {"id": 85013, "bucket": "bgh", "topic": "BGH XII ZB 149/16 (§ 1666 BGB / Jugendamt Beteiligung)"},
    {"id": 87332, "bucket": "bgh", "topic": "BGH XII ZB 251/16 (§ 162 FamFG / Jugendamt & FamFG)"},
    {"id": 522942, "bucket": "bgh", "topic": "BGH III ZR 34/25 (Inobhutnahme § 42 SGB VIII & Amtshaftung)"},
    # Bucket 3: BVerwG & BSG (SGB VIII § 42 Inobhutnahme & UN-BRK Social Law)
    {"id": 525450, "bucket": "bverwg_bsg", "topic": "BVerwG 5 C 3/24 (§ 42 SGB VIII Inobhutnahme)"},
    {"id": 60578, "bucket": "bverwg_bsg", "topic": "BVerwG 5 C 11/17 (§ 42 SGB VIII Zuständigkeit)"},
    {"id": 93618, "bucket": "bverwg_bsg", "topic": "BVerwG 5 C 24/12 (§ 42 SGB VIII Jugendhilfe)"},
    {"id": 68108, "bucket": "bverwg_bsg", "topic": "BSG B 12 KR 17/12 R (UN-BRK / Sozialrecht)"},
    # Bucket 4: EuGH, VGH/OVG & OLG (Art. 22 GDPR, § 35a VwVfG, § 162/26 FamFG, § 1666 BGB)
    {"id": 522513, "bucket": "appellate_ai_fam", "topic": "EuGH C-568/25 (Art. 22 DSGVO automatisierte Entscheidung)"},
    {"id": 418583, "bucket": "appellate_ai_fam", "topic": "VGH BW 14 S 2054/24 (§ 35a VwVfG automatisierter Verwaltungsakt)"},
    {"id": 342168, "bucket": "appellate_ai_fam", "topic": "OVG NRW 2 A 51/21 (§ 35a VwVfG & Verfahrensgarantien)"},
    {"id": 428065, "bucket": "appellate_ai_fam", "topic": "OLG Hessen 6 UF 242/25 (§§ 26, 162 FamFG Jugendamt)"},
    {"id": 368407, "bucket": "appellate_ai_fam", "topic": "OLG Düsseldorf 3 UF 50/25 (§§ 1666, 1666a BGB)"},
]

BMJ_RII_OFFICIAL_ZIPS: List[Dict[str, str]] = [
    {
        "slug": "bverwg_9_b_3_09",
        "url": "https://www.rechtsprechung-im-internet.de/jportal/docs/bsjrs/jb-JURE100054597.zip",
        "topic": "BMJ RII Official XML: BVerwG 9 B 3/09",
    },
    {
        "slug": "bgh_ix_zb_72_08",
        "url": "https://www.rechtsprechung-im-internet.de/jportal/docs/bsjrs/jb-JURE100055033.zip",
        "topic": "BMJ RII Official XML: BGH IX ZB 72/08",
    },
    {
        "slug": "bgh_ix_zb_76_09",
        "url": "https://www.rechtsprechung-im-internet.de/jportal/docs/bsjrs/jb-JURE100055035.zip",
        "topic": "BMJ RII Official XML: BGH IX ZB 76/09",
    },
]

_NORM_CITE_RE = re.compile(
    r"(?:Art\.?\s*\d+[a-z]?(?:\s*Abs\.?\s*\d+)?\s*(?:GG|DSGVO|UN-BRK|CRPD|EMRK))"
    r"|(?:§§?\s*\d+[a-z]?(?:\s*Abs\.?\s*\d+)?\s*(?:BGB|SGB\s*VIII|SGB\s*IX|FamFG|VwVfG|ZPO))",
    re.IGNORECASE,
)


class _LinearHTMLTextExtractor(HTMLParser):
    """Linear-time HTML text & section extractor using Python's built-in html.parser."""

    def __init__(self) -> None:
        super().__init__()
        self.sections: List[Tuple[str, List[str]]] = []
        self._current_heading = "Text"
        self._current_paras: List[str] = []
        self._in_heading = False
        self._in_para = False
        self._buf: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        low = tag.lower()
        if low in ("h1", "h2", "h3", "h4"):
            self._flush_para()
            if self._current_paras:
                self.sections.append((self._current_heading, list(self._current_paras)))
                self._current_paras.clear()
            self._in_heading = True
            self._buf.clear()
        elif low in ("p", "li", "dt", "dd"):
            self._in_para = True
            self._buf.clear()

    def handle_endtag(self, tag: str) -> None:
        low = tag.lower()
        if low in ("h1", "h2", "h3", "h4") and self._in_heading:
            txt = " ".join("".join(self._buf).split()).strip()
            if txt:
                self._current_heading = txt
            self._in_heading = False
            self._buf.clear()
        elif low in ("p", "li", "dt", "dd") and self._in_para:
            self._flush_para()

    def handle_data(self, data: str) -> None:
        self._buf.append(data)

    def _flush_para(self) -> None:
        if self._in_para:
            txt = " ".join("".join(self._buf).split()).strip()
            if txt:
                self._current_paras.append(txt)
            self._in_para = False
            self._buf.clear()

    def finalize(self) -> List[Tuple[str, List[str]]]:
        self._flush_para()
        if self._current_paras:
            self.sections.append((self._current_heading, list(self._current_paras)))
        return self.sections


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _download_cached(url: str, raw_path: str) -> bytes:
    if os.path.exists(raw_path) and os.path.getsize(raw_path) > 0:
        with open(raw_path, "rb") as fh:
            return fh.read()
    req = urllib.request.Request(url, headers={"User-Agent": "code-as-law-research/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = resp.read()
    os.makedirs(os.path.dirname(raw_path), exist_ok=True)
    with open(raw_path, "wb") as fh:
        fh.write(data)
    return data


def _extract_cited_norms(text: str) -> List[str]:
    seen: set[str] = set()
    cited: List[str] = []
    for m in _NORM_CITE_RE.findall(text):
        norm = " ".join(m.split())
        if norm not in seen:
            seen.add(norm)
            cited.append(norm)
    return cited[:40]


def _normalize_old_case(raw_obj: Dict[str, Any], meta: Dict[str, Any], raw_sha: str, raw_rel: str) -> Dict[str, Any]:
    html_body = raw_obj.get("content") or ""
    parser = _LinearHTMLTextExtractor()
    parser.feed(html_body)
    parser.close()
    sections = parser.finalize()

    flat_paras: List[str] = []
    section_map: Dict[str, str] = {}
    for heading, paras in sections:
        joined = "\n".join(paras)
        flat_paras.extend(paras)
        key = heading.lower().replace(" ", "_")
        if key in section_map:
            section_map[key] += "\n" + joined
        else:
            section_map[key] = joined

    full_text = "\n\n".join(flat_paras)
    court_obj = raw_obj.get("court") or {}
    court_name = court_obj.get("name", "") if isinstance(court_obj, dict) else str(court_obj)
    court_slug = court_obj.get("slug", "") if isinstance(court_obj, dict) else ""
    date_str = str(raw_obj.get("date") or "")
    file_num = str(raw_obj.get("file_number") or "")
    ecli = str(raw_obj.get("ecli") or "")
    slug = str(raw_obj.get("slug") or f"case_{raw_obj.get('id')}")

    leitsatz = section_map.get("leitsatz") or section_map.get("leitsätze") or ""
    tenor = section_map.get("tenor") or ""
    excerpt = (leitsatz or tenor or (flat_paras[0] if flat_paras else ""))[:1200]

    return {
        "id": f"CASE_{re.sub(r'[^A-Za-z0-9_]', '_', slug.upper())}",
        "source_system": "openlegaldata",
        "old_id": raw_obj.get("id"),
        "slug": slug,
        "court": court_name,
        "court_slug": court_slug,
        "decision_date": date_str,
        "file_number": file_num,
        "ecli": ecli,
        "decision_type": str(raw_obj.get("type") or ""),
        "topic": meta["topic"],
        "source_url": raw_obj.get("source_url") or f"https://de.openlegaldata.io/api/cases/{raw_obj.get('id')}/",
        "raw_path": raw_rel,
        "raw_sha256": raw_sha,
        "cited_norms": _extract_cited_norms(full_text),
        "sections_present": list(section_map.keys()),
        "paragraph_count": len(flat_paras),
        "text_length": len(full_text),
        "leitsatz_or_tenor_excerpt": excerpt,
        "full_text": full_text,
    }


def _normalize_bmj_rii_zip(zbytes: bytes, entry: Dict[str, str], raw_sha: str, raw_rel: str) -> Dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
        xml_names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
        xml_text = zf.read(xml_names[0]).decode("utf-8", errors="replace")

    root = ET.fromstring(xml_text)
    doknr = (root.findtext("doknr") or "").strip()
    ecli = (root.findtext("ecli") or "").strip()
    gertyp = (root.findtext("gertyp") or "").strip()
    spruch = (root.findtext("spruchkoerper") or "").strip()
    dt_raw = (root.findtext("entsch-datum") or "").strip()
    dt_fmt = f"{dt_raw[:4]}-{dt_raw[4:6]}-{dt_raw[6:8]}" if len(dt_raw) == 8 else dt_raw
    az = (root.findtext("aktenzeichen") or "").strip()
    doktyp = (root.findtext("doktyp") or "").strip()
    norms = [" ".join("".join(n.itertext()).split()) for n in root.findall("norm") if "".join(n.itertext()).strip()]

    paras: List[str] = []
    for tag in ("leitsatz", "orientierungssatz", "tenor", "tatbestand", "entscheidungsgruende", "gruende"):
        el = root.find(tag)
        if el is not None:
            txt = " ".join("".join(el.itertext()).split()).strip()
            if txt:
                paras.append(f"[{tag.upper()}] {txt}")
    full_text = "\n\n".join(paras)

    return {
        "id": f"RII_{re.sub(r'[^A-Za-z0-9_]', '_', entry['slug'].upper())}",
        "source_system": "rechtsprechung-im-internet.de",
        "doknr": doknr,
        "slug": entry["slug"],
        "court": f"{gertyp} {spruch}".strip(),
        "court_slug": gertyp.lower(),
        "decision_date": dt_fmt,
        "file_number": az,
        "ecli": ecli,
        "decision_type": doktyp,
        "topic": entry["topic"],
        "source_url": entry["url"],
        "raw_path": raw_rel,
        "raw_sha256": raw_sha,
        "cited_norms": norms[:40] or _extract_cited_norms(full_text),
        "sections_present": [tag for tag in ("leitsatz", "tenor", "tatbestand", "entscheidungsgruende", "gruende") if root.find(tag) is not None],
        "paragraph_count": len(paras),
        "text_length": len(full_text),
        "leitsatz_or_tenor_excerpt": full_text[:1200],
        "full_text": full_text,
    }


def main() -> Dict[str, Any]:
    os.makedirs(RAW_CASELAW_DIR, exist_ok=True)
    os.makedirs(CASELAW_JSON_DIR, exist_ok=True)

    buckets: Dict[str, List[Dict[str, Any]]] = {
        "bverfg": [],
        "bgh": [],
        "bverwg_bsg": [],
        "appellate_ai_fam": [],
        "bmj_rii_official": [],
    }
    raw_manifest: Dict[str, Any] = {}

    for meta in OLD_CURATED_CASES:
        cid = meta["id"]
        url = f"https://de.openlegaldata.io/api/cases/{cid}/"
        raw_path = os.path.join(RAW_CASELAW_DIR, f"old_{cid}.json")
        raw_bytes = _download_cached(url, raw_path)
        raw_sha = _sha256_bytes(raw_bytes)
        raw_rel = os.path.relpath(raw_path, CORPUS_DIR)
        raw_manifest[f"old_{cid}"] = {
            "url": url,
            "path": raw_rel,
            "bytes": len(raw_bytes),
            "sha256": raw_sha,
        }
        raw_obj = json.loads(raw_bytes.decode("utf-8"))
        norm_case = _normalize_old_case(raw_obj, meta, raw_sha, raw_rel)
        buckets[meta["bucket"]].append(norm_case)
        time.sleep(0.05)

    for entry in BMJ_RII_OFFICIAL_ZIPS:
        slug = entry["slug"]
        raw_path = os.path.join(RAW_CASELAW_DIR, f"rii_{slug}.zip")
        zbytes = _download_cached(entry["url"], raw_path)
        raw_sha = _sha256_bytes(zbytes)
        raw_rel = os.path.relpath(raw_path, CORPUS_DIR)
        raw_manifest[f"rii_{slug}"] = {
            "url": entry["url"],
            "path": raw_rel,
            "bytes": len(zbytes),
            "sha256": raw_sha,
        }
        norm_case = _normalize_bmj_rii_zip(zbytes, entry, raw_sha, raw_rel)
        buckets["bmj_rii_official"].append(norm_case)

    bucket_meta = {
        "bverfg": ("BVerfG_Rechtsprechung", "BVerfG", "Bundesverfassungsgericht Leitentscheidungen (Art. 6 GG / UN-BRK)"),
        "bgh": ("BGH_Rechtsprechung", "BGH", "Bundesgerichtshof Leitentscheidungen (§§ 1666 BGB / § 162 FamFG / § 42 SGB VIII)"),
        "bverwg_bsg": ("BVerwG_BSG_Rechtsprechung", "BVerwG/BSG", "BVerwG & BSG Rechtsprechung (Inobhutnahme & UN-BRK)"),
        "appellate_ai_fam": ("EuGH_OVG_OLG_Rechtsprechung", "EuGH/OVG/OLG", "EuGH, VGH/OVG & OLG (Art. 22 DSGVO, § 35a VwVfG, FamFG)"),
        "bmj_rii_official": ("BMJ_RII_XML_Rechtsprechung", "BMJ-RII", "Amtliche XML-Entscheidungen Rechtsprechung im Internet"),
    }

    normalized_json: Dict[str, Any] = {}
    total_cases = 0
    for b_slug, cases in buckets.items():
        inst_id, abbr, title_de = bucket_meta[b_slug]
        doc = {
            "instrument_id": inst_id,
            "abbreviation": abbr,
            "title_de": title_de,
            "title_en": title_de,
            "jurisdiction": "DE/EU",
            "language": "de",
            "norm_rank": "judicial_precedent",
            "total_cases": len(cases),
            "cases": cases,
        }
        out_path = os.path.join(CASELAW_JSON_DIR, f"{b_slug}.json")
        out_bytes = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
        with open(out_path, "wb") as fh:
            fh.write(out_bytes)
        normalized_json[b_slug] = {
            "path": os.path.relpath(out_path, CORPUS_DIR),
            "instrument_id": inst_id,
            "abbreviation": abbr,
            "total_cases": len(cases),
            "sha256": _sha256_bytes(out_bytes),
        }
        total_cases += len(cases)

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_sources": raw_manifest,
        "normalized_caselaw_json": normalized_json,
        "total_decisions_all_buckets": total_cases,
    }
    with open(CASELAW_MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


if __name__ == "__main__":
    m = main()
    print(json.dumps({
        "total_decisions": m["total_decisions_all_buckets"],
        "buckets": {k: v["total_cases"] for k, v in m["normalized_caselaw_json"].items()},
    }, indent=2))
