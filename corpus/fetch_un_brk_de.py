"""
Download the official **German** text of the UN Convention on the Rights of
Persons with Disabilities (UN-BRK / CRPD) and add it to the corpus.

Why this module exists
----------------------
The pre-existing `corpus/json/crpd.json` only carries `content_en` / `title_en`
(it comes from the English open-treaties dataset). The filings argue with the
**German** wording of Art. 23 UN-BRK, so the corpus must carry the German text.

Source (official, German, freely accessible):
    Bundesgesetzblatt 2008 Teil II Nr. 35, S. 1419
    "Gesetz zu dem Uebereinkommen der Vereinten Nationen vom 13. Dezember 2006
     ueber die Rechte von Menschen mit Behinderungen"
    Amtliche deutsche Uebersetzung, PDF hosted by the United Nations:
    https://www.un.org/german/sites/www.un.org.german/files/ar61106-dbgbl.pdf

Layout caveat
-------------
The BGBl prints the Convention in **three columns**: English | French | German.
Plain `pdftotext` therefore interleaves the languages. Only a bounding-box
extraction that keeps the right-hand column yields clean German text, which is
what this module does (same technique as the two-column EMRK parsing).

Output: `corpus/appellate_statutory_json/crpd_de.json` in the shared instrument
shape, so `corpus.loader` can verify and index it like every other source.
"""

from __future__ import annotations

import hashlib
import html as html_lib
import json
import os
import re
import subprocess
import urllib.request
from typing import Any, Dict, List

from corpus.fetch_legal_corpus import BASE_DIR as CORPUS_DIR
from corpus.fetch_legal_corpus import sha256_bytes

UN_BRK_DE_URL = "https://www.un.org/german/sites/www.un.org.german/files/ar61106-dbgbl.pdf"
RAW_PATH = os.path.join(CORPUS_DIR, "raw", "appellate", "un_brk_de_bgbl_2008_II_1419.pdf")
OUT_PATH = os.path.join(CORPUS_DIR, "appellate_statutory_json", "crpd_de.json")

# Right-hand column of the three-column BGBl printing. Measured on the PDF: the
# French column ends at x=373.2 and the German column starts at x=381.6, so the
# boundary must sit between them - 365 was too low and let French fragments
# ("la", "et", "que") leak into the German text.
_DE_COLUMN_XMIN = 378.0
# "Artikel 23" heads each treaty article. In the BGBl column the heading sometimes
# shares its line with the article title ("Artikel 41 Verwahrer") and sometimes the
# title follows on the next line, so only the head is anchored.
_ART_RE = re.compile(r"^Artikel\s+(\d{1,2})(?:\s+(.*))?$")
# Enumeration markers used to rebuild paragraphs from hard-wrapped column lines.
_PARA_RE = re.compile(r"^(?:\((\d{1,2})\)|([a-z])\))\s*")
# Page furniture that must not leak into article text. The BGBl footer is split
# across the column (`Verlag www.bundesanzeiger.de` + `am 31. Dezember 2008`),
# and it arrives mid-article, so it is matched by content, not position.
_NOISE_RE = re.compile(
    r"^(Bundesgesetzblatt|Bonn am \d|am \d{1,2}\. \w+ \d{4}$|\d{3,4}$|"
    r"Das Bundesgesetzblatt im Internet|Bundesanzeiger Verlag|Verlag www\.bundesanzeiger\.de|"
    r"www\.bundesgesetzblatt\.de)"
)
# Headings that terminate the Convention and start the Optional Protocol. The
# Protocol numbers its own articles from 1, so it must not overwrite Art. 1-16.
_SECTION_RE = re.compile(r"^(Fakultativprotokoll|Zusatzprotokoll)\b", re.IGNORECASE)


def _fetch(url: str, dest: str) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 code-as-law/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    if not data.startswith(b"%PDF"):
        raise RuntimeError(f"{url} did not return a PDF (got {data[:16]!r})")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(data)
    return dest, hashlib.sha256(data).hexdigest()


def _german_lines(pdf_path: str) -> List[str]:
    """Return the German column as text lines, in reading order."""
    xml_out = subprocess.run(
        ["pdftotext", "-bbox-layout", pdf_path, "-"], capture_output=True, check=True
    ).stdout.decode("utf-8", "replace")

    lines: List[str] = []
    for page in re.findall(r'<page width="[\d.]+" height="[\d.]+">(.*?)</page>', xml_out, re.S):
        words = [
            (float(m[0]), float(m[1]), html_lib.unescape(m[2]))
            for m in re.findall(
                r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="[\d.]+">(.*?)</word>',
                page,
                re.S,
            )
        ]
        column = [w for w in words if w[0] >= _DE_COLUMN_XMIN]
        # Group words into typographic lines by their vertical position.
        current: List[str] = []
        current_key: int | None = None
        for _x, y, word in sorted(column, key=lambda t: (round(t[1] / 3), t[0])):
            key = round(y / 3)
            if current_key is None or key == current_key:
                current.append(word)
                current_key = key
            else:
                lines.append(" ".join(current))
                current, current_key = [word], key
        if current:
            lines.append(" ".join(current))
    return lines


def _join_wrapped(paras: List[str]) -> List[str]:
    """Re-join hard-wrapped column lines and split the body into real paragraphs."""
    joined: List[str] = []
    for line in paras:
        if not joined:
            joined.append(line)
            continue
        prev = joined[-1]
        if prev.endswith("-"):
            joined[-1] = prev[:-1] + line
        elif _PARA_RE.match(line) or line[:1].isupper() and prev.endswith("."):
            # a new enumeration / sentence boundary starts its own paragraph
            joined.append(line)
        else:
            joined[-1] = f"{prev} {line}"
    return [p.strip() for p in joined if p.strip()]


def parse_un_brk_de(pdf_path: str) -> List[Dict[str, Any]]:
    """Segment the BGBl German column into the Convention's Articles 1-50."""
    articles: List[Dict[str, Any]] = []
    in_protocol = False
    num: str | None = None
    paras: List[str] = []
    seen: set[str] = set()

    def flush() -> None:
        nonlocal num, paras
        if num is None or not paras or in_protocol:
            num, paras = None, []
            return
        body = _join_wrapped([p for p in paras if not _NOISE_RE.match(p)])
        # BGBl puts the article heading on its own line, immediately followed by text
        # that may open with the same word ("Zweck" / "Zweck dieses Uebereinkommens").
        # The hard-wrap join merges them, so collapse an immediately repeated token.
        if body:
            tokens = body[0].split()
            if len(tokens) > 1 and tokens[0] == tokens[1]:
                body[0] = " ".join(tokens[1:])
        text = "\n".join(body).strip()
        # The Zustimmungsgesetz articles are one-liners; treaty articles are long.
        # Art. 41 (Verwahrer) is genuinely short, hence the low threshold.
        if len(text) < 60 or num in seen:
            num, paras = None, []
            return
        seen.add(num)
        articles.append(
            {
                "id": f"CRPD_DE_Art_{num}",
                "label": f"Artikel {num}",
                "article_number": num,
                "title_de": body[0][:160] if body else f"Artikel {num}",
                "paragraphs": body,
                "text_de": text,
                "source_url": UN_BRK_DE_URL,
            }
        )
        num, paras = None, []

    for line in _german_lines(pdf_path):
        s = " ".join(line.split())
        if not s:
            continue
        if _SECTION_RE.match(s):
            flush()
            in_protocol = True
            continue
        m = _ART_RE.match(s)
        if m and len(s) <= 90:
            flush()
            num = m.group(1)
            if m.group(2):
                paras.append(m.group(2).strip())
            continue
        if num is None or in_protocol:
            continue
        paras.append(s)
    flush()
    return articles


def fetch_and_normalize_un_brk_de() -> Dict[str, Any]:
    """Download the BGBl German UN-BRK, normalize it, and return the manifest entry."""
    pdf_path, raw_sha = _fetch(UN_BRK_DE_URL, RAW_PATH)
    articles = parse_un_brk_de(pdf_path)
    if len(articles) < 40:
        raise RuntimeError(f"UN-BRK German segmentation produced only {len(articles)} articles")

    doc = {
        "instrument_id": "CRPD_DE",
        "abbreviation": "UN-BRK",
        "title_de": "Uebereinkommen ueber die Rechte von Menschen mit Behinderungen (amtliche deutsche Uebersetzung)",
        "title_en": "Convention on the Rights of Persons with Disabilities (official German translation)",
        "jurisdiction": "UN",
        "norm_rank": "FEDERAL_STATUTE_CONSTITUTIONAL_INTERPRETATION_GUIDE",
        "source_provider": "Bundesgesetzblatt 2008 Teil II Nr. 35, S. 1419 (amtliche deutsche Uebersetzung, PDF der Vereinten Nationen)",
        "source_url": UN_BRK_DE_URL,
        "raw_sha256": raw_sha,
        "raw_path": os.path.relpath(RAW_PATH, CORPUS_DIR),
        "total_articles": len(articles),
        "articles": articles,
    }
    payload = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "wb") as fh:
        fh.write(payload)
    return {
        "path": os.path.join("appellate_statutory_json", "crpd_de.json"),
        "sha256": sha256_bytes(payload),
        "total_articles": doc["total_articles"],
    }


def main() -> None:
    print(json.dumps(fetch_and_normalize_un_brk_de(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
