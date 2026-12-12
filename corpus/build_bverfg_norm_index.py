"""Normzitations-Index aus den amtlichen BVerfG-Volltexten (Sean Fobbe CE-BVerfG).

Der Metadaten-Datensatz enthält nur Tenor/Beschlussformel und damit kaum
Normzitate. Für die empirische Dichtemessung ("wie oft hat das BVerfG zu
Norm X entschieden?") wird deshalb der Volltext-Datensatz ausgewertet:

    CE-BVerfG_2025-09-22_DE_TXT_Datensatz.zip  (Zenodo 16932395)

Das ZIP wird gestreamt, jede Entscheidung gegen deutsche/europäische/
internationale Normzitate geparst und zu einem invertierten Index
`Norm -> [doc_id, ...]` verdichtet. Zusätzlich werden Themencluster
(Sozialrecht, Datenschutz) über Norm- und Stichworttreffer markiert.

Erzeugt `corpus/fobbe_json/ce_bverfg_normindex.json` und aktualisiert
`corpus/fobbe_manifest.json` (additiver Eintrag, keine Neuschreibung).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import urllib.request
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from corpus.fetch_legal_corpus import BASE_DIR

RAW_DIR = os.path.join(BASE_DIR, "raw", "fobbe")
JSON_DIR = os.path.join(BASE_DIR, "fobbe_json")
MANIFEST_PATH = os.path.join(BASE_DIR, "fobbe_manifest.json")

RECORD_ID = 16932395
ARCHIVE = "CE-BVerfG_2025-09-22_DE_TXT_Datensatz.zip"
SLUG = "ce_bverfg_normindex"

_UA = {"User-Agent": "code-as-law-fobbe-normindex/1.0 (research)"}

# Norm families we can attribute deterministically from a citation string.
# Alternation order matters: longest SGB/AEU numbers must come first, otherwise
# `SGB II` would be read as `SGB I` and `SGB XII` as `SGB X`.
#
# The trailing group `(?!\w)` is not cosmetic: without it, `§ 9 Abs. 4 GGBefG`
# matches the `GG` alternative and is filed as Art. 9 GG. Measured on the 2025-09
# corpus, 17 of 18 `§ 9 ... GG` hits were exactly this false positive. The same
# guard keeps `BVerfGG` from being read as `GG` and `InsO`/`SGG` apart.
_NORM_RE = re.compile(
    r"(?:Art\.?\s*(\d+[a-z]?)\s*(?:Abs\.?\s*\d+\s*)?"
    r"(GG|GRCh|GRCH|EMRK|AEUV|EUV|DSGVO|BDSG|TDDDG|TTDSG|UN-BRK|UNBRK|CRPD|ICCPR|ICESCR|CRC|CEDAW|CAT|ICERD)(?!\w))"
    r"|(?:§{1,2}\s*(\d+[a-z]?)\s*(?:Abs\.?\s*\d+\s*)?"
    r"(SGB\s*(?:XII|XI|X|IX|VIII|VII|VI|V|IV|III|II|I)|BGB|BDSG|TDDDG|TTDSG|DSGVO|BVerfGG|VwVfG|VwGO|SGG|ZPO|FamFG|AsylbLG|StPO|GG|IFG|GKG|RVG)(?!\w))"
)

# The Grundgesetz has articles, never paragraphs. A citation written "§ 103 GG"
# is a mislabelled article: the source texts contain that form, and without this
# guard it produces a parallel `GG_Sec_103` that double-counts the very same
# citation and, worse, looks like StPO § 103 in every join.
_PARAGRAPH_FAMILIES_WITHOUT_SECTIONS = frozenset({"GG", "GRCH", "EMRK"})

# Upper bound on the article number, where the bound is a fact about the
# instrument rather than a guess. The Grundgesetz ends at Art. 146. Without this
# guard a typo in the source text ("§ 349 Abs. 2 GG" where StPO is meant — the
# corpus contains four such cases) creates an article that cannot exist and
# silently joins against nothing.
_MAX_ARTICLE = {"GG": 146}

# Articles that once existed and were repealed. A decision from 1995 may cite
# Art. 74a or 75 GG and mean it; the citation is correct as of its time, so it
# must stay indexable. The current text no longer carries them (Föderalismus-
# reform I, BGBl. I S. 2034), and `§ 93c GG` is not a repealed article at all --
# it is BVerfGG § 93c mislabelled. Both facts are needed to decide this, so the
# repeal list is asserted here rather than inferred from the current article set.
#
# Sources: the official BMJ XML carries an explicit `(weggefallen)` norm node for
# 49, 59a, 74a/75 and 142a; for 90a, 106d, 106e and 125d the node is absent, but
# the articles were repealed by the same act (see SPEC.md, "Sechs fehlende
# GG-Artikel sind kein Korpusfehler"). Without this list, a legitimate historical
# citation silently drops out of the index and looks like an uncited norm.
_REPEALED_ARTICLES: Dict[str, frozenset] = {
    "GG": frozenset({"49", "59a", "74a", "75", "90a", "106d", "106e", "125d", "142a"}),
}


def _article_is_plausible(family: str, number: str) -> bool:
    """Reject an article number the instrument never had.

    An upper bound alone is too weak: `§ 93c Abs. 2 GG` (BVerfGG is meant) has a
    number well below 146, so a bound lets it through and invents an article the
    Grundgesetz never had. Where the corpus holds the instrument's full text, the
    guard therefore checks against the *actual* article set instead of a maximum.

    "Actual" means "in force today" plus "in force once". A repealed article stays
    legitimate for decisions handed down while it applied; only an article that
    never existed is a mislabel.
    """
    limit = _MAX_ARTICLE.get(family)
    if limit is None:
        return True
    digits = "".join(ch for ch in number if ch.isdigit())
    if not digits:
        return True
    if int(digits) > limit:
        return False
    if number in _REPEALED_ARTICLES.get(family, frozenset()):
        return True
    known = _known_article_numbers(family)
    if known is None:
        return True
    return number in known


_KNOWN_ARTICLES: Dict[str, Optional[Set[str]]] = {}


def _known_article_numbers(family: str) -> Optional[Set[str]]:
    """Article numbers the corpus actually holds for `family`, or None if unknown.

    Read from the normalized ``corpus/json/<slug>.json``; cached per process. A
    missing file is not an error — the bound in ``_MAX_ARTICLE`` stays the only
    guard then.
    """
    if family in _KNOWN_ARTICLES:
        return _KNOWN_ARTICLES[family]
    slug = {"GG": "gg"}.get(family)
    known: Optional[Set[str]] = None
    if slug:
        path = os.path.join(BASE_DIR, "json", f"{slug}.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
            known = {str(a.get("article_number")) for a in doc.get("articles", [])}
    _KNOWN_ARTICLES[family] = known
    return known

_NORM_CANON = {
    "GRCH": "GRCH", "GRCh": "GRCH",
    "UNBRK": "UN_BRK", "UN-BRK": "UN_BRK",
    "TTDSG": "TDDDG",
}

_SOCIAL_MARKERS = (
    "sgb ii", "sgb xii", "sgb viii", "sgb ix", "sgb x", "asylblg", "grundsicherung",
    "arbeitslosengeld", "sozialhilfe", "regelbedarf", "existenzminimum", "hartz",
    "aufstockung", "erwerbsminderung", "krankenversicherung", "pflegeversicherung",
    "rentenversicherung", "unfallversicherung", "sozialleistung", "sozialrecht",
)
_PRIVACY_MARKERS = (
    "dsgvo", "datenschutz", "personenbezogen", "vorratsdatenspeicherung", "bestandsdaten",
    "verkehrsdaten", "telekommunikationsgeheimnis", "informationelle selbstbestimmung",
    "volkszaehlung", "volkszählung", "bka-gesetz", "bundeskriminalamtgesetz", "staatstrojaner",
    "quellen-tkü", "online-durchsuchung", "rasterfahndung", "automatisierte kennzeichen",
)


def _fetch(url: str, timeout: int = 300) -> bytes:
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _record_file_url() -> str:
    data = json.loads(_fetch(f"https://zenodo.org/api/records/{RECORD_ID}", timeout=60).decode("utf-8"))
    for entry in data.get("files", []):
        if entry.get("key") == ARCHIVE:
            return (entry.get("links") or {}).get("self", "")
    raise RuntimeError(f"{ARCHIVE} not present in Zenodo record {RECORD_ID}")


def _doc_id_from_name(name: str) -> str:
    base = os.path.basename(name)
    return base[:-4] if base.lower().endswith(".txt") else base


def canonical_norm_id(raw: str) -> str:
    """Normalise a norm identifier to the corpus form `FAMILY_Sec_12` / `FAMILY_Art_12a`.

    The citation scanner is deliberately tolerant, so it can emit whitespace inside
    a family name: a text wraps "SGB
VI" across a line, and `\\s*` happily matches
    the newline. Left alone, that produces two identifiers for one norm --
    `SGB_VI_Sec_63` and `SGB\nVI_Sec_63` -- and splits its citations across both.
    Measured on the 2025-09 corpus: 60 such identifiers, 53 of them colliding with
    a correctly spelled twin.

    This function is the single place that decides what a norm id looks like.
    """
    text = raw.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = re.sub(r"\s+", " ", text).strip()
    # `SGB ___VIII` -> `SGB VIII`: the source sometimes has stray underscores.
    text = re.sub(r"^(SGB)[ _]+(?=[IVX])", r"\1_", text)
    text = text.replace("SGB ", "SGB_")
    text = re.sub(r"_+", "_", text)
    return text


def _scan_text(text: str) -> Set[str]:
    """Return the set of normalized norm identifiers cited in `text`."""
    found: Set[str] = set()
    for m in _NORM_RE.finditer(text):
        if m.group(2):
            fam = _NORM_CANON.get(m.group(2), m.group(2)).replace(" ", "_").upper()
            if not _article_is_plausible(fam, m.group(1)):
                continue
            found.add(canonical_norm_id(f"{fam}_Art_{m.group(1)}"))
        elif m.group(4):
            fam = _NORM_CANON.get(m.group(4), m.group(4)).replace(" ", "_").upper()
            if fam in _PARAGRAPH_FAMILIES_WITHOUT_SECTIONS:
                # "§ 103 GG" -> Art. 103 GG. Keeping the section form would
                # create a second identifier for one citation.
                if not _article_is_plausible(fam, m.group(3)):
                    continue
                found.add(canonical_norm_id(f"{fam}_Art_{m.group(3)}"))
            else:
                found.add(canonical_norm_id(f"{fam}_Sec_{m.group(3)}"))
    return found


def _classify(text: str) -> Dict[str, int]:
    low = text.lower()
    return {
        "sozialrecht_hits": sum(1 for k in _SOCIAL_MARKERS if k in low),
        "datenschutz_hits": sum(1 for k in _PRIVACY_MARKERS if k in low),
    }


def build_norm_index(max_docs: Optional[int] = None) -> Dict[str, Any]:
    """Stream the CE-BVerfG full-text archive into an inverted norm index.

    Uses the local archive when present: re-parsing a 66 MB archive must not
    depend on the network, and re-downloading would make every rebuild slower
    and less reproducible than the corpus deserves.
    """
    os.makedirs(RAW_DIR, exist_ok=True)
    archive_path = os.path.join(RAW_DIR, ARCHIVE)
    if os.path.exists(archive_path):
        with open(archive_path, "rb") as fh:
            data = fh.read()
    else:
        url = _record_file_url()
        data = _fetch(url)
        with open(archive_path, "wb") as fh:
            fh.write(data)

    inverted: Dict[str, List[str]] = {}
    documents: List[Dict[str, Any]] = []
    processed = 0

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in sorted(zf.namelist()):
            if not name.lower().endswith(".txt"):
                continue
            if max_docs is not None and processed >= max_docs:
                break
            raw = zf.read(name)
            text = raw.decode("utf-8", errors="replace")
            doc_id = _doc_id_from_name(name)
            norms = _scan_text(text)
            flags = _classify(text)
            for norm in sorted(norms):
                inverted.setdefault(norm, []).append(doc_id)
            documents.append(
                {
                    "doc_id": doc_id,
                    "norms": sorted(norms),
                    "chars": len(text),
                    **flags,
                }
            )
            processed += 1

    social_docs = [d for d in documents if d["sozialrecht_hits"] >= 3]
    privacy_docs = [d for d in documents if d["datenschutz_hits"] >= 3]

    normalized = {
        "slug": SLUG,
        "title": "CE-BVerfG — Normzitations- und Themenindex aus den Volltexten",
        "zenodo_record": RECORD_ID,
        "zenodo_url": f"https://zenodo.org/records/{RECORD_ID}",
        "archive": ARCHIVE,
        "archive_sha256": hashlib.sha256(data).hexdigest(),
        "archive_bytes": len(data),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_documents": len(documents),
        "total_distinct_norms": len(inverted),
        # Tiebreak nach Name: bei gleicher Trefferzahl entschied sonst die
        # Set-Reihenfolge aus `_scan_text` und der Index diffte ohne Inhaltsänderung.
        "norm_index": {
            k: v for k, v in sorted(inverted.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        },
        "sozialrecht_documents": [d["doc_id"] for d in social_docs],
        "datenschutz_documents": [d["doc_id"] for d in privacy_docs],
        "documents": documents,
    }
    json_path = os.path.join(JSON_DIR, f"{SLUG}.json")
    payload = json.dumps(normalized, indent=2, ensure_ascii=False).encode("utf-8")
    with open(json_path, "wb") as fh:
        fh.write(payload)

    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    manifest["artifacts"][SLUG] = {
        "title": normalized["title"],
        "path": os.path.relpath(json_path, BASE_DIR),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "archive": ARCHIVE,
        "archive_sha256": normalized["archive_sha256"],
        "archive_bytes": normalized["archive_bytes"],
        "total_rows": normalized["total_documents"],
        "total_nodes": 0,
        "total_edges": 0,
        "zenodo_record": RECORD_ID,
    }
    manifest["total_artifacts"] = len(manifest["artifacts"])
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)

    return {
        "total_documents": normalized["total_documents"],
        "total_distinct_norms": normalized["total_distinct_norms"],
        "sozialrecht_documents": len(social_docs),
        "datenschutz_documents": len(privacy_docs),
        "top_norms": list(normalized["norm_index"].items())[:10],
    }


if __name__ == "__main__":
    print(json.dumps(build_norm_index(), indent=2, ensure_ascii=False))
