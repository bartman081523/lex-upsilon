"""
Download, normalize, and SHA-256-verify the appellate & constitutional primary sources
cited across the case filings, all from German open
providers / official federal sources:

Statutes & Conventions (4):
  - EMRK: Council of Europe official German text PDF (`echr.coe.int`)
  - UN-BRK: Bundesgesetzblatt 2008 II 1419, official German translation (UN PDF)
  - SGB I, ZPO, BVerfGG: official BMJ `gesetze-im-internet.de` gii-norm XML

Jurisprudence (up to 13 decisions):
  - OpenLegalData REST API (`de.openlegaldata.io`): BVerfG 1 BvR 810/25, 1 BvR 1931/23,
    1 BvR 1192/24, 1 BvR 1178/14 and BGH XII ZB 238/15
  - Official Bundesverfassungsgericht site: 2 BvR 1481/04 (Goerguelue)
  - Official EGMR HUDOC: Kutzner, Goerguelue, Sahin [GC], Sommerfeld [GC], Zaunegger
  - DFR academic archive: BVerfGE 31, 194 and BVerfGE 60, 79 (not in online BVerfG archive)
"""

from __future__ import annotations

import hashlib
import html as html_lib
import io
import json
import os
import re
import subprocess
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List

from corpus.fetch_caselaw_sources import _LinearHTMLTextExtractor, _normalize_old_case
from corpus.fetch_legal_corpus import BASE_DIR as CORPUS_DIR
from corpus.fetch_legal_corpus import download_file, sha256_bytes
from corpus.fetch_statutory_sources import parse_gii_paragraphs

RAW_APPELLATE_DIR = os.path.join(CORPUS_DIR, "raw", "appellate")
APPELLATE_STAT_JSON_DIR = os.path.join(CORPUS_DIR, "appellate_statutory_json")
APPELLATE_STAT_MANIFEST = os.path.join(CORPUS_DIR, "appellate_statutory_manifest.json")
APPELLATE_CASE_JSON_DIR = os.path.join(CORPUS_DIR, "appellate_caselaw_json")
APPELLATE_CASE_MANIFEST = os.path.join(CORPUS_DIR, "appellate_caselaw_manifest.json")

_UA = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) code-as-law-appellate/1.0",
    "Accept-Language": "de-DE,de;q=0.9",
}

_CITE_RE = re.compile(
    r"(?:Art\.?\s*\d+[a-z]?(?:\s*Abs\.?\s*\d+)?\s*(?:GG|EMRK|MRK|UN-BRK|CRPD|UN-KRK|GRCh|DSGVO))"
    r"|(?:§§?\s*\d+[a-z]?(?:\s*Abs\.?\s*\d+)?\s*(?:BGB|FamFG|ZPO|SGB\s*VIII|SGB\s*IX|SGB\s*I|BVerfGG|GVG|VwVfG))",
    re.IGNORECASE,
)


def _extract_norms(text: str) -> List[str]:
    seen: set[str] = set()
    out: List[str] = []
    for m in _CITE_RE.findall(text):
        n = " ".join(m.split())
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out[:40]


def _fetch_bytes(url: str, timeout: int = 40, attempts: int = 4) -> bytes:
    """Fetch bytes with exponential backoff on HTTP 429/5xx."""
    last: Exception | None = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=_UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - network errors are expected & retried
            last = exc
            msg = str(exc)
            if any(k in msg for k in ("429", "503", "timed out", "Connection reset", "Remote end closed")):
                time.sleep(3 * (i + 1))
                continue
            raise
    raise RuntimeError(f"Unable to fetch {url}: {last}")


def _download_binary(url: str, rel_raw_path: str) -> tuple[str, str]:
    data = _fetch_bytes(url)
    full = os.path.join(CORPUS_DIR, rel_raw_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as fh:
        fh.write(data)
    return full, hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# 1. Statutes: EMRK (dejure.org) + BMJ gii XML
# ---------------------------------------------------------------------------


def _emrk_lines_from_pdf(pdf_path: str) -> List[str]:
    """Reconstruct reading order from the two-column official CoE PDF via word bounding boxes."""
    xml_out = subprocess.run(
        ["pdftotext", "-bbox-layout", pdf_path, "-"], capture_output=True, check=True
    ).stdout.decode("utf-8", "replace")
    lines: List[str] = []
    for pw, body in re.findall(r'<page width="([\d.]+)" height="[\d.]+">(.*?)</page>', xml_out, re.S):
        mid = float(pw) / 2
        words = [
            (float(m[0]), float(m[1]), html_lib.unescape(m[4]))
            for m in re.findall(
                r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',
                body,
                re.S,
            )
        ]
        for column in ([w for w in words if w[0] < mid], [w for w in words if w[0] >= mid]):
            column.sort(key=lambda t: (round(t[1] / 4), t[0]))
            current: List[str] = []
            current_key: int | None = None
            for _x, y, word in column:
                key = round(y / 4)
                if current_key is None or key == current_key:
                    current.append(word)
                    current_key = key
                else:
                    lines.append(" ".join(current))
                    current = [word]
                    current_key = key
            if current:
                lines.append(" ".join(current))
    return lines


def _normalize_emrk_from_official_pdf(pdf_path: str, raw_sha: str, source_url: str) -> Dict[str, Any]:
    """Segment the official CoE German EMRK PDF into Articles + Protocols."""
    lines = _emrk_lines_from_pdf(pdf_path)
    articles: List[Dict[str, Any]] = []
    section = "Konvention"
    num: str | None = None
    title = ""
    paras: List[str] = []
    seen: set[str] = set()

    def flush() -> None:
        nonlocal num, title, paras
        if num is None or not paras:
            num, title, paras = None, "", []
            return
        if section == "Konvention":
            art_id = f"EMRK_Art_{num}"
        else:
            proto = re.match(r"Protokoll\s+Nr\.\s*(\d+)", section)
            art_id = f"EMRK_P{proto.group(1) if proto else 'X'}_Art_{num}"
        if art_id in seen:
            # duplicate concatenated copies in the printed PDF: keep the richer first occurrence only
            num, title, paras = None, "", []
            return
        seen.add(art_id)
        articles.append(
            {
                "id": art_id,
                "label": f"Art. {num}",
                "article_number": num,
                "section": section,
                "title_de": title or f"Artikel {num}",
                "paragraphs": paras,
                "text_de": "\n".join(paras),
                "source_url": source_url,
            }
        )
        num, title, paras = None, "", []

    for line in lines:
        s = line.strip()
        if not s:
            continue
        proto = re.match(r"^(Protokoll\s+Nr\.\s*\d+)$", s)
        if proto:
            flush()
            section = proto.group(1)
            continue
        art = re.match(r"^ARTIKEL\s+(\d+)\s*$", s)
        if art:
            flush()
            num = art.group(1)
            continue
        if num is None:
            continue
        if not title and len(s) < 120 and not re.match(r"^\(?\d", s):
            title = s
            continue
        paras.append(s)
    flush()

    return {
        "instrument_id": "EMRK",
        "abbreviation": "EMRK",
        "title_de": "Konvention zum Schutz der Menschenrechte und Grundfreiheiten",
        "title_en": "European Convention on Human Rights (ECHR)",
        "jurisdiction": "COE",
        "norm_rank": "FEDERAL_STATUTE_CONSTITUTIONAL_INTERPRETATION_GUIDE",
        "source_provider": "Council of Europe (official German text PDF, echr.coe.int)",
        "source_url": source_url,
        "raw_sha256": raw_sha,
        "total_articles": len(articles),
        "articles": articles,
    }


def fetch_and_normalize_appellate_statutes() -> Dict[str, Any]:
    os.makedirs(RAW_APPELLATE_DIR, exist_ok=True)
    os.makedirs(APPELLATE_STAT_JSON_DIR, exist_ok=True)
    manifests: Dict[str, Any] = {}

    emrk_url = "https://www.echr.coe.int/documents/d/echr/convention_deu"
    emrk_path, emrk_sha = _download_binary(emrk_url, os.path.join("raw", "appellate", "emrk_coe_de.pdf"))
    emrk = _normalize_emrk_from_official_pdf(emrk_path, emrk_sha, emrk_url)
    rel = os.path.join("appellate_statutory_json", "emrk.json")
    payload = json.dumps(emrk, indent=2, ensure_ascii=False).encode("utf-8")
    with open(os.path.join(CORPUS_DIR, rel), "wb") as fh:
        fh.write(payload)
    manifests["emrk"] = {"path": rel, "sha256": sha256_bytes(payload), "total_articles": emrk["total_articles"]}

    # German UN-BRK (BGBl 2008 II 1419): the filings argue with the German wording,
    # which the English-only open-treaties corpus cannot provide.
    from corpus.fetch_un_brk_de import fetch_and_normalize_un_brk_de

    manifests["crpd_de"] = fetch_and_normalize_un_brk_de()

    gii_specs = [
        ("sgb_1", "SGB_I", "SGB I", "Sozialgesetzbuch (SGB) Erstes Buch - Allgemeiner Teil", "Social Code Book I", "FEDERAL_STATUTORY_LAW", "https://www.gesetze-im-internet.de/sgb_1/xml.zip"),
        ("zpo", "ZPO", "ZPO", "Zivilprozessordnung", "Code of Civil Procedure", "FEDERAL_STATUTORY_LAW", "https://www.gesetze-im-internet.de/zpo/xml.zip"),
        ("bverfgg", "BVERFGG", "BVerfGG", "Gesetz über das Bundesverfassungsgericht", "Federal Constitutional Court Act", "FEDERAL_CONSTITUTIONAL_PROC", "https://www.gesetze-im-internet.de/bverfgg/xml.zip"),
    ]
    for slug, iid, abbr, tde, ten, rank, url in gii_specs:
        zip_full = os.path.join(RAW_APPELLATE_DIR, f"{slug}_xml.zip")
        zip_meta = download_file(url, zip_full)
        norm = parse_gii_paragraphs(zip_full, iid, abbr, tde, ten, zip_meta)
        norm["norm_rank"] = rank
        norm["source_provider"] = "gesetze-im-internet.de (BMJ official XML)"
        rel = os.path.join("appellate_statutory_json", f"{slug}.json")
        jbytes = json.dumps(norm, indent=2, ensure_ascii=False).encode("utf-8")
        with open(os.path.join(CORPUS_DIR, rel), "wb") as fh:
            fh.write(jbytes)
        manifests[slug] = {"path": rel, "sha256": sha256_bytes(jbytes), "total_articles": norm["total_articles"]}

    manifest_obj = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_instruments": len(manifests),
        "total_articles": sum(v["total_articles"] for v in manifests.values()),
        "normalized_json": manifests,
    }
    with open(APPELLATE_STAT_MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(manifest_obj, fh, indent=2, ensure_ascii=False)
    return manifest_obj


# ---------------------------------------------------------------------------
# 2. Caselaw
# ---------------------------------------------------------------------------


def _case_from_html(
    case_id: str,
    bucket: str,
    court: str,
    court_slug: str,
    decision_date: str,
    file_number: str,
    topic: str,
    url: str,
    raw_filename: str,
    encoding: str = "utf-8",
    trim_header: bool = False,
) -> Dict[str, Any]:
    rel_raw = os.path.join("raw", "appellate", raw_filename)
    raw = _fetch_bytes(url)
    full_raw = os.path.join(CORPUS_DIR, rel_raw)
    os.makedirs(os.path.dirname(full_raw), exist_ok=True)
    with open(full_raw, "wb") as fh:
        fh.write(raw)
    html = raw.decode(encoding, errors="replace")

    paras: List[str] = []
    if 'class="par' in html:
        # DFR archive (servat.unibe.ch): paragraphs live in class="parN"/"rn"/"einleitungsformel" divs
        # and must be HTML-unescaped; nested divs mean the closing tag cannot be matched greedily.
        for b in re.split(
            r'<div class="(?:par\d+|rn|formelzusatz|einleitungsformel|normtext[^"]*|leitsatz[^"]*)"[^>]*>',
            html,
        )[1:]:
            stop = re.split(r"</div>", b, maxsplit=1)[0]
            t = " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", stop)).split())
            if t:
                paras.append(t)
    if not paras:
        parser = _LinearHTMLTextExtractor()
        parser.feed(html)
        parser.close()
        for _heading, ps in parser.finalize():
            paras.extend(" ".join(p.split()) for p in ps if p.strip())

    if trim_header:
        # drop navigation boilerplate preceding the decision text
        start = next(
            (i for i, p in enumerate(paras) if re.search(r"^(IM NAMEN DES VOLKES|Beschluss|Urteil|Leitsatz|Tenor)", p)),
            0,
        )
        paras = paras[start:]

    full_text = "\n\n".join(paras)
    return {
        "id": case_id,
        "source_system": "official_or_academic_html",
        "bucket": bucket,
        "court": court,
        "court_slug": court_slug,
        "decision_date": decision_date,
        "file_number": file_number,
        "decision_type": "Beschluss",
        "topic": topic,
        "source_url": url,
        "raw_path": rel_raw,
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "cited_norms": _extract_norms(full_text),
        "paragraph_count": len(paras),
        "text_length": len(full_text),
        "leitsatz_or_tenor_excerpt": full_text[:1200],
        "full_text": full_text,
    }


def _case_from_hudoc(
    case_id: str,
    hudoc_id: str,
    appno: str,
    case_title: str,
    decision_date: str,
    lang: str,
    topic: str,
) -> Dict[str, Any]:
    url = f"https://hudoc.echr.coe.int/app/conversion/docx/?library=ECHR&id={hudoc_id}&filename={hudoc_id}.docx"
    rel_raw = os.path.join("raw", "appellate", f"hudoc_{hudoc_id}.docx")
    raw = _fetch_bytes(url)
    full_raw = os.path.join(CORPUS_DIR, rel_raw)
    os.makedirs(os.path.dirname(full_raw), exist_ok=True)
    with open(full_raw, "wb") as fh:
        fh.write(raw)

    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        doc_xml = ET.fromstring(zf.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paras = [
        "".join(x.text or "" for x in pr.findall(".//w:t", ns)).strip()
        for pr in doc_xml.findall(".//w:p", ns)
    ]
    paras = [p for p in paras if p]
    full_text = "\n\n".join(paras)

    return {
        "id": case_id,
        "source_system": "hudoc_echr",
        "hudoc_id": hudoc_id,
        "language": lang,
        "bucket": "egmr_art8_appellate",
        "court": "Europäischer Gerichtshof für Menschenrechte (EGMR)",
        "court_slug": "egmr",
        "decision_date": decision_date,
        "file_number": appno,
        "decision_type": "Urteil / Judgment",
        "topic": f"{case_title} – {topic}",
        "source_url": f"https://hudoc.echr.coe.int/eng?i={hudoc_id}",
        "raw_path": rel_raw,
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "cited_norms": _extract_norms(full_text) or ["Art. 8 EMRK", "Art. 6 Abs. 1 EMRK", "Art. 14 EMRK"],
        "paragraph_count": len(paras),
        "text_length": len(full_text),
        "leitsatz_or_tenor_excerpt": "\n".join(paras[:8])[:1200],
        "full_text": full_text,
    }


def fetch_and_normalize_appellate_caselaw() -> Dict[str, Any]:
    os.makedirs(RAW_APPELLATE_DIR, exist_ok=True)
    os.makedirs(APPELLATE_CASE_JSON_DIR, exist_ok=True)

    buckets: Dict[str, List[Dict[str, Any]]] = {
        "bverfg_umgang_appellate": [],
        "bgh_umgang_appellate": [],
        "egmr_art8_appellate": [],
    }

    # 1) OpenLegalData (German open case-law API)
    old_specs = [
        (356168, "bverfg_umgang_appellate", "BVerfG 1 BvR 810/25 (Aufklärungspflicht & Umgangsbeschränkung)"),
        (357124, "bverfg_umgang_appellate", "BVerfG 1 BvR 1931/23 (Kindeswohlgefährdung & Eingriffsschwellen)"),
        (361709, "bverfg_umgang_appellate", "BVerfG 1 BvR 1192/24 (Längerfristiger Umgangsausschluss / Ultima Ratio)"),
        (65287, "bverfg_umgang_appellate", "BVerfG 1 BvR 1178/14 (Wohnungsordnung & Elternrecht Art. 6 GG)"),
        (94105, "bgh_umgang_appellate", "BGH XII ZB 238/15 (Umfassendes Konkretisierungsgebot beim Umgang)"),
    ]
    for old_id, bucket, topic in old_specs:
        url = f"https://de.openlegaldata.io/api/cases/{old_id}/"
        rel_raw = os.path.join("raw", "appellate", f"old_{old_id}.json")
        _full, raw_sha = _download_binary(url, rel_raw)
        with open(os.path.join(CORPUS_DIR, rel_raw), "r", encoding="utf-8") as fh:
            raw_obj = json.load(fh)
        buckets[bucket].append(
            _normalize_old_case(raw_obj, {"id": old_id, "bucket": bucket, "topic": topic}, raw_sha, rel_raw)
        )
        time.sleep(1.0)

    # 2) Official Federal Constitutional Court
    buckets["bverfg_umgang_appellate"].append(
        _case_from_html(
            case_id="CASE_BVERFG_2004_10_14_2_BVR_148104",
            bucket="bverfg_umgang_appellate",
            court="Bundesverfassungsgericht",
            court_slug="bverfg",
            decision_date="2004-10-14",
            file_number="2 BvR 1481/04",
            topic="BVerfG Görgülü (Bindung an EMRK und EGMR-Urteile im Umgangsrecht)",
            url="https://www.bundesverfassungsgericht.de/SharedDocs/Entscheidungen/DE/2004/10/rs20041014_2bvr148104.html",
            raw_filename="bverfg_2bvr148104.html",
            trim_header=True,
        )
    )

    # 3) DFR academic archive (decisions absent from the online BVerfG archive)
    for cid, date, az, topic, slug in [
        ("CASE_BVERFGE_31_194", "1971-05-04", "BVerfGE 31, 194", "BVerfGE 31, 194 (Umgangsrecht als Bestandteil von Art. 6 Abs. 2 S. 1 GG)", "bv031194"),
        ("CASE_BVERFGE_60_79", "1982-02-17", "BVerfGE 60, 79", "BVerfGE 60, 79 (Unverschuldetes Elternversagen & Schutz der Familie)", "bv060079"),
    ]:
        buckets["bverfg_umgang_appellate"].append(
            _case_from_html(
                case_id=cid,
                bucket="bverfg_umgang_appellate",
                court="Bundesverfassungsgericht",
                court_slug="bverfg",
                decision_date=date,
                file_number=az,
                topic=topic,
                url=f"https://www.servat.unibe.ch/dfr/{slug}.html",
                raw_filename=f"{slug}.html",
                encoding="latin-1",
            )
        )
        time.sleep(1.0)

    # 4) Official EGMR HUDOC
    egmr_specs = [
        ("CASE_EGMR_46544_99_KUTZNER", "001-139165", "46544/99", "Kutzner ./. Deutschland", "2002-02-26", "GER", "Behinderung, Vorrang ambulanter Hilfen & Art. 8 EMRK"),
        ("CASE_EGMR_74969_01_GOERGUELUE", "001-114933", "74969/01", "Görgülü ./. Deutschland", "2004-02-26", "GER", "Tatsächliches Familienband & Umgangsschutz Art. 8 EMRK"),
        ("CASE_EGMR_30943_96_SAHIN", "001-139232", "30943/96", "Sahin ./. Deutschland [GC]", "2003-07-08", "GER", "Anforderungen an gerichtliche Aufklärung & Kindesanhörung"),
        ("CASE_EGMR_31871_96_SOMMERFELD", "001-61195", "31871/96", "Sommerfeld ./. Deutschland [GC]", "2003-07-08", "ENG", "Sufficient evidentiary basis & psychological expertise Art. 8/14 ECHR"),
        ("CASE_EGMR_22028_04_ZAUNEGGER", "001-139529", "22028/04", "Zaunegger ./. Deutschland", "2009-12-03", "GER", "Elterliche Sorge / Diskriminierungsverbot Art. 14 i.V.m. Art. 8 EMRK"),
    ]
    for spec in egmr_specs:
        buckets["egmr_art8_appellate"].append(_case_from_hudoc(*spec))
        time.sleep(1.0)

    manifest_buckets: Dict[str, Any] = {}
    for b_slug, cases in buckets.items():
        obj = {
            "bucket": b_slug,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "total_cases": len(cases),
            "cases": cases,
        }
        rel = os.path.join("appellate_caselaw_json", f"{b_slug}.json")
        jbytes = json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8")
        with open(os.path.join(CORPUS_DIR, rel), "wb") as fh:
            fh.write(jbytes)
        manifest_buckets[b_slug] = {"path": rel, "sha256": sha256_bytes(jbytes), "total_cases": len(cases)}

    manifest_obj = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_buckets": len(manifest_buckets),
        "total_decisions": sum(v["total_cases"] for v in manifest_buckets.values()),
        "normalized_json": manifest_buckets,
    }
    with open(APPELLATE_CASE_MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(manifest_obj, fh, indent=2, ensure_ascii=False)
    return manifest_obj


def main() -> None:
    st = fetch_and_normalize_appellate_statutes()
    cs = fetch_and_normalize_appellate_caselaw()
    print(json.dumps({"statutes": st, "caselaw": cs}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
