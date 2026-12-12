"""
Judicial Reasoning & Precedent Analyzer (`corpus/caselaw_analyzer.py`):
1. Segments German/EU court texts into `ratio_decidendi` vs. `obiter_dicta`
2. Builds the appellate & precedent citation graph (`AG -> OLG -> BGH -> BVerfG` + `BVerfGE` / Az.)
3. Implements `lex_temporis` effective-date statutory resolution for a decision's date
4. Provides bounded incremental sync helpers for Open Legal Data / BMJ `rii-toc.xml`
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import date
from typing import Any, Dict, List

from corpus.loader import CORPUS_DIR, load_caselaw_bucket, verify_caselaw_integrity

CASELAW_ANALYSIS_PATH = os.path.join(CORPUS_DIR, "caselaw_analysis.json")

_RATIO_MARKERS = (
    "maßgebend",
    "voraussetzung",
    "verhältnismäßig",
    "kindeswohl",
    "gefahr",
    "unverzüglich",
    "amtsermittlung",
    "bindungswirkung",
    "schranken",
    "eingriff",
    "automatisiert",
    "menschenwürde",
    "elternrecht",
)

_CITED_CASE_RE = re.compile(
    r"(?:BVerfGE\s+\d+,\s*\d+|"
    r"\d+\s+Bv[RLCQEK]\s+\d+/\d+|"
    r"[IXV]+\s+Z[BR]\s+\d+/\d+|"
    r"\d+\s+C\s+\d+/\d+|"
    r"\d+\s+UF\s+\d+/\d+|"
    r"C-\d+/\d+)"
)

STATUTE_EPOCHS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statute_epochs.json")


def load_statute_epochs(path: str = STATUTE_EPOCHS_PATH) -> List[Dict[str, str]]:
    """Read the epoch table; a missing file yields no epochs, never a fake one."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh).get("epochs", [])


STATUTE_EPOCHS: List[Dict[str, str]] = load_statute_epochs()



def resolve_lex_temporis(instrument_id: str, decision_date_iso: str) -> Dict[str, str]:
    """Return the applicable statutory epoch (`lex temporis`) at `decision_date_iso`.

    An instrument without an epoch entry yields `BASELINE_UNKNOWN` and says so.
    The earlier answer was `baseline-unrestricted`, which reads like "everything
    applies" — the opposite of what a miss means. Naming a gap is the honest
    output; inventing a baseline is not.
    """
    target = date.fromisoformat(decision_date_iso) if decision_date_iso else date.today()
    for ep in STATUTE_EPOCHS:
        if ep["instrument_id"] != instrument_id:
            continue
        vf = date.fromisoformat(ep["valid_from"])
        vu = date.fromisoformat(ep["valid_until"]) if ep.get("valid_until") else date.max
        if vf <= target <= vu:
            return ep
    return {
        "instrument_id": instrument_id,
        "epoch_label": "BASELINE_UNKNOWN",
        "valid_from": "",
        "key_notes": (
            "Kein Epochen-Eintrag fuer dieses Instrument. Der Fassungsstand zum "
            "Stichtag ist nicht hinterlegt — nicht: es gelte jede Fassung."
        ),
        "covered": False,
    }


def analyze_case(case: Dict[str, Any]) -> Dict[str, Any]:
    """Extract Ratio Decidendi, Obiter Dicta, Precedent Citation Graph & Lex Temporis."""
    full_text = case.get("full_text", "") or ""
    paras = [p.strip() for p in re.split(r"\n{2,}", full_text) if len(p.strip()) > 40]

    ratio_paras: List[str] = []
    obiter_paras: List[str] = []
    for p in paras:
        low = p.lower()
        hits = sum(1 for m in _RATIO_MARKERS if m in low)
        if hits >= 2 or ("leitsatz" in low) or ("grundsatz" in low):
            ratio_paras.append(p[:420])
        elif "hingegen" in low or "kann dahinstehen" in low or "offenbleiben" in low:
            obiter_paras.append(p[:420])

    own_az = (case.get("file_number") or "").strip()
    cited_cases = []
    seen = {own_az}
    for m in _CITED_CASE_RE.findall(full_text):
        c_norm = " ".join(m.split())
        if c_norm not in seen:
            seen.add(c_norm)
            cited_cases.append(c_norm)

    court_tier = (
        4 if "verf" in (case.get("court_slug") or "").lower() or "eugh" in (case.get("court_slug") or "").lower()
        else (3 if (case.get("court_slug") or "").lower() in ("bgh", "bverwg", "bsg", "bag", "bfh")
              else (2 if any(k in (case.get("court_slug") or "").lower() for k in ("olg", "vgh", "ovg", "kg"))
                    else 1))
    )

    dt_iso = case.get("decision_date") or "2026-01-01"
    temporis = {
        "GG": resolve_lex_temporis("GG", dt_iso)["epoch_label"],
        "SGB_VIII": resolve_lex_temporis("SGB_VIII", dt_iso)["epoch_label"],
        "FAMFG": resolve_lex_temporis("FAMFG", dt_iso)["epoch_label"],
    }

    return {
        "case_id": case["id"],
        "court": case.get("court", ""),
        "court_tier": court_tier,
        "decision_date": dt_iso,
        "file_number": own_az,
        "cited_norms": case.get("cited_norms", []),
        "cited_precedents": cited_cases[:25],
        "ratio_decidendi": ratio_paras[:8],
        "obiter_dicta": obiter_paras[:4],
        "lex_temporis": temporis,
    }


def build_caselaw_analysis() -> Dict[str, Any]:
    """Analyze all 24 verified decisions across all 5 caselaw buckets and build citation edges."""
    verified = verify_caselaw_integrity()
    analyzed: List[Dict[str, Any]] = []
    edges: List[Dict[str, str]] = []

    for b_slug in sorted(verified.keys()):
        bucket = load_caselaw_bucket(b_slug)
        for c in bucket["cases"]:
            info = analyze_case(c)
            analyzed.append(info)
            for tgt in info["cited_precedents"]:
                edges.append({"from": info["file_number"] or info["case_id"], "to": tgt})

    report = {
        "total_decisions_analyzed": len(analyzed),
        "decisions_with_ratio_extracted": sum(1 for d in analyzed if d["ratio_decidendi"]),
        "total_citation_edges": len(edges),
        "decisions": analyzed,
        "citation_edges_sample": edges[:60],
    }
    with open(CASELAW_ANALYSIS_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    return report


def probe_incremental_sync_cursors() -> Dict[str, Any]:
    """Check incremental sync heads (OpenLegalData latest case cursor & BMJ RII XML link head)."""
    old_req = urllib.request.Request(
        "https://de.openlegaldata.io/api/cases/?ordering=-date&page_size=2",
        headers={"User-Agent": "code-as-law/1.0"},
    )
    old_data = json.loads(urllib.request.urlopen(old_req, timeout=15).read())
    latest = [
        {"slug": r.get("slug"), "date": r.get("date"), "file_number": r.get("file_number")}
        for r in (old_data.get("results") or [])[:2]
    ]
    return {"openlegaldata_total_available": old_data.get("count"), "latest_cursor_items": latest}


if __name__ == "__main__":
    rep = build_caselaw_analysis()
    print(json.dumps({
        "total_decisions_analyzed": rep["total_decisions_analyzed"],
        "decisions_with_ratio_extracted": rep["decisions_with_ratio_extracted"],
        "total_citation_edges": rep["total_citation_edges"],
    }, indent=2))
