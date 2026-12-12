"""Norm-Autorität: welche Norm wird von den *tragenden* Entscheidungen getragen?

Der bisherige Normindex zählt Dokumente. Zählen ist blind gegenüber Gewicht: eine
Norm, die 500 Mal in beiläufigen Kammerbeschlüssen auftaucht, wirkt stärker als
eine Norm, die in fünf Senatsentscheidungen den Ausschlag gab, von denen jede
selbst hunderte Male zitiert wird.

Hier wird deshalb jede Entscheidung mit ihrer PageRank-Autorität aus dem
Zitationsnetz gewichtet. Das Ergebnis ist keine Meinung über die Norm, sondern
eine Messung darüber, wie viel Präjudiziengewicht an ihr hängt:

* `documents`               — wie oft die Norm zitiert wird (alt: reine Zählung)
* `authority_mass`          — Summe der PageRank-Gewichte ihrer Entscheidungen
* `authority_share`         — Anteil am Gesamtgewicht aller Entscheidungen
* `authority_per_document`  — durchschnittliches Gewicht pro Entscheidung
* `top_decisions`           — die schwersten Träger, mit Fundstelle und Jahr
* `epoch_profile`           — Gewicht nach Jahrzehnt (Ruhephase vs. beständige Linie)

Der Join läuft über die amtliche Fundstelle: `doc_id` endet bei Sammlungs-
Entscheidungen auf `..._<band>_<seite>`; das entspricht dem Graphknoten
`BVerfGE <band>, <seite>`. Der Join erreicht 968 Dokumente bzw. 964 distinkte
Fundstellen — das sind 964 von 965 Sammlungsentscheidungen im Graphen (99,9 %).
Die fehlende Fundstelle ist `BVerfGE 170, NA` (unvollständige Seitenangabe).
Kammerbeschlüsse ohne Band/Seite haben kein PageRank-Gewicht und werden als
`unweighted` ausgewiesen, nicht stillschweigend mit Gewicht 0 in die Summe gemischt.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.build_citation_graph import (  # noqa: E402
    OUT_PATH as GRAPH_PATH,
    load_graph_index,
)
from corpus.loader import FOBBE_JSON_DIR  # noqa: E402

NORMINDEX_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_normindex.json")
OUT_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_norm_authority.json")

# `..._<band>_<seite>` or `..._<band>_<seite>_1`, but never the `_NA_NA_NA` tail
# that marks a decision without an official collection reference.
_COLLECTION_RE = re.compile(r"_(\d{1,3})_(\d{1,5})(?:_\d+)?$")

FOCUS_PREFIXES = ("GG_Art_", "GRCH_Art_", "EMRK_Art_")


def collection_label(doc_id: str) -> Optional[str]:
    """`BVerfGE <band>, <seite>` for collection decisions, else None."""
    if doc_id.endswith("_NA"):
        return None
    m = _COLLECTION_RE.search(doc_id)
    if not m:
        return None
    band, seite = m.group(1), m.group(2)
    if band in ("0", "NA") or seite in ("0", "NA"):
        return None
    return f"BVerfGE {band}, {seite}"


def authority_weight_by_label(
    documents: List[Dict[str, Any]],
    by_label: Dict[str, Dict[str, Any]],
) -> Dict[str, float]:
    """PageRank weight per collection label, counted **once** per label.

    Four labels in the 2025-09 corpus carry two documents each: a Berichtigung or
    a Plenums-Anrufung filed under the same official reference. Adding the weight
    once per document would count the same decision twice, inflating its
    authority by 0.025 % of the corpus. The rule is: one label, one weight.
    """
    weights: Dict[str, float] = {}
    for doc in documents:
        label = collection_label(doc["doc_id"])
        if not label or label not in by_label:
            continue
        weights.setdefault(label, float(by_label[label]["pagerank"]))
    return weights


def documents_per_label(documents: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Labels carried by more than one document — reported, not silently merged."""
    grouped: Dict[str, List[str]] = {}
    for doc in documents:
        label = collection_label(doc["doc_id"])
        if label:
            grouped.setdefault(label, []).append(doc["doc_id"])
    return {k: v for k, v in grouped.items() if len(v) > 1}


def _decade(year: Optional[str]) -> str:
    if not year or not str(year).isdigit():
        return "unbekannt"
    return f"{year[:3]}0er"


def build_norm_authority() -> Dict[str, Any]:
    with open(NORMINDEX_PATH, "r", encoding="utf-8") as fh:
        index = json.load(fh)
    graph = load_graph_index(GRAPH_PATH)
    by_label = {n["label"]: n for n in graph["nodes"]}

    total_pagerank = sum(n["pagerank"] for n in graph["nodes"]) or 1.0

    norms: Dict[str, Dict[str, Any]] = {}
    joined = unweighted = 0
    unmatched: List[str] = []
    # One weight per collection label: a shared reference must not count twice.
    weight_of_label = authority_weight_by_label(index["documents"], by_label)
    weighted_labels: set = set()

    for doc in index["documents"]:
        label = collection_label(doc["doc_id"])
        node = by_label.get(label) if label else None
        weight = weight_of_label.get(label, 0.0) if node else 0.0
        # A second document on the same official reference is still indexed by
        # norm (its citations are real), but it must not add PageRank again.
        contributes_weight = bool(node) and label not in weighted_labels
        if contributes_weight:
            weighted_labels.add(label)
        if node:
            joined += 1
        else:
            unweighted += 1
            if label and len(unmatched) < 20:
                unmatched.append(label)

        for norm in doc.get("norms", []):
            rec = norms.setdefault(
                norm,
                {
                    "documents": 0,
                    "weighted_documents": 0,
                    "authority_mass": 0.0,
                    "sozialrecht_documents": 0,
                    "datenschutz_documents": 0,
                    "epoch_mass": {},
                    "top_decisions": [],
                },
            )
            rec["documents"] += 1
            if doc.get("sozialrecht_hits"):
                rec["sozialrecht_documents"] += 1
            if doc.get("datenschutz_hits"):
                rec["datenschutz_documents"] += 1
            if contributes_weight:
                rec["weighted_documents"] += 1
                rec["authority_mass"] += weight
                decade = _decade(node.get("year"))
                rec["epoch_mass"][decade] = rec["epoch_mass"].get(decade, 0.0) + weight
                rec["top_decisions"].append(
                    {
                        "label": node["label"],
                        "year": node.get("year"),
                        "pagerank": round(weight, 12),
                        "cited_by": node["cited_by"],
                    }
                )

    for norm, rec in norms.items():
        rec["authority_mass"] = round(rec["authority_mass"], 12)
        rec["authority_share"] = round(rec["authority_mass"] / total_pagerank, 12)
        rec["authority_per_document"] = round(
            rec["authority_mass"] / rec["weighted_documents"], 12
        ) if rec["weighted_documents"] else 0.0
        rec["top_decisions"].sort(key=lambda x: x["pagerank"], reverse=True)
        rec["top_decisions"] = rec["top_decisions"][:5]
        rec["epoch_mass"] = {k: round(v, 12) for k, v in sorted(rec["epoch_mass"].items())}
        rec["share_of_documents"] = round(rec["documents"] / len(index["documents"]), 6)

    ranked = sorted(norms.items(), key=lambda kv: kv[1]["authority_mass"], reverse=True)

    focused = [(n, r) for n, r in ranked if n.startswith(FOCUS_PREFIXES)][:40]
    focus_ranks = [
        {
            "rank": i + 1,
            "norm": norm,
            **{
                k: rec[k]
                for k in (
                    "documents", "weighted_documents", "authority_mass",
                    "authority_share", "authority_per_document",
                )
            },
            "top_decisions": rec["top_decisions"][:3],
        }
        for i, (norm, rec) in enumerate(focused)
    ]

    return {
        "slug": "ce_bverfg_norm_authority",
        "title": "PageRank-gewichtete Norm-Autorität im BVerfG-Präjudiziennetz",
        "method": {
            "weight": "PageRank der tragenden Entscheidung im Zitationsnetz",
            "join": "amtliche Fundstelle (BVerfGE band, seite) aus der doc_id",
            "direction": "Zitierende Entscheidung -> zitierte Entscheidung",
            "note": (
                "Kammerbeschlüsse ohne amtliche Fundstelle tragen kein Gewicht und "
                "werden als unweighted ausgewiesen, nicht als Gewicht 0 verbucht. "
                "Gewicht wird je Fundstelle genau einmal gezählt, auch wenn zwei "
                "Dokumente dieselbe Fundstelle tragen."
            ),
        },
        "coverage": {
            "documents": len(index["documents"]),
            "joined_to_graph": joined,
            "weighted_labels": len(weighted_labels),
            "shared_labels": documents_per_label(index["documents"]),
            "unweighted": unweighted,
            "distinct_norms": len(norms),
            "graph_nodes": graph["total_nodes"],
            "graph_edges": graph["total_edges"],
            "unmatched_labels_sample": unmatched,
        },
        "norms": {norm: rec for norm, rec in ranked},
        "focus_ranking": focus_ranks,
    }


def main() -> Dict[str, Any]:
    result = build_norm_authority()
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False)
    print(json.dumps(
        {
            "coverage": result["coverage"],
            "top_norms_by_authority": [
                {"norm": r["norm"], "authority_mass": r["authority_mass"],
                 "documents": r["documents"], "per_doc": r["authority_per_document"]}
                for r in result["focus_ranking"][:8]
            ],
            "written": os.path.relpath(OUT_PATH, ROOT_DIR),
        },
        ensure_ascii=False, indent=2,
    ))
    return result


if __name__ == "__main__":
    main()
