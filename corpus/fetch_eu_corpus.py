"""EU-Grundrechte-, Datenschutz-, Sozial- und Digitalrecht aus dem amtlichen
EU-Publikationsbüro (Publications Office Cellar) beziehen und normalisieren.

Quellen (alle HTTP 200, deutschsprachige amtliche XHTML-Fassung):
- Charta der Grundrechte der EU (ABl. C 2016/202)
- EUV (ABl. C 2016/202)
- DSGVO (EU) 2016/679
- JI-Richtlinie (EU) 2016/680 (Datenschutz Strafverfolgung)
- ePrivacy-Richtlinie 2002/58/EG
- Digital Services Act (EU) 2022/2065
- EU AI Act (EU) 2024/1689 (Volltext)

Erzeugt `corpus/eu_de_json/<slug>.json` plus `corpus/eu_de_manifest.json`
mit SHA-256-Digests über Roh- und Normalisierungsartefakte.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional

from corpus.fetch_legal_corpus import BASE_DIR, sha256_bytes

RAW_DIR = os.path.join(BASE_DIR, "raw", "eu")
JSON_DIR = os.path.join(BASE_DIR, "eu_de_json")

# Article ids must follow the convention the case-law norm index uses, or a norm
# cited in a judgment can never be resolved against the statute text.
NORM_PREFIX_OVERRIDES: Dict[str, str] = {
    "EU_GRCH": "GRCH",
    "EU_EUV": "EUV",
}


def _norm_prefix(instrument_id: str) -> str:
    return NORM_PREFIX_OVERRIDES.get(instrument_id, instrument_id)
MANIFEST_PATH = os.path.join(BASE_DIR, "eu_de_manifest.json")

_UA = {
    "User-Agent": "code-as-law-eu-corpus/1.0 (research; official EU publications office)",
    "Accept": "application/xhtml+xml,text/html;q=0.9",
    "Accept-Language": "de",
}

# (slug, instrument_id, abbreviation, title_de, title_en, norm_rank, cellar_url, celex)
EU_SOURCES: List[Dict[str, str]] = [
    {
        "slug": "eu_grch",
        "instrument_id": "EU_GRCH",
        "abbreviation": "GRCh",
        "title_de": "Charta der Grundrechte der Europäischen Union",
        "title_en": "Charter of Fundamental Rights of the European Union",
        "norm_rank": "eu_primary_law",
        "url": "https://publications.europa.eu/resource/oj/JOC_2016_202_R_0002",
        "celex": "12016P/TXT",
    },
    {
        "slug": "eu_euv",
        "instrument_id": "EU_EUV",
        "abbreviation": "EUV",
        "title_de": "Vertrag über die Europäische Union (konsolidierte Fassung)",
        "title_en": "Treaty on European Union (consolidated)",
        "norm_rank": "eu_primary_law",
        "url": "https://publications.europa.eu/resource/oj/JOC_2016_202_R_0001",
        "celex": "12016M/TXT",
        "split_segments": [
            ("EU_EUV", "EUV", "Vertrag über die Europäische Union (konsolidierte Fassung)"),
            ("AEUV", "AEUV", "Vertrag über die Arbeitsweise der Europäischen Union (konsolidierte Fassung)"),
        ],
    },
    {
        "slug": "dsgvo",
        "instrument_id": "DSGVO",
        "abbreviation": "DSGVO",
        "title_de": "Datenschutz-Grundverordnung (EU) 2016/679",
        "title_en": "General Data Protection Regulation",
        "norm_rank": "eu_regulation",
        "url": "https://publications.europa.eu/resource/celex/32016R0679",
        "celex": "32016R0679",
    },
    {
        "slug": "ji_rl_2016_680",
        "instrument_id": "JI_RL_2016_680",
        "abbreviation": "JI-RL",
        "title_de": "Richtlinie (EU) 2016/680 (Datenschutz bei Strafverfolgung)",
        "title_en": "Law Enforcement Data Protection Directive",
        "norm_rank": "eu_directive",
        "url": "https://publications.europa.eu/resource/celex/32016L0680",
        "celex": "32016L0680",
    },
    {
        "slug": "eprivacy_2002_58",
        "instrument_id": "EPRIVACY",
        "abbreviation": "ePrivacy-RL",
        "title_de": "Richtlinie 2002/58/EG (Datenschutz elektronische Kommunikation)",
        "title_en": "ePrivacy Directive",
        "norm_rank": "eu_directive",
        "url": "https://publications.europa.eu/resource/celex/32002L0058",
        "celex": "32002L0058",
    },
    {
        "slug": "dsa_2022_2065",
        "instrument_id": "DSA",
        "abbreviation": "DSA",
        "title_de": "Verordnung (EU) 2022/2065 (Digital Services Act)",
        "title_en": "Digital Services Act",
        "norm_rank": "eu_regulation",
        "url": "https://publications.europa.eu/resource/celex/32022R2065",
        "celex": "32022R2065",
    },
    {
        "slug": "eu_ai_act_2024_1689",
        "instrument_id": "EU_AI_ACT",
        "abbreviation": "KI-VO",
        "title_de": "Verordnung (EU) 2024/1689 (KI-Verordnung / AI Act) — amtlicher Volltext",
        "title_en": "Artificial Intelligence Act",
        "norm_rank": "eu_regulation",
        "url": "https://publications.europa.eu/resource/celex/32024R1689",
        "celex": "32024R1689",
    },
]

_ART_HEAD_RE = re.compile(r"^Artikel\s+(\d+[a-z]?)$")
_ART_SUFFIX_RE = re.compile(r"^(?:Artikel|Article|Art\.)\s+(\d+[a-z]?)(?:\s|$)")


class _LinearBlockExtractor(HTMLParser):
    """Linear-time block/line extraction without regex backtracking."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: List[str] = []
        self._buf: List[str] = []
        self._skip_depth = 0

    def _flush(self) -> None:
        text = " ".join("".join(self._buf).split())
        if text:
            self.lines.append(text)
        self._buf = []

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        if tag in ("script", "style"):
            self._skip_depth += 1
            return
        if tag in ("p", "div", "tr", "li", "h1", "h2", "h3", "h4", "h5", "br", "td"):
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if tag in ("p", "div", "tr", "li", "h1", "h2", "h3", "h4", "h5", "td"):
            self._flush()

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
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


def extract_articles(html_text: str, prefix: str = "ART") -> List[Dict[str, Any]]:
    """Split an official EU legal act into articles (`Artikel N` + rubric + paragraphs).

    Some Cellar documents bundle several treaties (the consolidated EUV document also
    carries the AEUV). Contiguous ascending article runs are therefore treated as
    independent segments and returned keyed by segment, so no articles are mixed.
    """
    parser = _LinearBlockExtractor()
    parser.feed(html_text)
    lines = parser.lines

    starts: List[tuple] = []
    for idx, line in enumerate(lines):
        m = _ART_HEAD_RE.match(line)
        if m:
            starts.append((idx, m.group(1)))

    segments: List[List[tuple]] = []
    current: List[tuple] = []
    previous = 0
    for pos, num in starts:
        numeric = int(re.sub(r"\D", "", num) or 0)
        if current and numeric <= previous:
            segments.append(current)
            current = []
        current.append((pos, num))
        previous = numeric
    if current:
        segments.append(current)

    # Table-of-contents lines and annex lists produce many tiny runs; only real
    # treaty bodies form long ascending sequences.
    segments = [seg for seg in segments if len(seg) >= 10]

    out: List[Dict[str, Any]] = []
    for seg_idx, seg in enumerate(segments, start=1):
        for i, (pos, num) in enumerate(seg):
            end = seg[i + 1][0] if i + 1 < len(seg) else len(lines)
            block = lines[pos + 1 : end]
            rubric = block[0] if block and not block[0].startswith("(") else ""
            body = [ln for ln in (block[1:] if rubric else block) if len(ln) > 2]
            out.append(
                {
                    "id": f"{prefix}_Art_{num}",
                    "label": f"Artikel {num}",
                    "article_number": num,
                    "segment": seg_idx,
                    "title_de": rubric,
                    "paragraphs": body,
                    "text_de": "\n".join(body),
                }
            )
    return out


def fetch_instrument(spec: Dict[str, str]) -> Dict[str, Any]:
    """Download, hash and normalize one EU act; return (metadata, normalized doc)."""
    os.makedirs(RAW_DIR, exist_ok=True)
    raw_path = os.path.join(RAW_DIR, f"{spec['slug']}.xhtml")
    data = _fetch(spec["url"])
    with open(raw_path, "wb") as fh:
        fh.write(data)

    html_text = data.decode("utf-8", errors="replace")
    articles = extract_articles(html_text, prefix=_norm_prefix(spec["instrument_id"]))
    if not articles:
        raise RuntimeError(f"No articles extracted for {spec['slug']}")

    doc = {
        "instrument_id": spec["instrument_id"],
        "abbreviation": spec["abbreviation"],
        "title_de": spec["title_de"],
        "title_en": spec["title_en"],
        "jurisdiction": "EU",
        "language": "de",
        "norm_rank": spec["norm_rank"],
        "celex": spec["celex"],
        "source": {
            "url": spec["url"],
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "raw_file": os.path.relpath(raw_path, BASE_DIR),
            "raw_sha256": sha256_bytes(data),
            "raw_bytes": len(data),
        },
        "total_articles": len(articles),
        "articles": articles,
    }

    # A bundled consolidated-treaties document yields several ascending segments:
    # emit one instrument per segment so EUV and AEUV are never conflated.
    segments = sorted({art["segment"] for art in articles})
    if len(segments) > 1 and spec.get("split_segments"):
        docs: List[Dict[str, Any]] = []
        for seg_idx, (suffix_id, suffix_abbr, suffix_title) in enumerate(spec["split_segments"], start=1):
            seg_articles = [dict(a) for a in articles if a.get("segment") == seg_idx]
            if not seg_articles:
                continue
            for a in seg_articles:
                a.pop("segment", None)
                # Re-key onto the segment's own instrument so EUV and AEUV article
                # numbers never share an identifier.
                a["id"] = f"{_norm_prefix(suffix_id)}_Art_{a['article_number']}"
            docs.append(
                {
                    **doc,
                    "instrument_id": suffix_id,
                    "abbreviation": suffix_abbr,
                    "title_de": suffix_title,
                    "total_articles": len(seg_articles),
                    "articles": seg_articles,
                }
            )
        if docs:
            return docs

    for art in articles:
        art.pop("segment", None)
    return [doc]


def main() -> Dict[str, Any]:
    """Fetch every configured EU act, write JSON + manifest, return the manifest."""
    os.makedirs(JSON_DIR, exist_ok=True)
    entries: Dict[str, Any] = {}

    for spec in EU_SOURCES:
        docs = fetch_instrument(spec)
        for doc in docs:
            slug = spec["slug"]
            if len(docs) > 1:
                slug = doc["instrument_id"].lower()
            json_path = os.path.join(JSON_DIR, f"{slug}.json")
            payload = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
            with open(json_path, "wb") as fh:
                fh.write(payload)
            entries[slug] = {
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
        "provider": "Publications Office of the European Union (Cellar / EUR-Lex)",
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
                "instruments": {
                    slug: entry["total_articles"] for slug, entry in result["normalized_json"].items()
                },
            },
            indent=2,
            ensure_ascii=False,
        )
    )
