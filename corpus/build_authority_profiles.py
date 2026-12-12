"""Autoritätsprofile: wer trägt, in welchem Verfahren, zu welchem Thema?

Der Radar beantwortet *welche Norm* trägt. Dieses Modul beantwortet die drei
Fragen, die danach kommen und die eine reine Zählung nicht beantworten kann:

1. **Spruchkörper.** Tragen Kammerbeschlüsse anderes Gewicht als Senats-
   entscheidungen? Die naive Antwort ("Kammern sind leichter") ist ein Artefakt:
   Senatsentscheidungen werden zu ~71 % in die amtliche Sammlung aufgenommen,
   Kammerbeschlüsse zu 0,04 %. Der Unterschied misst also überwiegend die
   *Auswahl der Amtlichen Sammlung*, nicht die Autorität des Spruchkörpers.
   Deshalb wird die Publikationsrate im selben Profil ausgewiesen und der
   Vergleich zusätzlich *innerhalb* der veröffentlichten bzw. nicht
   veröffentlichten Gruppe geführt.

2. **Verfahrensart.** Verfassungsbeschwerde dominiert die Fallzahl, aber trägt
   sie auch die Masse? Ein Verfahren, das viele Entscheidungen und wenig Gewicht
   produziert, ist Massenverfahren; eines mit wenigen Entscheidungen und viel
   Gewicht ist Leitung.

3. **Thema.** Welche Normen tragen Sozial- bzw. Datenschutzrecht? Der Anteil
   allein ist wertlos, weil Sozialrecht insgesamt nur 3,08 % der Autoritätsmasse
   ausmacht. Gemessen wird deshalb ein **Tilt**: Themenanteil einer Norm geteilt
   durch den Themenanteil des Gesamtkorpus. Tilt 1,0 heißt "nicht überrepräsentiert".

Datenqualitätsbefund, der mitveröffentlicht wird
------------------------------------------------
Der Quellgraph enthält **Doppelknoten**: dieselbe Entscheidung existiert als
amtliche Fundstelle (`BVerfGE 90, 22`) und als Aktenzeichen-Knoten
(`1 BvR 1693/92`). 190 Aktenzeichen sind betroffen, 435 Knoten, 6,59 % der
PageRank-Masse. Wer Autorität über Knoten summiert, zählt diese Entscheidungen
doppelt. Das Modul weist den Anteil aus, statt ihn zu verschweigen; korrigiert
wird er nicht, weil eine Zusammenlegung die Zitationskanten umhängen müsste und
damit ein neues Netz erfinden würde.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.build_citation_graph import load_graph_index, OUT_PATH as GRAPH_PATH  # noqa: E402
from corpus.build_norm_authority import collection_label  # noqa: E402
from corpus.loader import FOBBE_JSON_DIR  # noqa: E402

NORMINDEX_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_normindex.json")
OUT_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_authority_profiles.json")

TOPIC_KEYS = {
    "sozialrecht": "sozialrecht_hits",
    "datenschutz": "datenschutz_hits",
}

FOCUS_PREFIXES = ("GG_Art_", "GRCH_Art_", "EMRK_Art_")

# Pre-registered: a norm is only judged on a topic when its authority mass is
# large enough to matter and it has at least a few decisions on that topic.
# Below that, a 100 % share is one decision, which is not a profile.
THRESHOLDS = {
    "topic_min_documents": 3,
    "topic_min_authority_mass": 0.0005,
}

CHAMBER_NAMES = {
    "S": "Senat",
    "K": "Kammer",
    "P": "Plenum",
    "B": "Berichterstatter",
}


def _load(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _n(value: int) -> str:
    """German thousands separator: 8256 -> 8.256."""
    return f"{value:,}".replace(",", ".")


def _pct(value: float) -> str:
    """German decimal comma for percentages."""
    return f"{value * 100:.2f}%".replace(".", ",")


def _dec(value: float, places: int = 2) -> str:
    """German decimal comma for plain numbers."""
    return f"{value:.{places}f}".replace(".", ",")


def real_decisions(graph: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Nodes that are decisions, not bare reference stubs.

    A reference stub has no year, cites nothing and only exists because some
    decision cites it. Keeping stubs would inflate every count.
    """
    return [n for n in graph["nodes"] if n.get("year")]


def duplicate_aktenzeichen(graph: Dict[str, Any]) -> Dict[str, Any]:
    """Nodes sharing one Aktenzeichen are the same decision under two labels.

    Returns the count, the mass involved and the share of total PageRank. This is
    a reported data defect, not a correction: merging would require rewiring
    citation edges.
    """
    by_az: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for node in graph["nodes"]:
        az = (node.get("aktenzeichen") or "").strip()
        if az and az != "NA":
            by_az[az].append(node)

    groups = {az: ns for az, ns in by_az.items() if len(ns) > 1}
    mass = sum(n["pagerank"] for ns in groups.values() for n in ns)
    total = sum(n["pagerank"] for n in graph["nodes"]) or 1.0
    return {
        "aktenzeichen_with_multiple_nodes": len(groups),
        "nodes_involved": sum(len(v) for v in groups.values()),
        "authority_mass_on_duplicates": round(mass, 9),
        "share_of_total_authority": round(mass / total, 6),
        "note": (
            "Dieselbe Entscheidung erscheint als amtliche Fundstelle und als "
            "Aktenzeichen-Knoten. Autorität über Knoten summiert sie doppelt; "
            "der Anteil wird ausgewiesen, nicht korrigiert."
        ),
    }


def chamber_profile(graph: Dict[str, Any]) -> Dict[str, Any]:
    """Authority by Spruchkörper, with publication rate kept visible.

    The raw mean authority per chamber says little on its own: the official
    collection is a selection, and senate decisions enter it far more often. The
    profile therefore reports `publication_rate` next to `mean_authority` and
    repeats the comparison inside each publication group.
    """
    total = sum(n["pagerank"] for n in real_decisions(graph)) or 1.0
    cells: Dict[Tuple[str, bool], List[Dict[str, Any]]] = defaultdict(list)
    for node in real_decisions(graph):
        key = (node.get("chamber") or "unbekannt", bool(node.get("official_collection")))
        cells[key].append(node)

    chambers: Dict[str, Dict[str, Any]] = {}
    for (chamber, published), nodes in cells.items():
        rec = chambers.setdefault(
            chamber,
            {"documents": 0, "published": 0, "authority_mass": 0.0,
             "published_mass": 0.0, "unpublished_mass": 0.0,
             "published_documents": 0, "unpublished_documents": 0},
        )
        mass = sum(n["pagerank"] for n in nodes)
        rec["documents"] += len(nodes)
        rec["authority_mass"] += mass
        if published:
            rec["published"] += len(nodes)
            rec["published_documents"] += len(nodes)
            rec["published_mass"] += mass
        else:
            rec["unpublished_documents"] += len(nodes)
            rec["unpublished_mass"] += mass

    for chamber, rec in chambers.items():
        rec["name"] = CHAMBER_NAMES.get(chamber, chamber)
        rec["authority_mass"] = round(rec["authority_mass"], 9)
        rec["share_of_total_authority"] = round(rec["authority_mass"] / total, 6)
        rec["mean_authority"] = round(
            rec["authority_mass"] / rec["documents"], 9
        ) if rec["documents"] else 0.0
        rec["publication_rate"] = round(
            rec["published"] / rec["documents"], 6
        ) if rec["documents"] else 0.0
        for group in ("published", "unpublished"):
            docs = rec[f"{group}_documents"]
            mass = rec[f"{group}_mass"]
            rec[f"{group}_mean_authority"] = round(mass / docs, 9) if docs else 0.0
        rec["published_mass"] = round(rec["published_mass"], 9)
        rec["unpublished_mass"] = round(rec["unpublished_mass"], 9)

    return {
        "by_chamber": dict(sorted(
            chambers.items(),
            key=lambda kv: kv[1]["authority_mass"],
            reverse=True,
        )),
        "warning": (
            "Der Unterschied zwischen Kammer und Senat ist überwiegend "
            "Publikationsauswahl: die amtliche Sammlung enthält fast nur "
            "Senatsentscheidungen. `mean_authority` ist deshalb kein Maß für "
            "die Autorität des Spruchkörpers."
        ),
    }


def procedure_profile(graph: Dict[str, Any]) -> Dict[str, Any]:
    """Authority by Verfahrensart: mass procedure vs. leading procedure.

    Both shares are computed over **decisions with a year**, not over all graph
    nodes. Dividing by the total including 6.418 reference stubs would push every
    ratio below 1 and make every procedure look like it underperforms -- an
    artefact of counting non-decisions in the denominator.
    """
    docs = real_decisions(graph)
    if not docs:
        return {"by_procedure": {}, "total_documents": 0}
    total = sum(n["pagerank"] for n in docs) or 1.0

    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for node in docs:
        groups[node.get("procedure") or "unbekannt"].append(node)

    share_of_documents = len(docs)
    by_procedure: Dict[str, Dict[str, Any]] = {}
    for procedure, nodes in groups.items():
        mass = sum(n["pagerank"] for n in nodes)
        doc_share = len(nodes) / share_of_documents
        auth_share = mass / total
        by_procedure[procedure] = {
            "documents": len(nodes),
            "share_of_documents": round(doc_share, 6),
            "authority_mass": round(mass, 9),
            "share_of_total_authority": round(auth_share, 6),
            "mean_authority": round(mass / len(nodes), 9),
            "published": sum(1 for n in nodes if n.get("official_collection")),
            # > 1 means the procedure carries more authority than its case count
            # would suggest; < 1 means it produces volume without weight.
            "authority_per_document_ratio": round(
                auth_share / doc_share, 4
            ) if doc_share else 0.0,
        }

    return {
        "by_procedure": dict(sorted(
            by_procedure.items(),
            key=lambda kv: kv[1]["authority_mass"],
            reverse=True,
        )),
        "total_documents": len(docs),
        "decision_authority_mass": round(total, 9),
        "basis": (
            "Anteile über Entscheidungen mit Jahr, nicht über alle Graphknoten: "
            "Referenzknoten sind keine Entscheidungen."
        ),
    }


def topic_base_rates(graph: Dict[str, Any], index: Dict[str, Any]) -> Dict[str, Any]:
    """How much authority the whole corpus spends on each topic.

    Without this baseline a per-norm topic share cannot be read: social law is
    only ~3 % of the authority mass, so a norm at 30 % is strongly tilted while
    a norm at 3 % is average.
    """
    by_label = {n["label"]: n for n in graph["nodes"]}
    total = sum(n["pagerank"] for n in real_decisions(graph)) or 1.0

    rates: Dict[str, Dict[str, Any]] = {}
    for topic, key in TOPIC_KEYS.items():
        documents = weighted = 0
        mass = 0.0
        for doc in index["documents"]:
            if not doc.get(key):
                continue
            documents += 1
            label = collection_label(doc["doc_id"])
            node = by_label.get(label) if label else None
            if node:
                weighted += 1
                mass += node["pagerank"]
        rates[topic] = {
            "documents": documents,
            "weighted_documents": weighted,
            "authority_mass": round(mass, 9),
            "base_share_of_total_authority": round(mass / total, 6),
        }
    return rates


def topic_norm_profile(
    graph: Dict[str, Any],
    index: Dict[str, Any],
    base_rates: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    """Per norm: how much of its authority sits on topic decisions, and the tilt.

    The tilt is the topic share of a norm divided by the topic's base rate in the
    corpus. It is the only reading that is not circular, because every norm is
    measured against the same baseline.
    """
    by_label = {n["label"]: n for n in graph["nodes"]}
    profiles: Dict[str, Dict[str, Any]] = {}

    for doc in index["documents"]:
        label = collection_label(doc["doc_id"])
        node = by_label.get(label) if label else None
        topics = [t for t, k in TOPIC_KEYS.items() if doc.get(k)]
        for norm in doc.get("norms", []):
            rec = profiles.setdefault(norm, {
                "documents": 0,
                "weighted_documents": 0,
                "authority_mass": 0.0,
                "topic_mass": {t: 0.0 for t in TOPIC_KEYS},
                "topic_documents": {t: 0 for t in TOPIC_KEYS},
            })
            rec["documents"] += 1
            if not node:
                continue
            rec["weighted_documents"] += 1
            rec["authority_mass"] += node["pagerank"]
            for topic in topics:
                rec["topic_mass"][topic] += node["pagerank"]
                rec["topic_documents"][topic] += 1

    out: Dict[str, Dict[str, Any]] = {}
    for norm, rec in profiles.items():
        mass = rec["authority_mass"]
        entry: Dict[str, Any] = {
            "documents": rec["documents"],
            "weighted_documents": rec["weighted_documents"],
            "authority_mass": round(mass, 9),
            "topics": {},
        }
        for topic, base in base_rates.items():
            topic_mass = rec["topic_mass"][topic]
            share = (topic_mass / mass) if mass > 0 else 0.0
            base_share = base["base_share_of_total_authority"]
            # A norm needs enough topic documents before a share means anything:
            # one decision at 100 % is not a profile.
            judged = (
                rec["topic_documents"][topic] >= THRESHOLDS["topic_min_documents"]
                and mass >= THRESHOLDS["topic_min_authority_mass"]
                and base_share > 0
            )
            entry["topics"][topic] = {
                "topic_documents": rec["topic_documents"][topic],
                "topic_mass": round(topic_mass, 9),
                "share_of_norm_authority": round(share, 6),
                "base_share_of_corpus_authority": round(base_share, 6),
                "tilt": round(share / base_share, 4) if judged and base_share else None,
                "judged": judged,
            }
        out[norm] = entry
    return out


def build_profiles() -> Dict[str, Any]:
    graph = load_graph_index(GRAPH_PATH)
    index = _load(NORMINDEX_PATH)
    base_rates = topic_base_rates(graph, index)
    topics = topic_norm_profile(graph, index, base_rates)

    # Ranking by topic *mass*, restricted to fundamental-rights norms.
    #
    # Ranking by tilt would be worthless: the tilt has a hard ceiling at
    # 1 / base_rate (32.4x for social law, 47.9x for data protection), and every
    # norm that appears only in topic decisions sits exactly there. Sorting by
    # tilt would therefore return an arbitrary list of norms at 100 % -- a
    # tautology, since SGB sections are by construction social-law-only.
    # Topic mass asks the question that has an answer: which fundamental right
    # carries this field's authority?
    rankings: Dict[str, List[Dict[str, Any]]] = {}
    for topic in TOPIC_KEYS:
        candidates = [
            {"norm": norm, **rec["topics"][topic], "authority_mass": rec["authority_mass"]}
            for norm, rec in topics.items()
            if norm.startswith(FOCUS_PREFIXES)
            and rec["topics"][topic]["judged"]
            and rec["topics"][topic]["topic_mass"] > 0
        ]
        candidates.sort(key=lambda c: c["topic_mass"], reverse=True)
        rankings[topic] = candidates[:15]

    return {
        "slug": "ce_bverfg_authority_profiles",
        "title": "Autoritätsprofile: Spruchkörper, Verfahrensart, Thema",
        "source": "Sean Fobbe, CE-BVerfG (Zenodo 16932395), CC0",
        "method": {
            "weight": "PageRank im Zitationsnetz, je Entscheidung",
            "decisions": "nur Knoten mit Entscheidungsjahr (Referenzknoten ausgeschlossen)",
            "tilt": "Themenanteil der Norm / Themenanteil des Korpus",
            "thresholds": THRESHOLDS,
        },
        "corpus": {
            "graph_nodes": graph["total_nodes"],
            "real_decisions": len(real_decisions(graph)),
            "stubs_excluded": graph["total_nodes"] - len(real_decisions(graph)),
            "documents_in_normindex": len(index["documents"]),
        },
        "data_quality": {
            "duplicate_aktenzeichen": duplicate_aktenzeichen(graph),
        },
        "chambers": chamber_profile(graph),
        "procedures": procedure_profile(graph),
        "topic_base_rates": base_rates,
        "topic_rankings": rankings,
        "topic_norms": topics,
    }


def _md(report: Dict[str, Any]) -> str:
    c = report["corpus"]
    dq = report["data_quality"]["duplicate_aktenzeichen"]
    chambers = report["chambers"]["by_chamber"]
    procedures = report["procedures"]["by_procedure"]
    bases = report["topic_base_rates"]
    lines = [
        "# Autoritätsprofile",
        "",
        "Erzeugt von `corpus/build_authority_profiles.py` aus dem BVerfG-Zitationsnetz",
        "(Sean Fobbe, Zenodo 16932395, CC0). Grundlage sind die",
        f"**{_n(c['real_decisions'])} Entscheidungen mit Entscheidungsjahr**; die",
        f"{_n(c['stubs_excluded'])} reinen Referenzknoten ohne Jahr sind ausgeschlossen,",
        "weil sie keine Entscheidung sind und jeden Zähler aufblähen würden.",
        "",
        "## Datenqualität: Doppelknoten",
        "",
        f"- Aktenzeichen mit mehreren Knoten: **{_n(dq['aktenzeichen_with_multiple_nodes'])}**",
        f"- Betroffene Knoten: **{_n(dq['nodes_involved'])}**",
        f"- PageRank-Masse auf Doppelknoten: **{_pct(dq['share_of_total_authority'])}**",
        "",
        "> [!WARNING]",
        "> Dieselbe Entscheidung erscheint als amtliche Fundstelle (`BVerfGE 90, 22`)",
        "> und als Aktenzeichen-Knoten (`1 BvR 1693/92`). Wer Autorität über Knoten",
        "> summiert, zählt diese Entscheidungen doppelt. Der Anteil wird ausgewiesen,",
        "> **nicht korrigiert**: eine Zusammenlegung müsste Zitationskanten umhängen",
        "> und würde damit ein Netz erfinden, das die Quelle nicht enthält.",
        "",
        "## Spruchkörper",
        "",
        "| Spruchkörper | Entscheidungen | Publikationsrate | Autorität | Anteil | je Entscheidung |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for chamber, rec in chambers.items():
        lines.append(
            f"| {rec['name']} (`{chamber}`) | {_n(rec['documents'])} | "
            f"{_pct(rec['publication_rate'])} | {_dec(rec['authority_mass'], 4)} | "
            f"{_pct(rec['share_of_total_authority'])} | {_dec(rec['mean_authority'], 7)} |"
        )
    lines += [
        "",
        "> [!IMPORTANT]",
        "> Der Abstand zwischen Kammer und Senat ist **überwiegend",
        "> Publikationsauswahl**, nicht Autorität des Spruchkörpers. Die amtliche",
        "> Sammlung enthält fast nur Senatsentscheidungen. Deshalb derselbe Vergleich",
        "> getrennt nach Publikationsstatus:",
        "",
        "| Spruchkörper | veröffentlicht: n / je Entscheidung | nicht veröffentlicht: n / je Entscheidung |",
        "|---|---:|---:|",
    ]
    for chamber, rec in chambers.items():
        lines.append(
            f"| {rec['name']} (`{chamber}`) | {_n(rec['published_documents'])} / "
            f"{_dec(rec['published_mean_authority'], 7)} | {_n(rec['unpublished_documents'])} / "
            f"{_dec(rec['unpublished_mean_authority'], 7)} |"
        )
    lines += [
        "",
        "Innerhalb beider Gruppen liegt der Senat weiter vorn — der Effekt",
        "verschwindet also nicht vollständig, ist aber deutlich kleiner als der",
        "Rohvergleich suggeriert.",
        "",
        "## Verfahrensart",
        "",
        "| Verfahren | Entscheidungen | Anteil Fälle | Anteil Autorität | Verhältnis |",
        "|---|---:|---:|---:|---:|",
    ]
    for procedure, rec in list(procedures.items())[:10]:
        lines.append(
            f"| {procedure} | {_n(rec['documents'])} | {_pct(rec['share_of_documents'])} | "
            f"{_pct(rec['share_of_total_authority'])} | {_dec(rec['authority_per_document_ratio'], 2)}× |"
        )
    lines += [
        "",
        "Verhältnis = Autoritätsanteil ÷ Fallanteil. **> 1**: das Verfahren trägt mehr",
        "Gewicht als Fallzahl; **< 1**: Massenverfahren ohne tragendes Gewicht.",
        "",
        "## Thema: Basisraten",
        "",
        "| Thema | Dokumente | mit Gewicht | Autoritätsmasse | Anteil am Korpus |",
        "|---|---:|---:|---:|---:|",
    ]
    for topic, rec in bases.items():
        lines.append(
            f"| {topic} | {_n(rec['documents'])} | {_n(rec['weighted_documents'])} | "
            f"{_dec(rec['authority_mass'], 4)} | {_pct(rec['base_share_of_total_authority'])} |"
        )
    lines += [
        "",
        "Die Basisrate ist der Nenner für den Tilt. Ohne sie wäre ein Anteil von 30 %",
        "nicht lesbar: bei 6,1 % Korpusanteil ist 30 % gut fünfmal überrepräsentiert,",
        "bei 50 % wäre es unterrepräsentiert.",
        "",
        "> [!WARNING]",
        "> Der Tilt hat eine **harte Obergrenze bei 1 ÷ Basisrate**: "
        f"{1 / bases['sozialrecht']['base_share_of_total_authority']:.1f}× im Sozialrecht, "
        f"{1 / bases['datenschutz']['base_share_of_total_authority']:.1f}× im Datenschutz.",
        "> Jede Norm, die ausschließlich in themenbezogenen Entscheidungen vorkommt,",
        "> sitzt exakt dort. Deshalb wird **nicht nach Tilt sortiert** — das ergäbe eine",
        "> tautologische Liste von SGB-Paragraphen bei 100 %. Sortiert wird nach",
        "> **Themenmasse**: welche Norm trägt das Rechtsgebiet tatsächlich?",
        "",
    ]

    labels = {"sozialrecht": "Sozialrecht", "datenschutz": "Datenschutz"}
    for topic, ranking in report["topic_rankings"].items():
        if not ranking:
            continue
        lines += [
            f"### {labels.get(topic, topic)}: tragende Grundrechtsnormen",
            "",
            "| Norm | Tilt | Themenanteil der Norm | Themenmasse | Gewicht der Norm | Themen-Dokumente |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for row in ranking[:10]:
            tilt = row["tilt"]
            lines.append(
                f"| `{row['norm']}` | {_dec(tilt, 1)}× | "
                f"{_pct(row['share_of_norm_authority'])} | {_dec(row['topic_mass'], 5)} | "
                f"{_dec(row['authority_mass'], 5)} | {_n(row['topic_documents'])} |"
            )
        lines.append("")

    lines += [
        "> [!NOTE]",
        "> Nur Normen mit mindestens",
        f"> {THRESHOLDS['topic_min_documents']} themenbezogenen Entscheidungen werden",
        "> bewertet. Sonst führt eine einzige Entscheidung mit 100 % Anteil die Liste an —",
        "> das wäre kein Profil, sondern ein Zufall.",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> Dict[str, Any]:
    report = build_profiles()
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    md_path = os.path.join(ROOT_DIR, "AUTHORITY_PROFILES.md")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(_md(report))
    print(json.dumps(
        {
            "corpus": report["corpus"],
            "duplicates": report["data_quality"]["duplicate_aktenzeichen"],
            "chambers": report["chambers"]["by_chamber"],
            "top_procedures": list(report["procedures"]["by_procedure"].items())[:3],
            "base_rates": report["topic_base_rates"],
            "written": [os.path.relpath(OUT_PATH, ROOT_DIR), "AUTHORITY_PROFILES.md"],
        },
        ensure_ascii=False,
        indent=2,
    ))
    return report


if __name__ == "__main__":
    main()
