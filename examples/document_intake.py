"""Document intake: triage for objects that are not (yet) part of legal history.

The existing pipeline assumes every document is a filing by one side and that
corpus coverage is a flat property. Both assumptions break on a real case file:

  1. A directory contains the attacked decision, our own filings, and the
     opponent's brief. Counting coverage across all of them lets the *opponent's*
     argument or the *court's own* wording mark a gap as "covered" -- which is the
     opposite of what the number is supposed to mean.

  2. A freshly issued Beschluss has no entry in any case-law corpus. It is a
     genuinely novel object: nothing about it can be resolved against precedent,
     so it needs its own intake record and its own, purely textual audit.

This module supplies both. It is deliberately conservative:

  * role classification is derived from the document's own header/addressee, and
    an ambiguous document is left `unbekannt` rather than guessed;
  * most formal defects are decidable from the text alone (§ 38, § 39, § 81,
    § 89 Abs. 2 FamFG), and only those are asserted;
  * substantive defects (wrong legal basis, unreviewed milder means) are reported
    as *indicators* with the exact text span that triggers them, never as a
    verdict.

Nothing here predicts an outcome. It reports what the document says and what it
does not say.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from examples.report_paths import REPORT_DIR  # noqa: E402

INTAKE_REPORT_PATH = REPORT_DIR / "document_intake_report.json"

# ---------------------------------------------------------------------------
# 1. Roles
# ---------------------------------------------------------------------------

ROLE_BESCHLUSS = "beschluss"
ROLE_EIGENE_EINREICHUNG = "eigene_einreichung"
ROLE_FREMDE_EINREICHUNG = "fremde_einreichung"
ROLE_UNBEKANNT = "unbekannt"

# Header markers. A Beschluss announces itself as a decision ("Beschluss",
# "hat ... beschlossen", "Tenor"), a brief as a submission ("Schriftsatz",
# "überreicht", "beantragt"). The addressee separates "to the court" from
# "decided by the court".
_BESCHLUSS_MARKERS = [
    r"\bbeschlossen\s*:",
    r"^\s*Tenor\b",
    r"\bBeschlussformel\b",
    r"^\s*Gr(?:ü|ue)nde\s*:",
    r"\bRechtsbehelfsbelehrung\b",
    r"hat\s+das\s+Amtsgericht\b[^.]{0,200}?beschlossen",
]
_EINREICHUNG_MARKERS = [
    r"\berg(?:ä|ae)nzt\s+der\s+Antragsgegner\b",
    r"\b(?:überreicht|ueberreicht)\s+der\s+Antragsgegner\b",
    r"\bwird\s+beantragt\b",
    r"^\s*Antr(?:ä|ae)ge?\s*:",
    r"\bBeschwerdeschrift\b",
    r"\bErg(?:ä|ae)nzungsschriftsatz\b",
    r"\bSchriftsatz\b",
]

# Terms that identify the party speaking in the first person.
_SELF_TERMS = [
    r"\bder\s+Antragsgegner\s+(?:erg(?:ä|ae)nzt|überreicht|ueberreicht|beantragt|macht)\b",
    r"\bich\s+beantrage\b",
    r"\bin\s+Selbstvertretung\b",
    r"\bDer\s+Antragsgegner\s+f(?:ü|ue)hrt\s+das\s+Verfahren\b",
]

# Markers that someone *else* is the author. A court cover letter forwarding a
# lawyer's brief ("anliegenden Schriftsatz erhalten Sie zur Kenntnisnahme") or a
# lawyer's own letterhead both put the document on the opponent's side.
_OPPONENT_TERMS = [
    r"\bBeschwerdeerwiderung\b",
    r"\bder\s+Antragstellerin\s+zu\s+entgegnen\b",
    r"\bGegenseite\b",
    r"\bVerfahrensbevollm(?:ä|ae)chtigte\s+der\s+Antragstellerin\b",
    r"erhalten\s+Sie\s+zur\s+Kenntnisnahme",
    r"\bAbsenderzeile\s*:",
    r"^\s*Schriftsatz\s*[-–]\s*Rechtsanw(?:ä|ae)ltin",
    r"\bnamens\s+und\s+im\s+Auftrag\b",
    r"\bVH\s+von\s+H(?:ö|oe)veling\b",
]


@dataclass
class DocRole:
    role: str
    confidence: str
    evidence: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "notes": self.notes,
        }


# ---------------------------------------------------------------------------
# 1b. Which court, and when
# ---------------------------------------------------------------------------

# A case can collect several decisions: first instance, then appeal. Treating them
# as interchangeable makes the engine read the *oldest* one as "the decision under
# review" and miss that the appellate court already ruled on a point. The stage and
# the date are what let a caller order them.
_COURT_STAGE_PATTERNS: List[Tuple[str, str]] = [
    # (regex, stage). Longest specific names first: "Oberlandesgericht" contains
    # "Landgericht", so a naive search would classify an OLG decision as LG.
    (r"\bBundesgerichtshof\b|\bBGH\b", "bundesgerichtshof"),
    (r"\bOberlandesgericht\b|\bOLG\b", "oberlandesgericht"),
    (r"\bLandgericht\b|\bLG\b", "landgericht"),
    (r"\bAmtsgericht\b|\bAG\b|\bFamiliengericht\b", "amtsgericht"),
    (r"\bVerwaltungsgericht\b|\bVG\b", "verwaltungsgericht"),
    (r"\bOberverwaltungsgericht\b|\bOVG\b|\bVerwaltungsgerichtshof\b|\bVGH\b", "oberverwaltungsgericht"),
    (r"\bFinanzgericht\b|\bFG\b", "finanzgericht"),
    (r"\bSozialgericht\b|\bSG\b", "sozialgericht"),
    (r"\bLandessozialgericht\b|\bLSG\b", "landessozialgericht"),
    (r"\bBundessozialgericht\b|\bBSG\b", "bundessozialgericht"),
    (r"\bBundesverwaltungsgericht\b|\bBVerwG\b", "bundesverwaltungsgericht"),
    (r"\bBundesverfassungsgericht\b|\bBVerfG\b", "bundesverfassungsgericht"),
]

# Appeal rank: a higher number is a later stage in the same case.
_STAGE_RANK = {
    "amtsgericht": 1,
    "landgericht": 2,
    "oberlandesgericht": 3,
    "bundesgerichtshof": 4,
    "verwaltungsgericht": 1,
    "oberverwaltungsgericht": 2,
    "bundesverwaltungsgericht": 3,
    "finanzgericht": 1,
    "sozialgericht": 1,
    "landessozialgericht": 2,
    "bundessozialgericht": 3,
    "bundesverfassungsgericht": 5,
}

_GERMAN_MONTHS = {
    "januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5,
    "juni": 6, "juli": 7, "august": 8, "september": 9, "oktober": 10,
    "november": 11, "dezember": 12,
}

# Dates as a German decision writes them: "9. Dezember 2026", "19.10.2026".
_DATE_PATTERNS = [
    r"\b(\d{1,2})\.\s*([A-Za-zÄÖÜäöü]{3,12})\s+(\d{4})\b",
    r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b",
]

# Words with which a decision states when it decided. A decision announces its own
# date in the sentence carrying one of these, so the search anchors on them instead
# of on a date prefix. The prefix is unreliable because a PDF page footer cuts into
# that sentence: the footer's file number and page marker land between the judge's
# name and the date, leaving the date without the "am" or "vom" that preceded it.
_DECISION_VERB_ANCHORS = ("beschlossen", "für recht erkannt", "erlassen")

# A date is not the decision date when the text just before it says whose birth date
# or which hearing it is. Both stand in the same heading, ahead of the decision date,
# and would otherwise be read as the date of the decision.
_NON_DECISION_DATE_MARKERS = (
    "geboren", "geb.", "geburt",
    "verhandlung", "termin", "erörterung", "anhörung",
)

# How far before a date to look for such a marker.
_DATE_CONTEXT_CHARS = 60

# Upper bound for the letterhead search in `detect_court_stage`. The decision verb
# is the real cut; this only keeps the search finite for documents that phrase it
# differently ("... wird beschlossen", an order without a verb).
_STAGE_SEARCH_CHARS = 3000

# A decision can rule *provisionally*, without deciding the case. An appellate court
# suspending enforcement under § 64 Abs. 3 FamFG does exactly that: it regulates the
# interim state and leaves the merits for a later decision. Such a ruling settles
# nothing -- the point is neither decided nor open in the ordinary sense. Missing
# this distinction makes the engine report a preliminary order as a final outcome.
_PROVISIONAL_MARKERS = (
    r"vorl(?:ä|ae)ufige\s+(?:Regelung|Anordnung|Ma(?:ß|ss)nahme)",
    r"einstweilige\s+Anordnung",
    r"Aussetzung\s+der\s+Vollziehung",
    r"bis\s+zur\s+Endentscheidung",
    r"\b64\s+Abs\.?\s*3\s+FamFG",
)

# How much of the decision to scan for those markers: the tenor and the reasoning
# that explains the tenor, not the whole document (a cited case may discuss them).
_PROVISIONAL_SEARCH_CHARS = 12000


def detect_court_stage(text: str) -> Optional[str]:
    """Return the court stage a document names as the one that decided, or None.

    The deciding court is named in the letterhead, *before* the sentence that
    carries the decision verb ("... hat das Oberlandesgericht ... am 9. Dezember
    2026 beschlossen:"). Every court named after that sentence is a citation: a
    decision that quotes the Bundesgerichtshof does not become a BGH decision,
    otherwise every instance that cites case law would rank as the highest.

    The cut is therefore the first decision verb, with an upper bound as a
    fallback for documents that phrase it differently.
    """
    head = text[:_STAGE_SEARCH_CHARS]
    lowered = head.lower()
    cut = len(head)
    for anchor in _DECISION_VERB_ANCHORS:
        pos = lowered.find(anchor)
        if pos != -1:
            cut = min(cut, pos)
    letterhead = head[:cut]
    for pattern, stage in _COURT_STAGE_PATTERNS:
        if re.search(pattern, letterhead, re.IGNORECASE):
            return stage
    return None


def stage_rank(stage: Optional[str]) -> int:
    """Rank of a court stage inside one case; unknown stages rank 0."""
    return _STAGE_RANK.get(stage or "", 0)


def detect_provisional_ruling(text: str) -> Dict[str, Any]:
    """Say whether a decision rules provisionally, and on what evidence.

    A provisional ruling does not decide the case. The appellate court may suspend
    enforcement under § 64 Abs. 3 FamFG and regulate the interim state; the merits
    remain open and are decided later. Treating such a ruling as a final outcome
    would report a point as settled that nobody has settled.

    Returns `{"provisional": bool, "evidence": [marker, ...]}`. Two independent
    markers are required, for the same reason `classify_document` requires two: a
    single phrase also appears in a decision that merely *cites* a provisional
    order, and one mention must not reclassify the whole document.
    """
    head = text[:_PROVISIONAL_SEARCH_CHARS]
    hits: List[str] = []
    for pattern in _PROVISIONAL_MARKERS:
        if re.search(pattern, head, re.IGNORECASE):
            hits.append(pattern)
    return {"provisional": len(hits) >= 2, "evidence": hits}


def _parse_date(match: "re.Match[str]") -> Optional[str]:
    """Turn a match of _DATE_PATTERNS into an ISO date, or None if it is no date."""
    day = int(match.group(1))
    if match.group(2).isdigit():
        month = int(match.group(2))
    else:
        month = _GERMAN_MONTHS.get(match.group(2).lower(), 0)
    year = int(match.group(3))
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return None
    return f"{year:04d}-{month:02d}-{day:02d}"


def _is_non_decision_date(text: str, start: int) -> bool:
    """True if the date at `start` is a birth date or a hearing date, not the decision."""
    context = text[max(0, start - _DATE_CONTEXT_CHARS) : start].lower()
    return any(marker in context for marker in _NON_DECISION_DATE_MARKERS)


def _last_date_before(text: str, limit: int) -> Optional[str]:
    """Return the last date of the heading that lies before `limit`, if any.

    A decision writes its date right before the verb ("... am 9. Dezember 2026
    beschlossen:"), so the date closest to that verb is the one to take.
    """
    best: Optional[Tuple[int, str]] = None
    for pattern in _DATE_PATTERNS:
        for m in re.finditer(pattern, text[:limit], re.IGNORECASE):
            if _is_non_decision_date(text, m.start()):
                continue
            iso = _parse_date(m)
            if iso and (best is None or m.start() > best[0]):
                best = (m.start(), iso)
    return best[1] if best else None


def detect_decision_date(text: str) -> Optional[str]:
    """Return the ISO date on which the document says it was decided.

    Two paths, in this order:

    1. The sentence that carries the decision verb ("... hat ... am 9. Dezember
       2026 beschlossen:") is located, and the last date before the verb is taken.
       This survives page footers that cut into that sentence.
    2. If no decision verb is found, the first date of the heading that is neither
       a birth date nor a hearing date is taken.

    Both paths stay inside the first 3000 characters: dates further down are the
    procedural history (service dates, earlier decisions) and would misorder two
    decisions of the same case.
    """
    head = text[:3000]

    lowered = head.lower()
    for anchor in _DECISION_VERB_ANCHORS:
        pos = lowered.find(anchor)
        if pos != -1:
            iso = _last_date_before(head, pos)
            if iso:
                return iso

    for pattern in _DATE_PATTERNS:
        for m in re.finditer(pattern, head, re.IGNORECASE):
            if _is_non_decision_date(head, m.start()):
                continue
            iso = _parse_date(m)
            if iso:
                return iso
    return None


def order_decisions(
    decisions: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Order decision documents from oldest to newest instance.

    Key is (stage rank, date, file name): the stage decides first because a higher
    court is later in the same case even if a date is missing; the date orders two
    decisions of the same court; the name makes the result deterministic.
    """
    rows: List[Dict[str, Any]] = []
    for name, text in decisions.items():
        stage = detect_court_stage(text)
        provisional = detect_provisional_ruling(text)
        rows.append({
            "document": name,
            "stage": stage,
            "stage_rank": stage_rank(stage),
            "date": detect_decision_date(text),
            # A provisional ruling is ordered by stage and date like any other, but
            # it must not be mistaken for a final decision by the caller.
            "provisional": provisional["provisional"],
            "provisional_evidence": provisional["evidence"],
        })
    rows.sort(key=lambda r: (r["stage_rank"], r["date"] or "", r["document"]))
    return rows


def _find(text: str, patterns: List[str]) -> List[str]:
    """Return the patterns that match, with a short surrounding snippet."""
    hits: List[str] = []
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            snippet = " ".join(text[max(0, m.start() - 30) : m.end() + 60].split())
            hits.append(f"{pat} -> …{snippet}…")
    return hits


def classify_document(text: str) -> DocRole:
    """Decide what a document *is*, from its own text.

    Order matters: a Beschluss also contains the words "Antragsgegner" and
    "Beschwerde" (in its Rechtsbehelfsbelehrung), so the decision markers are
    tested first and a document that carries them is never a brief.
    """
    beschluss_hits = _find(text, _BESCHLUSS_MARKERS)
    einreichung_hits = _find(text, _EINREICHUNG_MARKERS)

    if beschluss_hits and len(beschluss_hits) >= 2:
        return DocRole(
            role=ROLE_BESCHLUSS,
            confidence="hoch",
            evidence=beschluss_hits,
            notes=["Beschluss-Marker überwiegen; Rechtsbehelfsbelehrung ist Teil des Beschlusses, kein Schriftsatz-Indiz."],
        )

    if einreichung_hits:
        self_hits = _find(text, _SELF_TERMS)
        opp_hits = _find(text, _OPPONENT_TERMS)
        # A forwarding cover letter from the court ("anliegenden Schriftsatz
        # erhalten Sie zur Kenntnisnahme") or a lawyer's letterhead outweighs a
        # stray "Selbstvertretung" mention, because it identifies the *author*.
        if opp_hits and not self_hits:
            return DocRole(
                role=ROLE_FREMDE_EINREICHUNG,
                confidence="hoch" if len(opp_hits) >= 2 else "mittel",
                evidence=einreichung_hits + opp_hits,
                notes=["Fremdautorschaft belegt (Kanzlei-/Gerichtsschreiben, kein eigener Antrag)."],
            )
        if opp_hits and self_hits:
            # Our own OLG package is both an Erwiderung and our own submission.
            # Resolve by which side actually files something: an explicit own
            # Antragstellung wins, otherwise the document stays ambiguous.
            explicit_own = _find(text, _SELF_TERMS[:2])
            if explicit_own:
                return DocRole(
                    role=ROLE_EIGENE_EINREICHUNG,
                    confidence="mittel",
                    evidence=einreichung_hits + explicit_own,
                    notes=[
                        "Enthält Gegner-Marker, aber auch eine eigene Antragstellung; "
                        "als eigene Einreichung gewertet."
                    ],
                )
            return DocRole(
                role=ROLE_UNBEKANNT,
                confidence="niedrig",
                evidence=einreichung_hits + self_hits + opp_hits,
                notes=["Eigen- und Fremdmarker ohne eindeutige Autorschaft; nicht geraten."],
            )
        if self_hits:
            return DocRole(
                role=ROLE_EIGENE_EINREICHUNG,
                confidence="hoch" if len(self_hits) >= 2 else "mittel",
                evidence=einreichung_hits + self_hits,
                notes=[],
            )

    return DocRole(
        role=ROLE_UNBEKANNT,
        confidence="niedrig",
        evidence=beschluss_hits + einreichung_hits,
        notes=["Weder Beschluss- noch Einreichungsmerkmale eindeutig; keine Zuordnung geraten."],
    )


# ---------------------------------------------------------------------------
# 2. Legal-history status
# ---------------------------------------------------------------------------

STATUS_IN_HISTORY = "IN_LEGAL_HISTORY"
STATUS_CITED_NOT_HELD = "CITED_BUT_NOT_HELD"
STATUS_NOT_IN_HISTORY = "NOT_IN_LEGAL_HISTORY"

# Gerichtsaktenzeichen: 99 F 111/26, 7 UF 222/26, XII ZB 238/15, 1 BvR 1429/78
_FILE_NUMBER_RE = re.compile(
    r"\b(?:[IVXLC]{1,4}\s+)?"
    r"(?:[A-Z]{1,3}\s+)?"
    r"(?:\d{1,2}\s+)?"
    r"[A-Z]{1,4}\s+\d{1,4}\s*/\s*\d{2,4}\b"
)
# BVerfGE volume/page: "BVerfGE 31, 194"
_BVERFGE_RE = re.compile(r"BVerfGE\s+(\d{1,3})\s*,\s*(\d{1,4})")

# Words that look like a file number but are not (statutes, dates, amounts).
_FILE_NUMBER_STOPWORDS = {
    "ABS", "ART", "NR", "SATZ", "S", "BGB", "FAMFG", "ZPO", "SGB", "GG",
    "EMRK", "BVERFGG", "AZ", "GZ", "VOM", "SEITE", "TEL", "FAX",
}


def extract_file_numbers(text: str) -> List[str]:
    """Every court file number the text mentions, normalised to `X N/m`."""
    out: List[str] = []
    for m in _FILE_NUMBER_RE.finditer(text):
        raw = " ".join(m.group(0).split())
        head = raw.split()[0].upper()
        if head in _FILE_NUMBER_STOPWORDS:
            continue
        # Reject things that are obviously dates or amounts.
        if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{2,4}", raw):
            continue
        norm = re.sub(r"\s*/\s*", "/", raw).upper()
        if norm not in out:
            out.append(norm)
    return out


def _normalise_az(az: str) -> str:
    return re.sub(r"[^A-Z0-9/]", "", az.upper())


# Labels under which a document names *its own* file number. A number that only
# appears in the running text is a citation of someone else's decision.
_OWN_AZ_LABELS = [
    r"Gesch(?:ä|ae)ftszeichen(?:\s+OLG\s+\w+)?\s*\*{0,2}\s*:\s*\*{0,2}\s*",
    r"Aktenzeichen\s*\*{0,2}\s*:\s*\*{0,2}\s*",
    r"\(Az\.\s*",
    r"Az\.\s*:\s*",
]


def _own_file_numbers(text: str) -> List[str]:
    """File numbers the document claims as its OWN, from header fields only.

    The label must be followed by a number *on the same line*. A window of N
    characters is wrong: `Geschäftszeichen: 99 F 111/26` is followed, a few lines
    later, by a citation of `XII ZB 238/15`, and a character window would swallow
    that citation as if the document owned it.
    """
    own: List[str] = []

    def add(raw: str) -> None:
        norm = _normalise_az(raw)
        if norm not in {_normalise_az(o) for o in own}:
            own.append(norm)

    head = text[:1500]
    for line in head.splitlines():
        for label in _OWN_AZ_LABELS:
            m = re.search(label, line, re.IGNORECASE)
            if not m:
                continue
            for az in extract_file_numbers(line[m.start() :]):
                add(az)
            break

    # A Beschluss prints its Geschäftszeichen as a running page header
    # ("99 F 111/26   Seite 2"). That is still its own number.
    for m in re.finditer(r"^\s*([0-9]{1,2}\s+[A-Z]{1,3}\s+\d+\s*/\s*\d{2,4})\s+Seite\s+\d+", text, re.MULTILINE):
        add(m.group(1))

    return own


@dataclass
class HistoryRegistry:
    """What the corpus already knows, indexed by the identifiers we can match on."""

    file_numbers: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    bverfge_pages: Dict[Tuple[int, int], Dict[str, Any]] = field(default_factory=dict)
    ledger_citations: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_corpus(cls, ctx: Dict[str, Any]) -> "HistoryRegistry":
        reg = cls()
        for case_id, case in (ctx.get("all_cases_by_id") or {}).items():
            az = case.get("file_number") or ""
            if az:
                reg.file_numbers[_normalise_az(az)] = {
                    "case_id": case_id,
                    "court": case.get("court"),
                    "date": case.get("decision_date"),
                    "file_number": az,
                    "has_full_text": bool(case.get("full_text")),
                }
        ledger_path = ROOT_DIR / "corpus" / "citation_coverage_ledger.json"
        if ledger_path.exists():
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            for cit in ledger.get("citations", []):
                cited = cit.get("citation", "")
                m = _BVERFGE_RE.search(cited)
                if m:
                    reg.bverfge_pages[(int(m.group(1)), int(m.group(2)))] = cit
                reg.ledger_citations[cited.upper()] = cit
        return reg


def legal_history_status(text: str, reg: HistoryRegistry) -> Dict[str, Any]:
    """Two independent questions, deliberately not collapsed into one label.

    (a) Is *this document* already recorded as a decision somewhere? That is
        decided solely by its own file number. A Beschluss issued in October
        2026 has no such record -- that is the normal case, not a defect, and it
        is the reason the document cannot be verified against precedent.

    (b) Which precedents does it *cite*, and do we hold their text? A citation
        is a claim about another document, so it never makes this one "known".
    """
    azs = extract_file_numbers(text)
    own_raw = _own_file_numbers(text)
    own_norm = {_normalise_az(a) for a in own_raw}

    matched, cited_azs = [], []
    for az in azs:
        key = _normalise_az(az)
        if key not in own_norm:
            # A number in the body refers to another proceeding.
            cited_azs.append({"file_number": az, "held": key in reg.file_numbers})
            continue
        if key in reg.file_numbers:
            matched.append({"file_number": az, **reg.file_numbers[key]})

    # BVerfGE volume/page citations: "we hold the text" differs from "we know it
    # exists because it is quoted elsewhere", and both differ from unknown.
    bverfge_seen = []
    for m in _BVERFGE_RE.finditer(text):
        vol, page = int(m.group(1)), int(m.group(2))
        entry = reg.bverfge_pages.get((vol, page))
        bverfge_seen.append(
            {
                "citation": f"BVerfGE {vol}, {page}",
                "known_to_ledger": entry is not None,
                "full_text_held": bool(entry and entry.get("available")),
                "provider": (entry or {}).get("provider"),
            }
        )

    if matched:
        status = STATUS_IN_HISTORY
    elif own_norm:
        # Own file number known, but no decision under it in the corpus: this is
        # a live proceeding, which is exactly the "not yet in legal history" case.
        status = STATUS_NOT_IN_HISTORY
    elif bverfge_seen or cited_azs:
        # No own file number at all, but it cites things we can check.
        status = STATUS_CITED_NOT_HELD
    else:
        status = STATUS_NOT_IN_HISTORY

    return {
        "status": status,
        "own_file_numbers": own_raw,
        "own_record_found": matched,
        "requires_own_intake_record": not matched,
        "cited_proceedings": cited_azs,
        "bverfge_citations": bverfge_seen,
        "precedent_text_unavailable": [
            b["citation"] for b in bverfge_seen if not b["full_text_held"]
        ],
    }


# ---------------------------------------------------------------------------
# 3. Formal audit of a Beschluss
# ---------------------------------------------------------------------------

PASS = "PASS"
FAIL = "FAIL"
NOT_APPLICABLE = "NICHT_ANWENDBAR"


def _check(
    check_id: str,
    norm: str,
    question: str,
    outcome: str,
    finding: str,
    span: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "id": check_id,
        "norm": norm,
        "question": question,
        "outcome": outcome,
        "finding": finding,
        "span": span,
    }


def _span(text: str, pattern: str, width: int = 140) -> Optional[str]:
    m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if not m:
        return None
    return " ".join(text[max(0, m.start() - 20) : m.end() + width].split())


def audit_beschluss(text: str) -> Dict[str, Any]:
    """Formal and structural checks that are decidable from the decision's text."""
    checks: List[Dict[str, Any]] = []

    # § 38 Abs. 2 Nr. 1 FamFG -- parties designated
    has_parties = bool(re.search(r"^\s*(?:In\s+der\s+Familiensache|Betreff)", text, re.MULTILINE))
    checks.append(
        _check(
            "B01", "§ 38 Abs. 2 Nr. 1 FamFG",
            "Sind die Beteiligten und ihre Bevollmächtigten bezeichnet?",
            PASS if has_parties else FAIL,
            "Beteiligtenbezeichnung vorhanden." if has_parties else "Keine Beteiligtenbezeichnung gefunden.",
            _span(text, r"In\s+der\s+Familiensache"),
        )
    )

    # § 38 Abs. 2 Nr. 2 FamFG -- court and judges
    # The check is that the decision names the court and the judge who took part.
    # Which court that is follows from the proceeding, not from this module.
    court = re.search(
        r"(?:Amtsgericht|Verwaltungsgericht|Oberverwaltungsgericht|Landgericht|Oberlandesgericht|Sozialgericht|Finanzgericht)"
        r"\s+\w[\w\-]*(?:\s*-\s*\w[\w\-]*\s*-\s*\w[\w\-]*)?",
        text,
    )
    judge = re.search(
        r"durch\s+(?:die|den)\s+(?:Richterin|Richter)\s+am\s+\w+\s+([A-ZÄÖÜ][\w\-]+)",
        text,
    )
    checks.append(
        _check(
            "B02", "§ 38 Abs. 2 Nr. 2 FamFG",
            "Sind Gericht und mitwirkende Gerichtspersonen bezeichnet?",
            PASS if (court and judge) else FAIL,
            (
                f"Gericht: {court.group(0).strip()}; Gerichtsperson: {judge.group(1)}."
                if (court and judge)
                else "Gericht oder mitwirkende Gerichtsperson nicht sicher feststellbar."
            ),
            judge.group(0) if judge else None,
        )
    )

    # § 38 Abs. 2 Nr. 3 FamFG -- Beschlussformel present
    has_formel = bool(re.search(r"beschlossen\s*:", text, re.IGNORECASE))
    checks.append(
        _check(
            "B03", "§ 38 Abs. 2 Nr. 3 FamFG",
            "Ist eine Beschlussformel (Tenor) vorhanden?",
            PASS if has_formel else FAIL,
            "Beschlussformel durch „beschlossen:“ eingeleitet." if has_formel else "Keine Beschlussformel gefunden.",
            _span(text, r"beschlossen\s*:"),
        )
    )

    # § 38 Abs. 3 S. 1 FamFG -- reasons
    has_reasons = bool(re.search(r"^\s*Gr(?:ü|ue)nde\s*:", text, re.MULTILINE))
    checks.append(
        _check(
            "B04", "§ 38 Abs. 3 S. 1 FamFG",
            "Ist der Beschluss begründet?",
            PASS if has_reasons else FAIL,
            "Begründung vorhanden." if has_reasons else "Keine Begründung gefunden.",
            _span(text, r"^\s*Gr(?:ü|ue)nde\s*:", 80),
        )
    )

    # § 38 Abs. 3 S. 2 FamFG -- signature.
    # The function title occurs twice: once in the header ("durch die Richterin
    # am Verwaltungsgericht Musterstadt") and once as the signature block at the
    # foot. Only the last occurrence, with the name on its own line above it, is
    # a signature.
    sig_matches = []
    if judge:
        sig_matches = list(
            re.finditer(
                r"\n[ \t]*" + re.escape(judge.group(1))
                + r"[ \t]*\n[ \t]*(?:Richterin|Richter)\s+am\s+\w+",
                text,
            )
        )
    signed = bool(sig_matches)
    checks.append(
        _check(
            "B05", "§ 38 Abs. 3 S. 2 FamFG",
            "Ist der Beschluss unterschrieben?",
            PASS if signed else FAIL,
            "Namenszeichen mit Funktionsbezeichnung am Dokumentende vorhanden." if signed else "Keine Unterschrift feststellbar.",
            " ".join(sig_matches[-1].group(0).split()) if signed else None,
        )
    )

    # § 38 Abs. 3 S. 3 FamFG -- date of handover to the registry
    handover = re.search(r"(?:Übergabe|Uebergabe)\s+an\s+die\s+Gesch(?:ä|ae)ftsstelle\s+am\s+(\d{2}\.\d{2}\.\d{4})", text, re.IGNORECASE)
    checks.append(
        _check(
            "B06", "§ 38 Abs. 3 S. 3 FamFG",
            "Ist das Erlass-/Übergabedatum vermerkt?",
            PASS if handover else FAIL,
            f"Übergabe an die Geschäftsstelle am {handover.group(1)}." if handover else "Kein Übergabedatum vermerkt.",
            handover.group(0) if handover else None,
        )
    )

    # § 39 FamFG -- Rechtsbehelfsbelehrung
    belehrung = bool(re.search(r"Rechtsbehelfsbelehrung", text, re.IGNORECASE))
    checks.append(
        _check(
            "B07", "§ 39 FamFG",
            "Enthält der Beschluss eine Rechtsbehelfsbelehrung?",
            PASS if belehrung else FAIL,
            "Rechtsbehelfsbelehrung vorhanden." if belehrung else "Rechtsbehelfsbelehrung fehlt.",
            _span(text, r"Rechtsbehelfsbelehrung", 60),
        )
    )

    # § 81 Abs. 1 S. 3 FamFG -- costs decided
    costs_tenor = _span(text, r"Die\s+Kosten\s+des\s+Verfahrens\s+werden[^.]{0,120}\.", 20)
    checks.append(
        _check(
            "B08", "§ 81 Abs. 1 S. 3 FamFG",
            "Ist über die Kosten entschieden?",
            PASS if costs_tenor else FAIL,
            "Kostenentscheidung im Tenor vorhanden." if costs_tenor else "Keine Kostenentscheidung gefunden.",
            costs_tenor,
        )
    )

    # Tenor/Gründe consistency on costs -- a genuine contradiction is a defect.
    tenor_aufhebung = bool(re.search(r"Kosten\s+des\s+Verfahrens\s+werden[^.]{0,80}aufgehoben", text, re.IGNORECASE))
    gruende_auferlegung = bool(re.search(r"Kosten\s+(?:f(?:ü|ue)r\s+das\s+Verfahren\s+)?aufzuerlegen", text, re.IGNORECASE))
    if tenor_aufhebung and gruende_auferlegung:
        checks.append(
            _check(
                "B09", "§ 38 Abs. 3 S. 1 FamFG i. V. m. § 81 Abs. 1 FamFG",
                "Stimmen Tenor und Gründe in der Kostenentscheidung überein?",
                FAIL,
                "Tenor hebt die Kosten auf, die Gründe sprechen von Auferlegung — die Entscheidung widerspricht sich.",
                _span(text, r"Kosten\s+(?:f(?:ü|ue)r\s+das\s+Verfahren\s+)?aufzuerlegen"),
            )
        )
    else:
        checks.append(
            _check(
                "B09", "§ 38 Abs. 3 S. 1 FamFG i. V. m. § 81 Abs. 1 FamFG",
                "Stimmen Tenor und Gründe in der Kostenentscheidung überein?",
                PASS,
                "Kein Widerspruch zwischen Tenor und Gründen festgestellt.",
                costs_tenor,
            )
        )

    # Verhältnismäßigkeit: was a milder means even mentioned? Purely lexical.
    milder = re.search(r"milder(?:e[sr]?|er)?\s+(?:Mittel|Ma(?:ß|ss)nahme)", text, re.IGNORECASE)
    checks.append(
        _check(
            "B10", "§ 1666a Abs. 1 S. 1 BGB / Art. 6 Abs. 2 S. 1 GG",
            "Wird ein milderes Mittel als Alternative erwogen?",
            PASS if milder else FAIL,
            "Milderes Mittel ausdrücklich erörtert." if milder else "Kein milderes Mittel im Beschluss erwogen oder benannt.",
            milder.group(0) if milder else None,
        )
    )

    failures = [c for c in checks if c["outcome"] == FAIL]
    return {
        "checks": checks,
        "failures": [c["id"] for c in failures],
        "failure_count": len(failures),
        "checked": len([c for c in checks if c["outcome"] != NOT_APPLICABLE]),
        "verdict": "FORMFEHLER_FESTGESTELLT" if failures else "KEINE_FORMALEN_FEHLER_FESTGESTELLT",
        "scope_note": (
            "Nur textlich entscheidbare Form- und Strukturmerkmale. "
            "Keine Aussage über die inhaltliche Richtigkeit der Entscheidung."
        ),
    }


# ---------------------------------------------------------------------------
# 4. Formal audit of a submission (Einreichung)
# ---------------------------------------------------------------------------

def audit_einreichung(text: str) -> Dict[str, Any]:
    checks: List[Dict[str, Any]] = []

    checks.append(
        _check(
            "E01", "§ 64 Abs. 2 FamFG",
            "Ist ein Adressat (Gericht mit Anschrift) angegeben?",
            PASS if re.search(r"An\s+das\s|Amtsgericht\s+\w+", text) else FAIL,
            "Adressat vorhanden." if re.search(r"An\s+das\s|Amtsgericht\s+\w+", text) else "Kein Adressat gefunden.",
            _span(text, r"An\s+das\s", 80),
        )
    )

    az = re.search(r"(?:Gesch(?:ä|ae)ftszeichen|Az\.)\s*:?\s*([0-9]+\s*[A-Z]{1,3}\s*\d+\s*/\s*\d+)", text)
    checks.append(
        _check(
            "E02", "§ 64 Abs. 2 S. 3 FamFG",
            "Ist das Geschäftszeichen des angefochtenen Verfahrens angegeben?",
            PASS if az else FAIL,
            f"Geschäftszeichen: {az.group(1)}." if az else "Kein Geschäftszeichen gefunden.",
            az.group(0) if az else None,
        )
    )

    designates = re.search(
        r"(?:Angefochtene\s+Entscheidung|Beschluss\s+des\s+Amtsgerichts\s+\w+\s+vom\s+\d{2}\.\d{2}\.\d{4})",
        text,
        re.IGNORECASE,
    )
    checks.append(
        _check(
            "E03", "§ 64 Abs. 2 S. 3 FamFG",
            "Wird der angefochtene Beschluss bezeichnet?",
            PASS if designates else FAIL,
            "Angefochtene Entscheidung bezeichnet." if designates else "Angefochtene Entscheidung nicht bezeichnet.",
            designates.group(0) if designates else None,
        )
    )

    erklaerung = re.search(r"(?:lege\s+ich\s+|\bwird\s+)?Beschwerde\s+(?:gegen|ein)", text, re.IGNORECASE)
    checks.append(
        _check(
            "E04", "§ 64 Abs. 2 S. 3 FamFG",
            "Enthält der Schriftsatz die Erklärung, dass Beschwerde eingelegt wird?",
            PASS if erklaerung else FAIL,
            "Beschwerdeerklärung vorhanden." if erklaerung else "Keine ausdrückliche Beschwerdeerklärung gefunden.",
            _span(text, r"Beschwerde\s+(?:gegen|ein)", 100),
        )
    )

    selbst = re.search(r"Selbstvertretung\s+nach\s+§\s*10\s+Abs\.?\s*1\s+FamFG", text)
    # A signature is only proven by an explicit signing marker or a self-
    # representation clause; the name itself is case data, not engine logic.
    signatur = re.search(r"(?:gez\.|Unterschrift)", text)
    checks.append(
        _check(
            "E05", "§ 64 Abs. 2 S. 2 FamFG / § 10 Abs. 1 FamFG",
            "Ist die Einreichung unterzeichnet bzw. die Selbstvertretung ausgewiesen?",
            PASS if (selbst or signatur) else FAIL,
            (
                "Selbstvertretung nach § 10 Abs. 1 FamFG ausgewiesen."
                if selbst
                else ("Unterzeichnung erkennbar." if signatur else "Weder Unterzeichnung noch Selbstvertretungsausweis gefunden.")
            ),
            selbst.group(0) if selbst else None,
        )
    )

    has_antraege = bool(re.search(r"^\s*(?:#+\s*)?(?:\d+\.\s*)?(?:Hauptantrag|Antrag|Antr(?:ä|ae)ge)\b", text, re.MULTILINE))
    checks.append(
        _check(
            "E06", "§ 65 Abs. 1 FamFG",
            "Sind bestimmte Anträge formuliert?",
            PASS if has_antraege else FAIL,
            "Anträge ausdrücklich formuliert." if has_antraege else "Keine ausdrücklich formulierten Anträge gefunden.",
            _span(text, r"Hauptantrag|^\s*Antrag\b", 80),
        )
    )

    # The filing must name the deadline it is meeting. "Die Beschwerdefrist
    # beträgt einen Monat" is the same statement as "binnen eines Monats", so the
    # pattern allows the verb in between instead of requiring adjacency.
    frist = re.search(
        r"(?:Frist|binnen)[^.]{0,60}?(?:einem\s+Monat|einen\s+Monat|1\s+Monat|zwei\s+Wochen|zwei\s+Monaten)",
        text,
        re.IGNORECASE,
    )
    checks.append(
        _check(
            "E07", "§ 63 Abs. 1 FamFG",
            "Wird die Beschwerdefrist benannt?",
            PASS if frist else FAIL,
            "Frist benannt." if frist else "Frist nicht ausdrücklich benannt.",
            frist.group(0) if frist else None,
        )
    )

    failures = [c for c in checks if c["outcome"] == FAIL]
    return {
        "checks": checks,
        "failures": [c["id"] for c in failures],
        "failure_count": len(failures),
        "checked": len(checks),
        "verdict": "FORMVORaussetzungen_UNVOLLSTAENDIG" if failures else "FORMVORaussetzungen_VOLLSTAENDIG",
        "scope_note": "Prüft nur die gesetzlichen Mindestangaben, nicht die inhaltliche Tragfähigkeit.",
    }


# ---------------------------------------------------------------------------
# 5. Intake run
# ---------------------------------------------------------------------------

def intake_document(name: str, text: str, reg: HistoryRegistry) -> Dict[str, Any]:
    role = classify_document(text)
    history = legal_history_status(text, reg)

    record: Dict[str, Any] = {
        "document": name,
        "chars": len(text),
        "role": role.as_dict(),
        "legal_history": history,
    }

    if role.role == ROLE_BESCHLUSS:
        record["audit"] = audit_beschluss(text)
        record["audit_kind"] = "beschluss"
    elif role.role in (ROLE_EIGENE_EINREICHUNG, ROLE_FREMDE_EINREICHUNG):
        record["audit"] = audit_einreichung(text)
        record["audit_kind"] = "einreichung"
    else:
        record["audit"] = None
        record["audit_kind"] = None
        record["needs_manual_triage"] = True

    return record


def run_intake(filings: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    from corpus.loader import build_full_legal_context

    if filings is None:
        from examples.filing_audit import load_filings

        filings = load_filings()

    ctx = build_full_legal_context()
    reg = HistoryRegistry.from_corpus(ctx)

    records = []
    for name, text in sorted(filings.items()):
        if not text.strip():
            continue
        records.append(intake_document(name, text, reg))

    by_role: Dict[str, List[str]] = {}
    for r in records:
        by_role.setdefault(r["role"]["role"], []).append(r["document"])

    novel = [r["document"] for r in records if r["legal_history"]["status"] == STATUS_NOT_IN_HISTORY]
    unknown_role = [r["document"] for r in records if r["role"]["role"] == ROLE_UNBEKANNT]

    report = {
        "documents": len(records),
        "by_role": by_role,
        "novel_objects_not_in_legal_history": novel,
        "documents_needing_manual_triage": unknown_role,
        "records": records,
        "corpus_known_file_numbers": len(reg.file_numbers),
    }
    INTAKE_REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main() -> None:
    r = run_intake()
    print(json.dumps(
        {
            "documents": r["documents"],
            "by_role": r["by_role"],
            "novel": r["novel_objects_not_in_legal_history"],
            "manual_triage": r["documents_needing_manual_triage"],
            "report": str(INTAKE_REPORT_PATH),
        },
        indent=2,
        ensure_ascii=False,
    ))
    for rec in r["records"]:
        a = rec.get("audit") or {}
        print(
            f"  {rec['document'][:56]:58} role={rec['role']['role']:20} "
            f"hist={rec['legal_history']['status']:20} "
            f"form_fail={a.get('failure_count', '-')}"
        )


if __name__ == "__main__":
    main()
