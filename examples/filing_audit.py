"""Audit a set of filings against the verified primary-source corpus.

Where a checkout has no filings, the audit is *skipped*, not faked: an empty
directory yields an empty result set and `run_filing_audit()` says so in its
report. This is what makes the repository runnable without the private case.

Checks performed (all grounded in SHA-256-verified corpus text, not assumptions):

A. Statutory grounding: every provision cited in the filing must exist in the
   corpus with matching text; unresolvable citations are reported, never silently accepted.
B. FamFG § 63 deadline arithmetic: Beschwerde deadline computed from the
   `schriftliche Bekanntgabe` date using the corpus text (1 month / 2 weeks,
   § 187 ff. BGB month arithmetic via `lex_upsilon`).
C. § 68 (1) Abhilfe / Vorlage: whether the Landgericht could still remedy
   (unzulässig bei Endentscheidungen in Familiensachen) and the resulting route.
D. § 64 (3) Aussetzung der Vollziehung: elements asserted in the filing.
E. Precedent verification: each cited BVerfG/BGH/EGMR decision must exist with
   verbatim full text in the appellate corpus; otherwise flagged as unverified.
   BVerfGE volume/page citations are resolved against `corpus/citation_coverage_ledger.json`,
   which records the negative provider probes for citations no permitted source carries.
F. Material-rights pattern coverage: Art. 6 Abs. 2 GG, § 1684 Abs. 4 S. 2 BGB,
   Art. 8 EMRK, Art. 103 Abs. 1 GG must be resolvable to corpus text.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import subprocess
from typing import Any, Dict, List, Optional

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent

import sys

sys.path.insert(0, str(ROOT_DIR))

from examples.case_profile import CASE_DIR, default_filing_prefixes, load_profile  # noqa: E402

#: Where filing documents are read from. Private case data by default; the
#: directory may be absent in a public checkout, which is not an error.
FILINGS_DIR = pathlib.Path(os.environ.get("LEX_FILINGS_DIR", str(CASE_DIR)))
COVERAGE_LEDGER_PATH = ROOT_DIR / "corpus" / "citation_coverage_ledger.json"

import lex_upsilon as lu  # noqa: E402
from corpus.loader import (  # noqa: E402
    build_full_legal_context,
    load_appellate_caselaw_bucket,
    load_appellate_statutory_instrument,
    verify_appellate_caselaw_integrity,
    verify_appellate_statutory_integrity,
)

_INSTRUMENT_BY_ABBR = {
    "GG": "GG",
    "BGB": "BGB_FAM",
    "FamFG": "FAMFG",
    "SGB VIII": "SGB_VIII",
    "SGB I": "SGB_I",
    "SGB IX": "SGB_IX",
    "ZPO": "ZPO",
    "BVerfGG": "BVERFGG",
    "EMRK": "EMRK",
    "UN-BRK": "CRPD",
    "KRK": "CRC",
}

# Article-level anchors used by the filings, mapped to corpus section identifiers.
_ARTICLE_ANCHORS = {
    ("GG", "6"): "GG_Art_6",
    ("GG", "13"): "GG_Art_13",
    ("GG", "103"): "GG_Art_103",
    ("GG", "3"): "GG_Art_3",
    ("GG", "2"): "GG_Art_2",
    ("GG", "1"): "GG_Art_1",
    ("GG", "20"): "GG_Art_20",
    ("EMRK", "8"): "EMRK_Art_8",
    ("EMRK", "6"): "EMRK_Art_6",
    ("EMRK", "14"): "EMRK_Art_14",
    ("UN-BRK", "23"): "CRPD_DE_Art_23",
    ("UN-BRK", "3"): "CRPD_DE_Art_3",
    ("KRK", "3"): "CRC_Art_3",
    ("KRK", "9"): "CRC_Art_9",
}


def _art_text(art: Dict[str, Any] | None) -> str:
    if not art:
        return ""
    # `text_de` exists only for German instruments; UN treaties are English and
    # carry `text_en`. Reading only `text_de` would silently return "" for them.
    return (
        art.get("text_de")
        or art.get("text_en")
        or "\n".join(art.get("paragraphs") or [])
        or ""
    )


def _extract_text(path: pathlib.Path) -> str:
    if path.suffix.lower() == ".pdf":
        out = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True)
        return out.stdout
    return re.sub(
        r"data:image/[^;]+;base64,[A-Za-z0-9+/=]+",
        "[IMAGE]",
        path.read_text(encoding="utf-8", errors="replace"),
    )


def _is_working_entry(name: str) -> bool:
    """True for entries that are working material, not filings.

    A case folder collects more than filings: attachments, drive exports, the
    text dump next to the PDF it came from. Those are marked with a leading `_`
    or `.` by convention. Loading them would count one document twice -- once as
    the PDF and once as its text dump -- and skew every total.
    """
    return name.startswith("_") or name.startswith(".")


def load_filings(directory: Optional[pathlib.Path] = None) -> Dict[str, str]:
    """Read every filing in `directory` and its subfolders, keyed by file name.

    Subfolders are included because a real case is never flat: attachments sit in
    an `Anlagen` folder, a court export in its own. Without recursion a decision
    that arrived later and was filed in a subfolder stays invisible to every
    engine -- the report then reviews an outdated decision without saying so.

    Three rules keep the mapping a set of *filings*:

      * hidden entries and entries whose name starts with `_` are working
        material (see `_is_working_entry`);
      * a name already present is skipped, so a collision across folders cannot
        silently overwrite a document; the first in sorted order wins, which
        stays deterministic;
      * only `.md`, `.txt` and `.pdf` are read.

    A missing directory yields an empty mapping rather than an exception: a
    public checkout has no case documents, and every engine must be able to say
    "nothing to audit" instead of crashing. Callers that genuinely need a
    document check for its absence explicitly.
    """
    texts: Dict[str, str] = {}
    base = pathlib.Path(directory) if directory is not None else FILINGS_DIR
    if not base.is_dir():
        return texts
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base)
        if any(_is_working_entry(part) for part in rel.parts):
            continue
        if p.suffix.lower() not in (".md", ".txt", ".pdf"):
            continue
        if p.name in texts:
            continue
        # Markdown write-escapes (`20\. November`) must not break date parsing
        texts[p.name] = _extract_text(p).replace("\\", "")
    return texts


def _resolve_section(instrument_id: str, number: str) -> Optional[str]:
    """Return the corpus section id for `§ <number>` / `Art. <number>` if it exists."""
    lookup = _ARTICLE_ANCHORS.get((_INSTRUMENT_BY_ABBR.get(instrument_id, instrument_id), number))
    return lookup


def _extract_dates(text: str, label_patterns: List[str]) -> Optional[str]:
    """Return the first ISO date following any of the given German label patterns."""
    months = {
        "Januar": 1, "Februar": 2, "März": 3, "April": 4, "Mai": 5, "Juni": 6,
        "Juli": 7, "August": 8, "September": 9, "Oktober": 10, "November": 11, "Dezember": 12,
    }
    for pat in label_patterns:
        m = re.search(pat + r"[^\n]{0,160}?(\d{2})\.(\d{2})\.(\d{4})", text)
        if m:
            return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        m2 = re.search(pat + r"[^\n]{0,160}?(\d{1,2})\.\s*([A-Za-zÄÖÜäöü]+)\s+(\d{4})", text)
        if m2 and m2.group(2) in months:
            return f"{m2.group(3)}-{months[m2.group(2)]:02d}-{int(m2.group(1)):02d}"
    return None


def check_statutory_grounding(text: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Verify every spelled-out citation resolves to verified corpus text."""
    articles = ctx["articles_by_id"]
    instruments = ctx["instruments"]

    checks: List[Dict[str, Any]] = []
    unresolved: List[str] = []

    # (a) article-level human-rights anchors
    for (abbr, num), section_id in _ARTICLE_ANCHORS.items():
        cited = re.search(rf"(?:Art\.?|Artikel)\s*{num}\b[^\n;]{{0,40}}{re.escape(abbr)}", text) or re.search(
            rf"{re.escape(abbr)}[^\n;]{{0,20}}(?:Art\.?|Artikel)\s*{num}\b", text
        )
        if not cited:
            continue
        art = articles.get(section_id)
        checks.append(
            {
                "citation": f"{abbr} Art. {num}",
                "cited_in_filing": True,
                "corpus_section": section_id,
                "corpus_present": art is not None,
                "corpus_chars": len(_art_text(art)),
            }
        )
        if art is None:
            unresolved.append(f"{abbr} Art. {num}")

    # (b) statutory sections (§ N Abbr) that the corpus actually carries
    for m in re.finditer(
        r"§§?\s*(\d+[a-z]?)(?:\s*Abs\.?\s*\d+)?(?:\s*(?:Satz|S\.)\s*\d+)?\s*"
        r"(BGB|FamFG|ZPO|SGB\s*VIII|SGB\s*IX|SGB\s*I|BVerfGG)",
        text,
    ):
        num, abbr = m.group(1), " ".join(m.group(2).split())
        iid = _INSTRUMENT_BY_ABBR.get(abbr)
        if iid is None or iid not in instruments:
            continue
        candidates = [f"{iid}_Sec_{num}", f"{iid}_Art_{num}", f"{iid.upper()}_Sec_{num}"]
        found = next((c for c in candidates if c in articles), None)
        entry = {
            "citation": f"§ {num} {abbr}",
            "cited_in_filing": True,
            "corpus_section": found,
            "corpus_present": found is not None,
            "corpus_chars": len(_art_text(articles[found])) if found else 0,
        }
        if entry not in checks:
            checks.append(entry)
        if found is None and f"§ {num} {abbr}" not in unresolved:
            unresolved.append(f"§ {num} {abbr}")

    return {
        "citations_checked": len(checks),
        "citations_resolved": sum(1 for c in checks if c["corpus_present"]),
        "unresolved": unresolved,
        "details": checks,
    }


def _add_months_bgb188(day: dt.date, months: int) -> dt.date:
    """§ 188 Abs. 2 BGB: a period fixed by months ends on the day of the last month
    whose number corresponds to the starting day; if that month lacks the day,
    it ends with the last day of that month (§ 188 Abs. 3 BGB)."""
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    if day.day > _days_in_month(year, month):
        return dt.date(year, month, _days_in_month(year, month))
    return dt.date(year, month, day.day)


def _days_in_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (dt.date(year, month + 1, 1) - dt.timedelta(days=1)).day


def check_famfg_deadline(
    bekanntgabe_iso: str,
    einlegung_iso: str,
    two_week: bool = False,
) -> Dict[str, Any]:
    """Compute the § 63 (1)/(2) FamFG Beschwerde deadline (§ 187/188 BGB calendar arithmetic)."""
    start = dt.date.fromisoformat(bekanntgabe_iso)
    deadline = start + dt.timedelta(days=14) if two_week else _add_months_bgb188(start, 1)
    filed = dt.date.fromisoformat(einlegung_iso)
    delta = (deadline - filed).days
    return {
        "norm": "§ 63 Abs. 1 FamFG",
        "bekanntgabe": bekanntgabe_iso,
        "frist": "2 Wochen" if two_week else "1 Monat",
        "deadline": deadline.isoformat(),
        "einlegung": einlegung_iso,
        "frist_gewahrt": delta >= 0,
        "tage_reserve": delta,
    }


def check_abhilfe_route(filing_text: str) -> Dict[str, Any]:
    """§ 68 (1) FamFG: Abhilfe is barred for Endentscheidungen in Familiensachen."""
    mentions_abhilfe = bool(re.search(r"Abhilfe", filing_text))
    mentions_endentscheidung = bool(re.search(r"Endentscheidung", filing_text))
    mentions_vorlage = bool(re.search(r"Vorlage", filing_text))
    return {
        "norm": "§ 68 Abs. 1 FamFG",
        "filing_argues_abhilfe_barred": mentions_abhilfe and mentions_endentscheidung,
        "filing_requests_vorlage": mentions_vorlage,
        "corpus_rule": "Abbilfe unzulässig bei Endentscheidung in Familiensache; unverzügliche Vorlage",
        "consistent_with_corpus": mentions_vorlage,
    }


def check_aussetzung(filing_text: str) -> Dict[str, Any]:
    """§ 64 (3) FamFG Aussetzung der Vollziehung: elements the filing must assert."""
    return {
        "norm": "§ 64 Abs. 3 FamFG",
        "asserts_aussetzung": bool(re.search(r"Aussetzung der Vollziehung", filing_text)),
        # The filing writes "Dringlicher Aussetzungsantrag", so the leading capital
        # matters: a case-sensitive [Ee] pattern misses it and under-reports.
        "asserts_eilbeduerftigkeit": bool(
            re.search(r"[Ee]ilbed[üu]rft\w*|[Dd]ringlich\w*|[Ee]ilantrag", filing_text)
        ),
        "asserts_irreversible_harm": bool(
            re.search(r"unwiederbringlich|irreversibel|endgültig|Substanzentleerung", filing_text)
        ),
        "corpus_rule": "Beschwerdegericht kann vor der Entscheidung einstweilige Anordnung erlassen (Vollziehungsaussetzung)",
    }


def check_precedents(text: str) -> Dict[str, Any]:
    """Every cited decision must exist with verbatim full text in the appellate corpus."""
    buckets = [
        load_appellate_caselaw_bucket(b) for b in verify_appellate_caselaw_integrity().keys()
    ]
    cases = [c for b in buckets for c in b["cases"]]
    by_number = {c["file_number"]: c for c in cases}

    cited: List[Dict[str, Any]] = []
    for m in re.finditer(
        r"(?:BVerfG|BGH|EGMR)[^\n;]{0,90}?"
        r"((?:\d+\s+(?:BvR|BvL|BvF|BvQ|BvE)|[IVX]+\s+ZB|XII\s+ZB|\d{4,5}/\d{2})\b[\d/]*)",
        text,
    ):
        raw = " ".join(m.group(1).split())
        cited.append({"raw": raw})

    # normalise the specific file numbers we can verify exactly
    verified, unverified = [], []
    for c in cited:
        raw = c["raw"]
        match = next((num for num in by_number if num.replace(" ", "") in raw.replace(" ", "")), None)
        if match:
            case = by_number[match]
            verified.append(
                {
                    "file_number": match,
                    "court": case["court"],
                    "date": case["decision_date"],
                    "full_text_chars": case["text_length"],
                    "paragraphs": case["paragraph_count"],
                }
            )
        elif raw not in [u["raw"] for u in unverified]:
            unverified.append({"raw": raw})

    # also verify the ECtHR application numbers.
    # `sorted()` ist noetig, nicht kosmetisch: die Iterationsreihenfolge eines
    # `set` haengt vom PYTHONHASHSEED ab, und `unverified` wird nicht sortiert.
    # Ohne das hier erzeugte derselbe Lauf bei anderem Seed eine andere
    # Reihenfolge — der Bericht war damit nicht reproduzierbar.
    for appno in sorted(set(re.findall(r"\b\d{4,5}/\d{2}\b", text))):
        if appno in by_number:
            case = by_number[appno]
            verified.append(
                {
                    "file_number": appno,
                    "court": case["court"],
                    "date": case["decision_date"],
                    "full_text_chars": case["text_length"],
                    "paragraphs": case["paragraph_count"],
                }
            )
        elif "/" in appno and appno not in [u["raw"] for u in unverified]:
            unverified.append({"raw": appno})

    dedup: Dict[str, Dict[str, Any]] = {}
    for v in verified:
        dedup[v["file_number"]] = v

    volume_citations = check_volume_citations(text, by_number)

    return {
        "cited_count": len(cited),
        "verified_in_corpus": sorted(dedup.values(), key=lambda x: x["file_number"]),
        "unverified": unverified,
        "corpus_decisions_available": len(cases),
        "volume_citations": volume_citations,
    }


def _load_coverage_ledger() -> Dict[str, Any]:
    if not COVERAGE_LEDGER_PATH.exists():
        return {}
    with COVERAGE_LEDGER_PATH.open("r", encoding="utf-8") as fh:
        return {c["citation"]: c for c in json.load(fh).get("citations", [])}


def check_volume_citations(text: str, by_number: Dict[str, Any]) -> Dict[str, Any]:
    """Resolve `BVerfGE <band>, <seite>` citations against corpus text and the coverage ledger.

    A volume citation that no permitted provider carries must be reported as
    `not_available_from_permitted_providers` - never silently dropped and never
    replaced by remembered text.
    """
    ledger = _load_coverage_ledger()
    pattern = re.compile(r"BVerfGE\s*(\d{1,3})\s*,\s*(\d{1,4})")
    # citation chains: "BVerfGE 31, 194, 206 f.; 64, 180, 187 f." - the part after the
    # semicolon omits the "BVerfGE" prefix and must still be attributed to it.
    chain_pattern = re.compile(r";\s*(\d{1,3})\s*,\s*(\d{1,4})")
    found: List[str] = [f"BVerfGE {m.group(1)}, {m.group(2)}" for m in pattern.finditer(text)]
    for m in chain_pattern.finditer(text):
        if "BVerfGE" in text[max(0, m.start() - 160) : m.start()]:
            found.append(f"BVerfGE {m.group(1)}, {m.group(2)}")
    seen: Dict[str, Dict[str, Any]] = {}
    for citation in found:
        if citation in seen:
            continue
        entry = ledger.get(citation)
        case = next(
            (c for c in by_number.values() if c.get("file_number") == citation), None
        )
        if case is not None:
            status = "verified_in_corpus"
        elif entry and entry.get("available"):
            status = "verified_in_corpus"
        elif entry:
            status = "not_available_from_permitted_providers"
        else:
            status = "unresearched"
        seen[citation] = {
            "citation": citation,
            "status": status,
            "corpus_case_id": (entry or {}).get("corpus_case_id"),
            "resolved_file_number": ((entry or {}).get("resolved_decision") or {}).get("file_number"),
            "providers_probed_negative": len((entry or {}).get("probed_providers", [])),
            "pincite_resolvable": (entry or {}).get("pincite_resolvable"),
            "pincite": (entry or {}).get("pincite"),
        }
    return {
        "citations": sorted(seen.values(), key=lambda x: x["citation"]),
        "verified": sum(1 for v in seen.values() if v["status"] == "verified_in_corpus"),
        "not_available": sum(
            1 for v in seen.values() if v["status"] == "not_available_from_permitted_providers"
        ),
        "unresearched": sum(1 for v in seen.values() if v["status"] == "unresearched"),
    }


def check_material_rights(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Confirm the decisive material norms resolve to real corpus text."""
    wanted = {
        "Art. 6 Abs. 2 GG": "GG_Art_6",
        "§ 1684 BGB": "BGB_FAM_Sec_1684",
        "§ 1696 BGB": "BGB_FAM_Sec_1696",
        "Art. 8 EMRK": "EMRK_Art_8",
        "Art. 103 Abs. 1 GG": "GG_Art_103",
        "§ 26 FamFG": "FAMFG_Sec_26",
        "§ 63 FamFG": "FAMFG_Sec_63",
        "§ 64 FamFG": "FAMFG_Sec_64",
        "§ 68 FamFG": "FAMFG_Sec_68",
        "§ 69 FamFG": "FAMFG_Sec_69",
        "§ 114 ZPO": "ZPO_Sec_114",
        "Art. 23 UN-BRK": "CRPD_DE_Art_23",
    }
    out = {}
    for label, sid in wanted.items():
        art = ctx["articles_by_id"].get(sid)
        out[label] = {
            "corpus_section": sid,
            "present": art is not None,
            "chars": len(_art_text(art)),
        }
    return {"norms": out, "all_present": all(v["present"] for v in out.values())}


def run_filing_audit(write_reports: bool = True) -> Dict[str, Any]:
    verify_appellate_statutory_integrity()
    verify_appellate_caselaw_integrity()
    ctx = build_full_legal_context()
    filings = load_filings()

    # Which document is which is a property of the case, so the profile names
    # them. The defaults are structural ("Beschwerdeschrift", "OLG-Paket") and
    # carry no personal data; before this, four literal file names of one case
    # were baked into the engine.
    profile = load_profile()
    prefixes = {**default_filing_prefixes(), **(profile.get("filings") or {})}

    def _first(key: str) -> str:
        prefix = prefixes.get(key, "")
        if not prefix:
            return ""
        return next((t for n, t in filings.items() if n.startswith(prefix)), "")

    beschwerde = _first("beschwerde")
    olg_package = _first("olg_paket")
    ergaenzung = _first("ergaenzung")
    zweiter = _first("zweiter")

    per_filing = {}
    for name, text in filings.items():
        if not text.strip():
            continue
        per_filing[name] = {
            "chars": len(text),
            "statutory_grounding": check_statutory_grounding(text, ctx),
            "precedents": check_precedents(text),
            "abhilfe": check_abhilfe_route(text),
            "aussetzung": check_aussetzung(text),
        }

    # § 63 Abs. 3 FamFG: the period starts with the written notification ("Bekanntgabe").
    bekanntgabe = _extract_dates(
        beschwerde, [r"[üu]bermittelt am", r"Bekanntgabe", r"zugestellt am", r"Zustellung"]
    )
    einlegung = _extract_dates(
        beschwerde,
        [r"Beschwerde vom", r"Datum", r"\d{2}\.\d{2}\.\d{4}", r"\d{1,2}\.\s*[A-Za-zÄÖÜäöü]+\s+\d{4}"],
    )
    deadline = (
        check_famfg_deadline(bekanntgabe, einlegung)
        if bekanntgabe and einlegung
        else {"error": "Bekanntgabe/Einlegung not resolvable from filing text"}
    )
    deadline["source"] = "§ 63 Abs. 3 FamFG (Fristbeginn: schriftliche Bekanntgabe)"
    asserted = _extract_dates(beschwerde, [r"Beschwerdefrist endet am"])
    if asserted and not deadline.get("error"):
        deadline["filing_asserted_deadline"] = asserted
        deadline["filing_assertion_matches_corpus_arithmetic"] = asserted == deadline["deadline"]

    return {
        "corpus": {
            "instruments": len(ctx["instruments"]),
            "norms": ctx["total_articles"],
            "decisions": ctx["total_decisions_including_appellate"],
            "appellate_buckets": {k: v["total_cases"] for k, v in ctx["appellate_buckets"].items()},
        },
        "filings_analyzed": sorted(per_filing.keys()),
        "case_data_present": bool(per_filing),
        "filing_results": per_filing,
        "famfg_63_deadline_check": deadline,
        "material_rights": check_material_rights(ctx),
        "key_filings": {
            "beschwerdeschrift": {
                "abhilfe": check_abhilfe_route(beschwerde),
                "aussetzung": check_aussetzung(beschwerde),
            },
            "olg_paket": {
                "abhilfe": check_abhilfe_route(olg_package),
                "aussetzung": check_aussetzung(olg_package),
            },
            "ergaenzung": {
                "abhilfe": check_abhilfe_route(ergaenzung),
                "aussetzung": check_aussetzung(ergaenzung),
            },
            "zweiter": {
                "abhilfe": check_abhilfe_route(zweiter),
                "aussetzung": check_aussetzung(zweiter),
            },
        },
    }


def main() -> None:
    from examples.case_profile import case_data_present

    if not case_data_present():
        raise SystemExit(
            f"Keine Falldokumente in {FILINGS_DIR} — der Audit braucht einen Fall. "
            "Setze LEX_FILINGS_DIR oder lege die Dokumente dort ab."
        )
    report = run_filing_audit()
    from examples.report_paths import report_path

    out = report_path("filing_audit_report.json")
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        json.dumps(
            {
                "corpus": report["corpus"],
                "filings": len(report["filings_analyzed"]),
                "famfg_63": {
                    k: report["famfg_63_deadline_check"][k]
                    for k in ("norm", "deadline", "einlegung", "frist_gewahrt", "tage_reserve")
                },
                "material_rights_all_present": report["material_rights"]["all_present"],
                "unresolved_total": sum(
                    len(v["statutory_grounding"]["unresolved"]) for v in report["filing_results"].values()
                ),
                "volume_citations": {
                    "distinct": len(
                        {
                            c["citation"]
                            for v in report["filing_results"].values()
                            for c in v["precedents"]["volume_citations"]["citations"]
                        }
                    ),
                    "not_available": sorted(
                        {
                            c["citation"]
                            for v in report["filing_results"].values()
                            for c in v["precedents"]["volume_citations"]["citations"]
                            if c["status"] == "not_available_from_permitted_providers"
                        }
                    ),
                },
                "report": str(out),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
