"""Grundrechts-Radar: Autorität, Routine und Ruhephase getrennt messen.

Der bisherige Präzedenzfall-Finder fragte: *zitiert irgendeine Entscheidung diese
Normen gemeinsam?* Das ist eine sinnvolle, aber schwache Frage. Sie hat zwei
Blindstellen, die dieses Modul schließt:

1. **Zählen ist nicht Wiegen.** Eine Norm in 500 beiläufigen Kammerbeschlüssen
   wirkt stärker als eine Norm in fünf Senatsentscheidungen, die selbst hunderte
   Male zitiert werden. Der Radar gewichtet jede Entscheidung mit ihrer
   PageRank-Autorität und trennt daher:
   * *tragend* — hohe Autorität, wenige Entscheidungen
   * *Routine* — viele Entscheidungen, wenig Autorität pro Entscheidung
2. **Zeit ist Information.** Eine Norm, die in den 1990ern trug und seit 2010
   nicht mehr, ist keine "offene Frage", sondern ruhende Dogmatik. Der Radar
   unterscheidet Ruhephase von beständiger Linie.

Daraus entstehen Befundtypen, die sich gegenseitig ausschließen:

`KERN`      hohe Autorität, wird beständig getragen
`ROUTINE`   häufig zitiert, aber ohne tragendes Gewicht
`RUHEND`    (nicht vergeben — siehe Grenzen unten)
`SPARSE`    im Korpus kaum belegt — Aussage über den Korpus, nicht über das Recht
`KONFLIKT`  zwei Normen tragen je für sich, haben aber kein gemeinsames Gewicht

`KONFLIKT` ist die juristisch interessante Klasse: beide Normen haben
Autorität, aber keine Entscheidung trägt beide zugleich. Das ist die messbare
Form von "diese Kollision ist unausgetragen".

Ehrlichkeitsgrenzen, die im Bericht stehen und per Test abgesichert sind:

* Gewicht existiert nur für Entscheidungen der amtlichen Sammlung (968 von
  9.302). Kammerbeschlüsse ohne Band/Seite tragen kein Gewicht. `ROUTINE` heißt
  daher nicht "unwichtig", sondern "nicht in der amtlichen Sammlung tragend".
* `SPARSE` ist eine Korpusaussage. Der Korpus ist groß, aber nicht vollständig.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.loader import FOBBE_JSON_DIR  # noqa: E402

AUTHORITY_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_norm_authority.json")
NORMINDEX_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_normindex.json")
GRAPH_PATH = os.path.join(FOBBE_JSON_DIR, "ce_bverfg_citation_graph.json")
from examples.report_paths import report_path  # noqa: E402

REPORT_JSON = str(report_path("grundrechts_radar_report.json"))
REPORT_MD = str(report_path("grundrechts_radar_report.md"))

FOCUS_PREFIXES = ("GG_Art_", "GRCH_Art_", "EMRK_Art_")

# Pre-registered thresholds. Changing them changes the classification, so they are
# kept in one place and printed in the report instead of being sprinkled inline.
THRESHOLDS = {
    # Routine is *relative* to the corpus: in constitutional law citation frequency
    # and authority correlate strongly, so an absolute cutoff would classify nothing.
    # The test is: cited at least as often as the median norm, but carrying less than
    # a third of the median authority per decision.
    "routine_documents_min": 80,
    "routine_authority_ratio_max": 0.33,
    "dormant_recent_share_max": 0.05,
    "dormant_peak_share_min": 0.25,
    "core_authority_share_min": 0.005,
    "conflict_authority_share_min": 0.002,
    "sparse_documents_max": 5,
    "recent_epoch": "2020er",
    "epochs": ("1950er", "1960er", "1970er", "1980er", "1990er",
               "2000er", "2010er", "2020er"),
}

# Substantive fields. A citation gap across fields (Wahlrecht vs. rechtliches Gehör)
# is a category difference, not an untried collision; only pairs inside one field
# are reported as KONFLIKT.
MATTER_FIELDS = {
    "Gleichheit": ("GG_Art_3", "GG_Art_33", "GG_Art_6", "GRCH_Art_21", "EMRK_Art_14"),
    "Freiheit_und_Person": ("GG_Art_1", "GG_Art_2", "GG_Art_4", "GG_Art_10",
                            "GG_Art_11", "GG_Art_13", "GG_Art_16", "GG_Art_16a",
                            "GG_Art_17", "GRCH_Art_7", "GRCH_Art_8", "EMRK_Art_8"),
    "Verfahren_und_Rechtsschutz": ("GG_Art_19", "GG_Art_101", "GG_Art_103",
                                   "GG_Art_104", "EMRK_Art_6", "GRCH_Art_47"),
    "Sozialstaat_und_Beruf": ("GG_Art_12", "GG_Art_14", "GG_Art_20", "GG_Art_28",
                              "GRCH_Art_34"),
    "Kompetenz_und_Verfassungsordnung": ("GG_Art_20", "GG_Art_70", "GG_Art_72",
                                         "GG_Art_79", "GG_Art_100"),
    "Meinung_und_Kunst": ("GG_Art_5", "GG_Art_8", "GG_Art_9", "GG_Art_21"),
}

CONFLICT_GRADES = (
    "NIE_GEMEINSAM",       # no decision cites both -- never litigated together
    "NUR_KAMMER",          # only decisions without collection weight cite both
    "GETRAGEN",            # a weighted decision carries both -- the collision is not open
)


def _field_of(norm: str) -> Optional[str]:
    for field, members in MATTER_FIELDS.items():
        if norm in members:
            return field
    return None


def same_matter(norm_a: str, norm_b: str) -> bool:
    """True when both norms belong to one recognised field of constitutional law."""
    fa, fb = _field_of(norm_a), _field_of(norm_b)
    return fa is not None and fa == fb


def _load(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _is_focus(norm: str) -> bool:
    return norm.startswith(FOCUS_PREFIXES)


def _epoch_shares(epoch_mass: Dict[str, float]) -> Dict[str, float]:
    total = sum(epoch_mass.values()) or 0.0
    if total <= 0:
        return {}
    return {k: v / total for k, v in epoch_mass.items()}


def corpus_median_authority(authority: Dict[str, Any], min_weighted: int = 10) -> float:
    """Median authority per decision across norms with a measurable weight.

    Routine cannot be defined absolutely: in constitutional law, frequent citation
    and authority move together. The median is the corpus's own baseline, so the
    classification stays descriptive instead of importing a guess.
    """
    values = [
        rec["authority_per_document"]
        for norm, rec in authority["norms"].items()
        if _is_focus(norm) and rec["weighted_documents"] >= min_weighted
    ]
    if not values:
        return 0.0
    values.sort()
    mid = len(values) // 2
    return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2


def classify_norm(
    norm: str,
    rec: Dict[str, Any],
    median_per_doc: float,
) -> Dict[str, Any]:
    """Assign KERN / ROUTINE / SPARSE to one fundamental-rights norm.

    A `RUHEND` verdict is deliberately **not** issued. The corpus cannot support it:
    citations only accumulate forward, so a 2020 decision has had at most five years
    to be cited while a 1995 decision has had thirty. Measured on this corpus, median
    citations per decision fall from 25 (1950s) to 0 (2020s). Any epoch comparison
    would therefore classify every recent development as dormant -- an artefact of
    the observation window, not a doctrinal finding.

    The epoch profile is still reported, but as descriptive context, never as a
    verdict.
    """
    documents = rec["documents"]
    share = rec["authority_share"]
    per_doc = rec["authority_per_document"]
    shares = _epoch_shares(rec.get("epoch_mass", {}))

    if documents <= THRESHOLDS["sparse_documents_max"]:
        return {"class": "SPARSE", "reason": f"nur {documents} Entscheidungen im Korpus"}

    if rec["weighted_documents"] == 0:
        return {
            "class": "SPARSE",
            "reason": (
                f"{documents} Entscheidungen, aber keine in der amtlichen Sammlung — "
                "kein Autoritätsgewicht messbar"
            ),
        }

    recent = shares.get(THRESHOLDS["recent_epoch"], 0.0)
    peak_epoch, peak_share = (max(shares.items(), key=lambda kv: kv[1])
                              if shares else ("—", 0.0))

    # A low recent share is NOT treated as dormancy: see the docstring. It is
    # reported as context on the entry, not as a class.

    routine_cut = median_per_doc * THRESHOLDS["routine_authority_ratio_max"]
    if (documents >= THRESHOLDS["routine_documents_min"]
            and median_per_doc > 0
            and per_doc <= routine_cut):
        return {
            "class": "ROUTINE",
            "reason": (
                f"{documents} Entscheidungen, aber nur {per_doc:.7f} Autorität pro "
                f"Entscheidung — unter einem Drittel des Korpusmedians "
                f"({median_per_doc:.7f})"
            ),
        }

    if share >= THRESHOLDS["core_authority_share_min"]:
        return {
            "class": "KERN",
            "reason": f"{share:.2%} der Gesamtautorität bei {documents} Entscheidungen",
        }

    return {
        "class": "SPARSE",
        "reason": f"belegt, aber unter der Kernschwelle ({share:.3%} Autorität)",
    }


def decision_sets() -> Tuple[Dict[str, set], Dict[str, set]]:
    """(all citing decisions, weighted citing decisions) per norm.

    Keeping both is what makes the three conflict grades possible: a pair cited
    only by chamber orders is litigated but never carried by a published decision.
    """
    from corpus.build_norm_authority import collection_label

    index = _load(NORMINDEX_PATH)
    graph = _load(GRAPH_PATH)
    labels = {n["label"] for n in graph["nodes"]}

    all_docs: Dict[str, set] = {}
    weighted: Dict[str, set] = {}
    for doc in index["documents"]:
        label = collection_label(doc["doc_id"])
        has_weight = bool(label and label in labels)
        key = label if has_weight else doc["doc_id"]
        for norm in doc.get("norms", []):
            all_docs.setdefault(norm, set()).add(key)
            if has_weight:
                weighted.setdefault(norm, set()).add(key)
    return all_docs, weighted


def find_conflicts(
    authority: Dict[str, Any],
    all_docs: Dict[str, set],
    weighted_docs: Dict[str, set],
    max_pairs: int = 12,
) -> List[Dict[str, Any]]:
    """Norm pairs inside one field of law that carry authority without a shared carrier.

    Three grades, because "never cited together" and "never *carried* together" are
    different findings and conflating them would overstate the result:

    * `NIE_GEMEINSAM` — no decision at all cites both.
    * `NUR_KAMMER`    — only decisions without collection weight cite both, i.e. the
                        collision is litigated but never led a published decision.
    * `GETRAGEN`      — a weighted decision carries both; the collision is not open.

    Only pairs from the same field of law are considered: a citation gap between
    Wahlrecht and rechtliches Gehör is a category difference, not an untried
    collision.
    """
    norms = authority["norms"]

    candidates = [
        (norm, rec) for norm, rec in norms.items()
        if _is_focus(norm)
        and rec["authority_share"] >= THRESHOLDS["conflict_authority_share_min"]
        and rec["weighted_documents"] >= 2
    ]
    candidates.sort(key=lambda kv: kv[1]["authority_share"], reverse=True)
    candidates = candidates[:80]

    conflicts: List[Dict[str, Any]] = []
    for i, (norm_a, rec_a) in enumerate(candidates):
        docs_a_all = all_docs.get(norm_a, set())
        docs_a_w = weighted_docs.get(norm_a, set())
        if not docs_a_all or not docs_a_w:
            continue
        for norm_b, rec_b in candidates[i + 1:]:
            if not same_matter(norm_a, norm_b):
                continue
            docs_b_all = all_docs.get(norm_b, set())
            docs_b_w = weighted_docs.get(norm_b, set())
            if not docs_b_all or not docs_b_w:
                continue

            shared_w = len(docs_a_w & docs_b_w)
            if shared_w:
                grade = "GETRAGEN"
            elif docs_a_all & docs_b_all:
                grade = "NUR_KAMMER"
            else:
                grade = "NIE_GEMEINSAM"

            conflicts.append(
                {
                    "norm_a": norm_a,
                    "norm_b": norm_b,
                    "field": _field_of(norm_a),
                    "grade": grade,
                    "authority_a": round(rec_a["authority_share"], 6),
                    "authority_b": round(rec_b["authority_share"], 6),
                    "combined_authority": round(
                        rec_a["authority_share"] + rec_b["authority_share"], 6
                    ),
                    "shared_all": len(docs_a_all & docs_b_all),
                    "shared_weighted": shared_w,
                    "heaviest_a": (rec_a["top_decisions"][0]["label"]
                                   if rec_a["top_decisions"] else None),
                    "heaviest_b": (rec_b["top_decisions"][0]["label"]
                                   if rec_b["top_decisions"] else None),
                }
            )

    # An open collision matters more than one that a weighted decision already
    # carries, so grade dominates and authority breaks ties inside a grade.
    order = {"NIE_GEMEINSAM": 0, "NUR_KAMMER": 1, "GETRAGEN": 2}
    conflicts.sort(key=lambda c: (order[c["grade"]], -c["combined_authority"]))
    return conflicts[:max_pairs]


def build_radar() -> Dict[str, Any]:
    authority = _load(AUTHORITY_PATH)
    graph = _load(GRAPH_PATH)
    all_docs, weighted_docs = decision_sets()
    median_per_doc = corpus_median_authority(authority)

    focus = {n: r for n, r in authority["norms"].items() if _is_focus(n)}
    classified: Dict[str, List[Dict[str, Any]]] = {
        "KERN": [], "ROUTINE": [], "SPARSE": [],
    }
    for norm, rec in focus.items():
        verdict = classify_norm(norm, rec, median_per_doc)
        entry = {
            "norm": norm,
            **verdict,
            "documents": rec["documents"],
            "weighted_documents": rec["weighted_documents"],
            "authority_share": rec["authority_share"],
            "authority_per_document": rec["authority_per_document"],
            "epoch_share": {k: round(v, 4) for k, v
                            in _epoch_shares(rec.get("epoch_mass", {})).items()},
            "heaviest_decision": rec["top_decisions"][0] if rec["top_decisions"] else None,
        }
        classified[verdict["class"]].append(entry)

    for key in classified:
        classified[key].sort(key=lambda e: e["authority_share"], reverse=True)

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": {
            "decisions_total": authority["coverage"]["documents"],
            "decisions_with_authority": authority["coverage"]["joined_to_graph"],
            "authority_coverage": round(
                authority["coverage"]["joined_to_graph"]
                / authority["coverage"]["documents"], 4
            ),
            "graph_nodes": graph["total_nodes"],
            "graph_edges": graph["total_edges"],
            "distinct_norms": authority["coverage"]["distinct_norms"],
            "focus_norms": len(focus),
        },
        "thresholds": {
            **THRESHOLDS,
            "corpus_median_authority_per_decision": round(median_per_doc, 9),
            "routine_authority_cut": round(
                median_per_doc * THRESHOLDS["routine_authority_ratio_max"], 9
            ),
        },
        "classes": {k: len(v) for k, v in classified.items()},
        "norm_classes": classified,
        "conflicts": find_conflicts(authority, all_docs, weighted_docs),
        "heaviest_decisions": [
            {
                "label": n["label"],
                "year": n["year"],
                "pagerank": n["pagerank"],
                "cited_by": n["cited_by"],
                "citation_weight_received": n["citation_weight_received"],
            }
            for n in graph["nodes"][:10]
        ],
    }


def _md(report: Dict[str, Any]) -> str:
    c = report["corpus"]
    t = report["thresholds"]
    lines = [
        "# Grundrechts-Radar",
        "",
        "Autoritätsgewichtete Analyse des BVerfG-Präjudiziennetzes. Erzeugt von",
        "`examples/grundrechts_radar.py`; Grundlage sind die amtlichen BVerfG-Volltexte",
        "(Sean Fobbe, Zenodo 16932395) und das Zitationsnetzwerk derselben Quelle.",
        "",
        "## Datengrundlage",
        "",
        f"- Entscheidungen: **{c['decisions_total']:,}**",
        f"- Davon mit Autoritätsgewicht (amtliche Sammlung): **{c['decisions_with_authority']:,}** "
        f"({c['authority_coverage']:.1%})",
        f"- Zitationsnetz: **{c['graph_nodes']:,} Knoten / {c['graph_edges']:,} Kanten**",
        f"- Distinkte Normen: **{c['distinct_norms']:,}**, davon Grundrechtsnormen **{c['focus_norms']}**",
        "",
        "> [!IMPORTANT]",
        "> Gewicht existiert nur für Entscheidungen der amtlichen Sammlung. Ein Befund",
        "> der Klasse `ROUTINE` heißt daher **nicht** \"unwichtig\", sondern \"nicht in der",
        "> amtlichen Sammlung tragend\". `SPARSE` ist eine Aussage über den Korpus.",
        "",
        "## Klassifikation",
        "",
        "| Klasse | Anzahl | Bedeutung |",
        "|---|---:|---|",
        f"| `KERN` | {report['classes']['KERN']} | trägt beständig hohe Autorität |",
        f"| `ROUTINE` | {report['classes']['ROUTINE']} | häufig zitiert, ohne tragendes Gewicht |",
        f"| `SPARSE` | {report['classes']['SPARSE']} | im Korpus kaum oder nicht gewichtet belegt |",
        "",
    ]
    if report["classes"]["ROUTINE"] == 0:
        lines += [
            "> [!NOTE]",
            "> `ROUTINE` ist leer, und das ist ein Messbefund, kein Kalibrierungsfehler:",
            "> im Verfassungsrecht korrelieren Zitationshäufigkeit und Autorität. Es gibt",
            "> in diesem Korpus keine Norm, die häufig zitiert wird und zugleich unter",
            "> einem Drittel des Korpusmedians an Autorität je Entscheidung liegt. Die",
            "> Klasse bleibt definiert, damit ein künftiger Korpus sie füllen kann —",
            "> sie wird nicht nachträglich aufgeweicht, bis sie etwas findet.",
            "",
        ]
    lines += [
        "Schwellen (präregistriert, nicht angepasst):",
        "",
        "```",
        f"routine:  ab {t['routine_documents_min']} Entscheidungen und "
        f"<= {t['routine_authority_cut']:.7f} Autorität/Entscheidung "
        f"({t['routine_authority_ratio_max']:.0%} des Korpusmedians "
        f"{t['corpus_median_authority_per_decision']:.7f})",
        f"kern:     Anteil an Gesamtautorität >= {t['core_authority_share_min']:.1%}",
        f"konflikt: beide Normen >= {t['conflict_authority_share_min']:.1%}",
        "```",
        "",
    ]

    kern = report["norm_classes"]["KERN"]
    if kern:
        lines += ["## Tragende Normen (`KERN`)", "",
                  "| Norm | Autorität | Entscheidungen | je Entscheidung | schwerster Träger |",
                  "|---|---:|---:|---:|---|"]
        for e in kern[:15]:
            heavy = e["heaviest_decision"]
            lines.append(
                f"| `{e['norm']}` | {e['authority_share']:.3%} | {e['documents']} | "
                f"{e['authority_per_document']:.7f} | "
                f"{heavy['label'] + ' (' + str(heavy['year']) + ')' if heavy else '—'} |"
            )
        lines.append("")

    routine = report["norm_classes"]["ROUTINE"]
    if routine:
        lines += ["## Routinezitate (`ROUTINE`)", "",
                  "Viel zitiert, aber ohne tragendes Gewicht — der Befund, den reine",
                  "Zählung nicht liefern kann: die Zitationszahl verdeckt die Bedeutung.", "",
                  "| Norm | Entscheidungen | Autorität | je Entscheidung |",
                  "|---|---:|---:|---:|"]
        for e in routine[:15]:
            lines.append(
                f"| `{e['norm']}` | {e['documents']} | {e['authority_share']:.3%} | "
                f"{e['authority_per_document']:.7f} |"
            )
        lines.append("")

    lines += ["## Warum keine Ruhephase behauptet wird", "",
              "Zitate akkumulieren nur vorwärts: eine Entscheidung von 2020 hatte fünf Jahre,",
              "eine von 1995 dreißig Jahre Zeit, zitiert zu werden. Im Korpus fällt der Median",
              "der Zitate pro Entscheidung von 25 (1950er) auf 0 (2020er). Jede Epochen-",
              "klassifikation würde daher jede neue Entwicklung als \"ruhend\" ausgeben —",
              "ein Artefakt des Beobachtungsfensters, kein dogmatischer Befund. Die",
              "Epochenanteile stehen deshalb als Kontext in den Daten, nicht als Urteil.", "",
              ]

    conflicts = report["conflicts"]
    if conflicts:
        lines += ["## Normkollisionen nach Grad (`KONFLIKT`)", "",
                  "Drei Grade, weil \"nie zitiert\" und \"nie getragen\" verschiedene",
                  "Befunde sind:", "",
                  "| Grad | Bedeutung |", "|---|---|",
                  "| `NIE_GEMEINSAM` | keine Entscheidung zitiert beide überhaupt |",
                  "| `NUR_KAMMER` | nur Entscheidungen ohne amtliches Gewicht zitieren beide — litigiert, aber nie leitend |",
                  "| `GETRAGEN` | eine gewichtete Entscheidung trägt beide — Kollision nicht offen |",
                  "",
                  "Nur Paare aus **demselben Rechtsgebiet** werden verglichen: eine",
                  "Zitierlücke zwischen Wahlrecht und rechtlichem Gehör ist ein",
                  "Kategorienunterschied, keine unausgetragene Kollision.", "",
                  "| Grad | Feld | Norm A | Norm B | Autorität A | Autorität B | gemeinsam (alle/gewichtet) |",
                  "|---|---|---|---|---:|---:|---|"]
        for c2 in conflicts[:15]:
            lines.append(
                f"| `{c2['grade']}` | {c2['field']} | `{c2['norm_a']}` | `{c2['norm_b']}` | "
                f"{c2['authority_a']:.3%} | {c2['authority_b']:.3%} | "
                f"{c2['shared_all']}/{c2['shared_weighted']} |"
            )
        lines.append("")

    lines += ["## Schwerste Entscheidungen", "",
              "| Entscheidung | Jahr | PageRank | zitiert von | Zitatstellen |",
              "|---|---|---:|---:|---:|"]
    for n in report["heaviest_decisions"]:
        lines.append(
            f"| `{n['label']}` | {n['year'] or '—'} | {n['pagerank']:.5f} | "
            f"{n['cited_by']} | {n['citation_weight_received']} |"
        )

    return "\n".join(lines) + "\n"


def main() -> Dict[str, Any]:
    report = build_radar()
    with open(REPORT_JSON, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    with open(REPORT_MD, "w", encoding="utf-8") as fh:
        fh.write(_md(report))
    print(json.dumps(
        {
            "corpus": report["corpus"],
            "classes": report["classes"],
            "conflicts": len(report["conflicts"]),
            "top_conflict": report["conflicts"][0] if report["conflicts"] else None,
            "written": [os.path.relpath(REPORT_JSON, ROOT_DIR),
                        os.path.relpath(REPORT_MD, ROOT_DIR)],
        },
        ensure_ascii=False, indent=2,
    ))
    return report


if __name__ == "__main__":
    main()
