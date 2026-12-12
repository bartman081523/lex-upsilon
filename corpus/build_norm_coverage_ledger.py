"""Volltext-Register: welche zitierte Norm hat einen Volltext im Korpus?

Das Problem, das dieses Modul löst, ist eine **Namensdivergenz**, keine
inhaltliche Lücke. Zwei Beispiele aus dem gemessenen Bestand:

    Fobbe-Index zitiert        Korpus hat                  Grund
    BGB_Sec_1666               BGB_FAM_Sec_1666            Buch 4 liegt als Auszug vor
    SGB\\nVI_Sec_63             SGB_VI_Sec_63               Zeilenumbruch im Zitat

Wer beide Formen nicht zusammenführt, meldet eine Lücke, die keine ist, und
lädt im Zweifel ein Gesetz ein zweites Mal herunter. Dieses Register macht den
Namen zu einer expliziten, prüfbaren Abbildung.

Zwei Ebenen, bewusst getrennt:

1. `canonical_norm_id()` — rein syntaktische Normalisierung (Whitespace,
   Unterstriche). Sie darf nur umformen, was offensichtlich dasselbe ist.
2. `ALIASES` — inhaltliche Gleichsetzungen, die eine Entscheidung brauchen und
   deshalb hier einzeln aufgeführt und begründet werden. Sie sind *keine*
   Normalisierung: `BGB_FAM` und `BGB` sind zwei verschiedene Instrumente im
   Korpus, auch wenn derselbe Paragraph gemeint ist.

Das Register behauptet nichts über Abdeckung im Rechtssinn. Es sagt nur: für
diese zitierte Norm liegt im Haus ein Text vor, und zwar unter diesem Schlüssel.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from corpus.build_bverfg_norm_index import canonical_norm_id  # noqa: E402
from corpus.loader import (  # noqa: E402
    APPELLATE_STATUTORY_JSON_DIR,
    DE_SOCIAL_JSON_DIR,
    EU_JSON_DIR,
    STATUTORY_JSON_DIR,
    UN_EXPANDED_JSON_DIR,
)

SUPPLEMENTAL_JSON_DIR = os.path.join(ROOT_DIR, "corpus", "supplemental_json")
SEED_JSON_DIR = os.path.join(ROOT_DIR, "corpus", "json")

OUT_PATH = os.path.join(ROOT_DIR, "corpus", "norm_coverage_ledger.json")

# Instrument directories that hold primary law (not case law, not DSL exports).
PRIMARY_DIRS: Tuple[str, ...] = (
    SEED_JSON_DIR,
    STATUTORY_JSON_DIR,
    APPELLATE_STATUTORY_JSON_DIR,
    DE_SOCIAL_JSON_DIR,
    EU_JSON_DIR,
    UN_EXPANDED_JSON_DIR,
    SUPPLEMENTAL_JSON_DIR,
)

# Content-based aliases: the cited id names a norm whose text exists under a
# different instrument key. Each entry needs a reason, because an alias that is
# wrong silently reports coverage that does not exist.
ALIASES: Dict[str, str] = {
    # BGB Buch 4 (Familienrecht, §§ 1297-1888) is stored as its own instrument so
    # that the family-law DSL exports and their 491-paragraph expectations keep
    # working. A citation to `BGB_Sec_1666` is therefore satisfied by the stored
    # id `BGB_FAM_Sec_1666`. The mapping is cited family -> stored family.
    "BGB": "BGB_FAM",
}

# Prefix used in a stored article id -> instrument key it belongs to.
_INSTRUMENT_OF_PREFIX = {
    "BGB_FAM": "bgb_fam",
    "BGB": "bgb",
    "STPO": "stpo",
    "RVG": "rvg",
    "GKG": "gkg_2004",
}


def _iter_primary_documents() -> List[Dict[str, Any]]:
    """Every primary-law instrument in the corpus, with its slug and path."""
    docs: List[Dict[str, Any]] = []
    for directory in PRIMARY_DIRS:
        if not os.path.isdir(directory):
            continue
        for name in sorted(os.listdir(directory)):
            if not name.endswith(".json") or name == "index.json":
                continue
            path = os.path.join(directory, name)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    doc = json.load(fh)
            except (json.JSONDecodeError, OSError):
                continue
            if not isinstance(doc, dict) or not isinstance(doc.get("articles"), list):
                continue
            docs.append(
                {
                    "slug": name[:-5],
                    "directory": os.path.relpath(directory, ROOT_DIR),
                    "instrument_id": doc.get("instrument_id"),
                    "total_articles": doc.get("total_articles", len(doc["articles"])),
                    "articles": doc["articles"],
                }
            )
    return docs


def build_volltext_ids() -> Dict[str, Set[str]]:
    """Map instrument slug -> set of article ids it actually contains."""
    out: Dict[str, Set[str]] = {}
    for doc in _iter_primary_documents():
        ids = {
            a["id"]
            for a in doc["articles"]
            if isinstance(a, dict) and isinstance(a.get("id"), str)
        }
        if ids:
            out.setdefault(doc["slug"], set()).update(ids)
    return out


def available_ids() -> Set[str]:
    """All article ids present in the corpus, canonicalised."""
    ids: Set[str] = set()
    for values in build_volltext_ids().values():
        ids.update(values)
    return ids


def _canonicalise_stored(article_id: str) -> str:
    """Stored ids are already clean, but aliasing happens on the family prefix."""
    return article_id


def resolve(cited_norm: str, present: Set[str]) -> Optional[str]:
    """Return the stored id that carries `cited_norm`, or None.

    Resolution order, each step strictly weaker than the previous one:

    1. exact match — the citation already uses the corpus form;
    2. canonical form — whitespace/underscore differences only;
    3. alias — the family is stored under another instrument key. The numeric
       part must match exactly; an alias never invents a paragraph.
    """
    if cited_norm in present:
        return cited_norm

    canon = canonical_norm_id(cited_norm)
    if canon in present:
        return canon

    family, sep, rest = canon.partition("_")
    target = ALIASES.get(family)
    if not target or not sep:
        return None

    # The alias target is the *stored* family prefix. In the corpus it appears in
    # two forms: as a single segment (`BGB_FAM`) or as a family whose stored id
    # starts with it. Both are accepted, but the numeric tail must match exactly.
    stored_family, stored_sep, stored_rest = target.partition("_")
    for candidate in present:
        c_family, c_sep, c_rest = candidate.partition("_")
        if not c_sep or c_family != stored_family:
            continue
        # Rebuild the tail after the first segment and compare with the target's
        # tail plus the cited remainder (`FAM` + `Sec_1666` vs `Sec_1666`).
        candidate_tail = c_rest
        if stored_sep:
            if not candidate_tail.startswith(f"{stored_rest}_"):
                continue
            candidate_tail = candidate_tail[len(stored_rest) + 1:]
        if candidate_tail == rest:
            return candidate
    return None


def build_ledger(norm_index: Dict[str, Any]) -> Dict[str, Any]:
    """Coverage ledger for every cited norm: present, resolvable, or missing."""
    present = available_ids()
    cited: Dict[str, List[str]] = norm_index["norm_index"]

    present_cited = 0
    alias_cited = 0
    missing: Dict[str, int] = {}
    missing_citations = 0
    total_citations = 0
    alias_hits: Dict[str, str] = {}

    per_instrument: Dict[str, int] = {}
    for cid in cited:
        family = cid.split("_Sec")[0].split("_Art")[0]
        per_instrument[family] = per_instrument.get(family, 0) + len(cited[cid])

    for norm, docs in cited.items():
        total_citations += len(docs)
        hit = resolve(norm, present)
        if hit is None:
            missing[norm] = len(docs)
            missing_citations += len(docs)
        elif hit != norm and hit != canonical_norm_id(norm):
            alias_cited += 1
            alias_hits[norm] = hit
        else:
            present_cited += 1

    instruments = _iter_primary_documents()
    return {
        "slug": "norm_coverage_ledger",
        "title": "Volltext-Abdeckung der im BVerfG-Korpus zitierten Normen",
        "method": {
            "cited_norms": "distinkte Norm-IDs aus dem BVerfG-Normindex",
            "resolved": "exakt, kanonisch oder über einen Alias im Volltextkorpus",
            "note": (
                "Deckt Namensdivergenzen auf, keine Rechtslage. Eine fehlende "
                "Norm heißt: kein Volltext im Haus, nicht: nicht existent."
            ),
            "aliases": ALIASES,
        },
        "corpus": {
            "instruments": len(instruments),
            "articles": sum(d["total_articles"] for d in instruments),
            "instrument_list": {d["slug"]: d["total_articles"] for d in instruments},
        },
        "coverage": {
            "cited_norms": len(cited),
            "resolved_exact_or_canonical": present_cited,
            "resolved_via_alias": alias_cited,
            "missing_norms": len(missing),
            "missing_share": round(len(missing) / len(cited), 6) if cited else 0.0,
            "citations_total": total_citations,
            "citations_missing": missing_citations,
            "citations_missing_share": (
                round(missing_citations / total_citations, 6) if total_citations else 0.0
            ),
        },
        "alias_resolutions": dict(sorted(alias_hits.items())[:50]),
        "missing_by_instrument": dict(
            sorted(
                {
                    fam: sum(
                        n for norm, n in missing.items()
                        if norm.split("_Sec")[0].split("_Art")[0] == fam
                    )
                    for fam in {m.split("_Sec")[0].split("_Art")[0] for m in missing}
                }.items(),
                # Tiebreak nach Name: bei Gleichstand entschied sonst die
                # Set-Reihenfolge und der Ledger diffte ohne inhaltliche Änderung.
                key=lambda kv: (-kv[1], kv[0]),
            )
        ),
        "missing_top": dict(sorted(missing.items(), key=lambda kv: (-kv[1], kv[0]))[:40]),
    }


def main() -> Dict[str, Any]:
    with open(
        os.path.join(ROOT_DIR, "corpus", "fobbe_json", "ce_bverfg_normindex.json"),
        "r",
        encoding="utf-8",
    ) as fh:
        norm_index = json.load(fh)
    ledger = build_ledger(norm_index)
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2, ensure_ascii=False)
    print(json.dumps(
        {
            "coverage": ledger["coverage"],
            "corpus": {k: v for k, v in ledger["corpus"].items() if k != "instrument_list"},
            "written": os.path.relpath(OUT_PATH, ROOT_DIR),
        },
        indent=2,
        ensure_ascii=False,
    ))
    return ledger


if __name__ == "__main__":
    main()
