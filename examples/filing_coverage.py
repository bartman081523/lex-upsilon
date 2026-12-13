"""Coverage of the identified gaps, measured per role instead of per directory.

The first version of this report had a defect that inverted its meaning: it ran
the probe over every file in the directory, so the *attacked decision* counted
as evidence that a gap was covered. Of course the Beschluss mentions §§ 1693,
1809 BGB -- it is the document that relies on them. The measure answered "does
this phrase appear anywhere?", not "has our side argued this point?".

This version fixes the semantics:

  * Coverage is only ever credited to `eigene_einreichung`. Our own filings are
    the only thing that can "cover" a gap, because the gap is a gap *in our
    argument*.
  * The attacked decision is measured separately and reported as `source_span`:
    the passage that gives rise to the gap. It is the object under review, never
    a source of cover.
  * The opponent's brief is reported as `opponent_span`. Where the opposing side
    already argues a point, our silence is more serious, not less.
  * A gap is `open` only if no own filing engages it. Phrases that occur only in
    the decision or the opponent's brief leave the gap open and are labelled
    `NUR_FREMD_BELEGT`, so the distinction cannot be lost again.

Output: `examples/filing_coverage_report.json`
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from corpus.loader import build_full_legal_context  # noqa: E402
from examples.document_intake import (  # noqa: E402
    ROLE_BESCHLUSS,
    ROLE_EIGENE_EINREICHUNG,
    ROLE_FREMDE_EINREICHUNG,
    HistoryRegistry,
    classify_document,
    order_decisions,
)
from examples.case_profile import load_profile  # noqa: E402
from examples.filing_audit import load_filings  # noqa: E402
from examples.rechtsherleitung import extract_norms  # noqa: E402

from examples.report_paths import REPORT_DIR  # noqa: E402

REPORT_PATH = REPORT_DIR / "filing_coverage_report.json"

# The gap catalogue is **data**, not code: it encodes one specific case. The
# synthetic profile is tracked and exercises the engine; a real case lives in a
# private profile under `examples_no_upload/profiles/` and is never published.
#
# `probes` are search strings; `requires` is the disjunction that decides
# coverage. A conjunction would mark a filing silent merely because it chose a
# synonym ("Augenschein" instead of "Ortsbesichtigung").
PROFILE: Dict[str, Any] = load_profile()
GAPS: List[Dict[str, Any]] = PROFILE["gaps"]


def _hits(text: str, probes: List[str]) -> List[str]:
    """Which probe patterns occur, as regexes (so `\b` and lookbehind work)."""
    return [p for p in probes if re.search(p, text, re.IGNORECASE)]


def _engages(text: str, requires: List[str]) -> bool:
    """OR-semantics over regexes: one matching pattern proves the point is argued.

    Plain substring search is not enough here. `aufenthaltsort` also matches
    "Hauptaufenthaltsort", and "Art. 3 Abs. 1 GG" appears in the filings for
    Waffengleichheit, not for the 2h/9h asymmetry. Patterns therefore carry word
    boundaries and a proximity rule where the argument needs both elements.
    """
    for r in requires:
        if isinstance(r, str):
            if re.search(r, text, re.IGNORECASE):
                return True
    return False


def _near(text: str, anchors: List[str], subjects: List[str], window: int = 700) -> Optional[str]:
    """A passage where an anchor and a subject appear within `window` characters.

    Used for arguments that need two elements together. "Art. 3 Abs. 1 GG" is
    argued in these filings -- but about equality of arms, not about the 2-hour
    versus 9-hour asymmetry. Only proximity distinguishes the two.
    """
    anchor_positions = []
    for a in anchors:
        for m in re.finditer(a, text, re.IGNORECASE):
            anchor_positions.append(m.start())
    if not anchor_positions:
        return None
    for s in subjects:
        for m in re.finditer(s, text, re.IGNORECASE):
            for pos in anchor_positions:
                if abs(pos - m.start()) <= window:
                    lo = max(0, min(pos, m.start()) - 120)
                    return " ".join(text[lo : max(pos, m.end()) + 160].split())
    return None


def _snippet(text: str, probes: List[str], width: int = 200) -> Optional[str]:
    """The earliest passage that shows the point, for later verification.

    `probes` are regexes, because the point often only shows in an inflected
    form ("Verfahrensbeiständin") or needs a boundary ("Hauptaufenthaltsort"
    must not count as "Aufenthaltsort").
    """
    best: Optional[Tuple[int, int]] = None
    for p in probes:
        m = re.search(p, text, re.IGNORECASE)
        if not m:
            continue
        if best is None or m.start() < best[0]:
            best = (m.start(), m.end())
    if best is None:
        return None
    lo = max(0, best[0] - 80)
    return " ".join(text[lo : best[1] + width].split())


def _evaluate(text: str, gap: Dict[str, Any]) -> Dict[str, Any]:
    """Apply whichever rule type the gap declares, and say which one fired.

    Three rule types exist because one is not enough:
      * `requires_all`   -- the argument needs every element at once.
      * `requires_near`  -- two elements must occur near each other.
      * `requires`       -- any one element suffices (OR).
    """
    if "requires_all" in gap:
        parts = gap["requires_all"]
        missing = [p for p in parts if not re.search(p, text, re.IGNORECASE)]
        return {
            "rule": "ALLE",
            "engaged": not missing,
            "evidence": None if missing else _snippet(text, [parts[0]], 260),
            "missing": missing,
        }

    if "requires_near" in gap:
        spec = gap["requires_near"]
        snip = _near(text, spec["anchors"], spec["subjects"], spec.get("window", 700))
        return {
            "rule": "PROXIMITAET",
            "engaged": snip is not None,
            "evidence": snip,
            "missing": [] if snip else ["Anker und Gegenstand nicht im selben Abschnitt"],
        }

    hit = _engages(text, gap.get("requires") or [])
    return {
        "rule": "ODER",
        "engaged": hit,
        "evidence": _snippet(text, gap["probes"], 260) if hit else None,
        "missing": [] if hit else gap.get("requires", []),
    }


def run_coverage(
    filings: Optional[Dict[str, str]] = None,
    write_reports: bool = True,
    gaps: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Run the coverage analysis and optionally persist the JSON report.

    `write_reports=False` exists for tests: a test run must not rewrite a tracked
    artefact merely because it carries a generation timestamp. A dirty working tree
    after `unittest discover` would mean the suite mutates the repository.

    `gaps` overrides the profile catalogue. The engine is profile-agnostic; the
    caller decides *which* catalogue to measure, so a test can drive it with the
    synthetic profile while a case run uses the private one.
    """
    catalog = GAPS if gaps is None else gaps
    if filings is None:
        filings = load_filings()

    ctx = build_full_legal_context()
    articles = ctx["articles_by_id"]

    docs: Dict[str, Dict[str, Any]] = {}
    for name, text in sorted(filings.items()):
        if not text.strip():
            continue
        role = classify_document(text)
        norms = extract_norms(text)
        docs[name] = {
            "role": role.role,
            "role_confidence": role.confidence,
            "chars": len(text),
            "norms_cited": len(norms),
            "norms_resolved": sum(1 for n in norms if n["norm_id"] in articles),
            "norms_unresolved": [n["label"] for n in norms if n["norm_id"] not in articles],
            "text": text,
        }

    own = [n for n, d in docs.items() if d["role"] == ROLE_EIGENE_EINREICHUNG]
    decision_docs = [n for n, d in docs.items() if d["role"] == ROLE_BESCHLUSS]
    opponent_docs = [n for n, d in docs.items() if d["role"] == ROLE_FREMDE_EINREICHUNG]

    if not own:
        raise RuntimeError("Keine eigene Einreichung erkannt — Coverage wäre bedeutungslos.")

    # A case can collect several decisions: first instance, then appeal. They are
    # not interchangeable. The oldest one is where a defect originates, so it keeps
    # supplying the source span; the newest one is what now governs the case, so a
    # point it has ruled on is no longer an open gap. Without the distinction the
    # engine reviews an outdated decision and reports settled points as open.
    decision_order = order_decisions({n: docs[n]["text"] for n in decision_docs})
    under_review = decision_order[-1] if decision_order else None
    # A decision cannot supersede itself, and with a single decision nothing is
    # decided that was not decided before: the object under review is also the
    # origin of the defect. So only decisions after the oldest one are candidates
    # -- either for a mention that is worth reporting, or for a settlement.
    later_decisions = decision_order[1:] if len(decision_order) > 1 else []

    gaps: Dict[str, Dict[str, Any]] = {}
    for g in catalog:
        covered_by = []
        evidence_by = {}
        for n in own:
            ev = _evaluate(docs[n]["text"], g)
            if ev["engaged"]:
                covered_by.append(n)
                evidence_by[n] = ev
        touched_own = [n for n in own if _hits(docs[n]["text"], g["probes"])]

        # The decision is the object under review: it supplies the source span,
        # it never supplies coverage. The oldest decision that shows the point is
        # the one that gave rise to the gap.
        source = None
        for row in decision_order:
            n = row["document"]
            snip = _snippet(docs[n]["text"], g["probes"])
            if snip:
                source = {
                    "document": n,
                    "span": snip,
                    "stage": row["stage"],
                    "date": row["date"],
                }
                break

        # Only a decision *after* the oldest one can settle the point. This holds
        # even when the oldest decision does not mention it at all: the defect was
        # stated against that decision, so the appeal is the first later stage.

        # A later decision *mentions* many things it never rules on: the letterhead
        # lists every party, the reasons quote the earlier decision. A text match is
        # therefore only a signal, never a finding. Whether a point is settled is a
        # legal conclusion, and legal conclusions are case data -- the profile
        # declares it in `settled_by`, the engine only checks that the declared
        # stage exists and records the passage that supports it.
        addressed = None
        for row in later_decisions:
            n = row["document"]
            snip = _snippet(docs[n]["text"], g["probes"])
            if snip:
                addressed = {"document": n, "span": snip, "stage": row["stage"]}
                break

        decided_by = None
        # `settled_by` declares a final settlement; `regulated_by` declares a
        # provisional regulation. Both are case data, for the same reason: whether
        # a point is finally decided or only provisionally regulated is a legal
        # conclusion, not a text match.
        declaration = g.get("settled_by") or g.get("regulated_by") or None
        declared_provisional = bool(g.get("regulated_by")) and not g.get("settled_by")
        if declaration and later_decisions:
            required_rank = int(declaration.get("stage_rank", 1))
            # The ruling may be argued under a different provision than the one the
            # defect was stated in: an instance cites §§ A, B, the appeal reasons
            # from § C and never repeats A or B. The declaration can therefore name
            # its own probes for the supporting passage.
            evidence_probes = declaration.get("evidence_probes") or g["probes"]
            for row in reversed(later_decisions):
                if row["stage_rank"] < required_rank:
                    continue
                n = row["document"]
                decided_by = {
                    "document": n,
                    "stage": row["stage"],
                    "stage_rank": row["stage_rank"],
                    "date": row["date"],
                    "outcome": declaration.get("outcome"),
                    # A provisional ruling does not settle the point: it regulates
                    # the interim state and leaves the merits to a later decision.
                    # Either the document says so itself, or the profile declares it.
                    "provisional": bool(row.get("provisional")) or declared_provisional,
                    "provisional_evidence": row.get("provisional_evidence", []),
                    "span": _snippet(docs[n]["text"], evidence_probes),
                }
                break

        # Only a *final* ruling on the appeal closes a point. A provisional one --
        # enforcement suspended, interim regulation ordered -- keeps the point alive
        # for the decision that still has to come.
        settled = decided_by is not None and not decided_by["provisional"]

        # Where the opposing side already argues the point, our silence matters more.
        opponent = None
        for n in opponent_docs:
            snip = _snippet(docs[n]["text"], g["probes"])
            if snip:
                opponent = {"document": n, "span": snip}
                break

        gaps[g["id"]] = {
            "title": g["title"],
            "authority": g["authority"],
            "rule": evidence_by[covered_by[0]]["rule"] if covered_by else (
                "ALLE" if "requires_all" in g else ("PROXIMITAET" if "requires_near" in g else "ODER")
            ),
            "covered_by_own_filings": covered_by,
            # A point a higher court has finally ruled on is neither open nor
            # covered: it needs no further argument from us, and our argument did
            # not settle it. A merely provisional ruling closes nothing.
            "open": not covered_by and not settled,
            # A trap is open by design: the filing is right NOT to argue it. Calling
            # that a gap would tell the reader to walk into it.
            "is_trap": bool(g.get("trap")),
            "trap_reason": g.get("trap_reason"),
            "status": (
                "FALLE_OFFEN_GELASSEN" if g.get("trap") and not covered_by
                else ("FALLE_BETRETEN" if g.get("trap") and covered_by
                      else ("WIDERLEGT" if g.get("resolved_negative")
                            else ("GEDECKT" if covered_by
                                  else ("ERLEDIGT_DURCH_OBERGERICHT" if settled
                                        else ("VORLAEUFIG_GEREGELT" if decided_by
                                              else ("NUR_FREMD_BELEGT" if (source or opponent) else "UNGEDECKT"))))))
            ),
            "resolution": g.get("resolution"),
            "evidence": {n: evidence_by[n]["evidence"] for n in covered_by},
            "touched_without_argument": [n for n in touched_own if n not in covered_by],
            "source_span_in_decision": source,
            "decided_by": decided_by,
            # A passage in a later decision that touches the point without settling
            # it. Reported so a reader can see the signal and judge it, rather than
            # have the engine turn a mention into a legal result.
            "addressed_in_later_decision": addressed,
            "opponent_span": opponent,
            "defect_of_decision": g["defect_in_decision"],
        }

    open_ids = [
        gid for gid, v in gaps.items()
        if v["open"] and not v["is_trap"] and v["status"] != "WIDERLEGT"
    ]
    # A point an appellate court has only regulated provisionally stays open for
    # the decision still to come. It is counted in `gaps_open`, and reported
    # separately so a reader can see *why* it is still open.
    provisional_ids = [gid for gid, v in gaps.items() if v["status"] == "VORLAEUFIG_GEREGELT"]
    trap_ids = [gid for gid, v in gaps.items() if v["is_trap"]]
    resolved_ids = [gid for gid, v in gaps.items() if v["status"] == "WIDERLEGT"]
    settled_ids = [gid for gid, v in gaps.items() if v["status"] == "ERLEDIGT_DURCH_OBERGERICHT"]
    covered_ids = [
        gid for gid, v in gaps.items()
        if not v["open"] and v["status"] not in ("ERLEDIGT_DURCH_OBERGERICHT", "VORLAEUFIG_GEREGELT")
    ]

    report = {
        "method": {
            "coverage_credited_to": "eigene_einreichung (Antragsgegner/Beschwerdeführer)",
            "decision_role": "Objekt der Prüfung — liefert Fundstelle, keine Deckung",
            "decision_order": "Entscheidungen nach Instanz und Datum; die älteste liefert die Fundstelle, eine spätere kann den Punkt erledigen",
            "provisional_ruling": "Eine vorläufige Regelung (§ 64 Abs. 3 FamFG, Aussetzung, einstweilige Anordnung) erledigt keinen Punkt — sie hält ihn für die Endentscheidung offen",
            "opponent_role": "Fremdbeleg — eigene Deckung ausgeschlossen",
            "probe_semantics": "ALLE / PROXIMITAET / ODER — je nach Argumenttyp",
        },
        "documents": {n: {k: v for k, v in d.items() if k != "text"} for n, d in docs.items()},
        "roles": {
            "eigene_einreichung": own,
            "beschluss": decision_docs,
            "fremde_einreichung": opponent_docs,
        },
        # Which decision the report reviews, and which later ones were consulted.
        # A reader must be able to see that the engine did not silently keep
        # reviewing a superseded decision.
        "decisions_considered": decision_order,
        "decision_under_review": under_review,
        "gaps": gaps,
        "gaps_open": open_ids,
        "gaps_covered": covered_ids,
        "gaps_settled_on_appeal": settled_ids,
        "gaps_provisionally_regulated": provisional_ids,
        "traps": trap_ids,
        "resolved_negative": resolved_ids,
        "summary": {
            "profile": PROFILE.get("id"),
            "documents_processed": len(docs),
            "own_filings": len(own),
            "gaps_total": len(catalog),
            "gaps_covered": len(covered_ids),
            "gaps_open": len(open_ids),
            "gaps_settled_on_appeal": len(settled_ids),
            # Counted inside `gaps_open`: provisional regulation is not a decision.
            "gaps_provisionally_regulated": len(provisional_ids),
            # A trap is "left alone" when nothing argues it, i.e. open is True.
            # "entered" is the opposite: some filing actually demanded it.
            "traps_correctly_left_open": len([t for t in trap_ids if gaps[t]["open"]]),
            "traps_entered": len([t for t in trap_ids if not gaps[t]["open"]]),
            "gaps_resolved_negative": len(resolved_ids),
            "norms_cited_total": sum(d["norms_cited"] for d in docs.values()),
            "norms_unresolved_total": sum(len(d["norms_unresolved"]) for d in docs.values()),
        },
        "corpus": {
            "instruments": len(ctx["instruments"]),
            "norms": ctx["total_articles"],
            "decisions": ctx["total_decisions_including_appellate"],
        },
    }
    if write_reports:
        REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report

def main() -> None:
    r = run_coverage()
    s = r["summary"]
    print(json.dumps(
        {
            "documents": s["documents_processed"],
            "own_filings": s["own_filings"],
            "gaps_total": s["gaps_total"],
            "gaps_covered": s["gaps_covered"],
            "gaps_open": r["gaps_open"],
            "gaps_settled_on_appeal": r["gaps_settled_on_appeal"],
            "decisions_considered": r["decisions_considered"],
            "norms_unresolved": s["norms_unresolved_total"],
            "report": str(REPORT_PATH),
        },
        indent=2,
        ensure_ascii=False,
    ))
    for gid, g in r["gaps"].items():
        if g["is_trap"]:
            mark = "FALLE"
        elif g["status"] == "WIDERLEGT":
            mark = "erled"
        elif g["status"] == "ERLEDIGT_DURCH_OBERGERICHT":
            mark = "oberg"
        elif g["status"] == "VORLAEUFIG_GEREGELT":
            mark = "vorl "
        elif g["open"]:
            mark = "OFFEN"
        else:
            mark = "ok   "
        print(f"  {mark} {gid:4} {g['status']:26} {g['title'][:58]}")


if __name__ == "__main__":
    main()
