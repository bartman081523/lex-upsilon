"""Automatisierter Grundrechtslücken- und Präzedenzfall-Finder
für Sozialrecht und Datenschutzrecht.

Pipeline (eine Gerichtsverfahrens-Methodik auf Korpus-Ebene):

1. **Empirische Dichtemessung** — für jede Konstellation (Grundrecht × Fachnorm ×
   Eingriffsmuster) wird gegen die amtlichen BVerfG-Volltexte (Sean Fobbe
   CE-BVerfG, 9.302 Entscheidungen) geprüft, wie viele Entscheidungen die
   beteiligten Normen überhaupt zitieren. `0` Treffer = kein richterlicher
   Präzedenzfall, also eine offene oder unbefriedigend gelöste Konstellation.
2. **Verfahrenssimulation** — jeder Kandidat läuft als realistischer
   Behördenbescheid/Sachverhalt durch
   `examples.document_intake` (Rollen-/Formprüfung, Fremdrechtsprechung) und
   `examples.filing_coverage` (Rügen-/Tatsachenabdeckung).
3. **Formale Prüfung** — der Sachverhalt wird gegen das ausführbare
   `.p2law`-Modul `corpus/lex/sozialrecht_datenschutz_grundrechte.p2law`
   ausgeführt (Schutzbereich → Eingriff → Verhältnismäßigkeit →
   Verfahrensgarantien → Diskriminierung → Evidenz → Selbstkritik → Urteil).
4. **Abduktion** — `s(CASP)` ermittelt die minimale fehlende Tatsache, die für
   die Rechtfertigung fehlt; sie wird als konkrete Vorlagefrage
   (Art. 100 Abs. 1 GG / Art. 267 AEUV) ausgegeben.

Erzeugt `examples/precedent_gap_report.json` und
`PRECEDENT_GAPS_SOZIAL_DATENSCHUTZ.md`.

Wichtig: Der Finder behauptet keine unveröffentlichten Entscheidungen. Er
markiert Konstellationen, für die im *verifizierten* Korpus **kein** Präzedenzfall
nachweisbar ist, und trennt das ausdrücklich von "Entscheidung existiert, ist aber
nicht im Korpus".
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import lex_upsilon as lu
from corpus.loader import (
    FOBBE_JSON_DIR,
    build_full_legal_context,
    load_fobbe_artifact,
    verify_fobbe_integrity,
)
from dsl_adapters.blawx_parser import parse_blawx
from dsl_adapters.scasp_solver import solve_scasp_query

MODULE_PATH = os.path.join(ROOT_DIR, "corpus", "lex", "sozialrecht_datenschutz_grundrechte.p2law")
from examples.report_paths import report_path  # noqa: E402

REPORT_JSON = str(report_path("precedent_gap_report.json"))
REPORT_MD = str(report_path("precedent_gaps_social_privacy.md"))

# ---------------------------------------------------------------------------
# Kandidaten-Konstellationen.
#
# `norms`   = die Normen, die im Korpus gemeinsam zitiert sein müssen, damit
#             eine Entscheidung als Präzedenzfall für genau diese Kollision gilt.
# `evidence`= Tatsachen für die `.p2law`-Ausführung.
# `facts`   = Prolog-Fakten für die Abduktion.
# ---------------------------------------------------------------------------
CANDIDATES: List[Dict[str, Any]] = [
    {
        "id": "S01_automatisierte_leistungsablehnung",
        "topic": "Sozialrecht",
        "title": "Vollautomatisierte Ablehnung existenzsichernder Leistungen ohne menschliche Prüfung",
        "question": (
            "Darf eine Behörde existenzsichernde Leistungen allein auf Grundlage eines "
            "Scoring-/Matching-Algorithmus ohne individuelle Sachprüfung ablehnen, und welche "
            "Anforderungen folgen aus Art. 1 Abs. 1 i.V.m. Art. 20 Abs. 1 GG sowie Art. 22 DSGVO?"
        ),
        "norms": ["GG_Art_1", "GG_Art_20", "SGB_II_Sec_31", "DSGVO_Art_22"],
        "norms_fallback": ["GG_Art_1", "GG_Art_20", "DSGVO_Art_22", "SGB_X_Sec_44"],
        "evidence": {
            "betrifft_personenbezogene_daten": True,
            "betrifft_existenzminimum": True,
            "betrifft_sozialleistung": True,
            "verkuerzung_festgestellt": True,
            "automatisierte_entscheidung_ohne_mensch": True,
            "gesetzliche_grundlage": True,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": False,
            "milderes_mittel_verfuegbar": True,
            "eingriffstiefe_hoch": True,
            "abwaegung_dokumentiert": False,
            "rechtsweg_eroeffnet": True,
            "entscheidung_begruendet": False,
            "anhoerung_erfolgt": False,
            "akteneinsicht_gewaehrt": False,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "scasp": """
abgelehnt(X) :- bescheid(X), score_unter_schwelle(X), not individuelle_pruefung(X).
individuelle_pruefung(X) :- sachbearbeiter_entscheidung(X).
existenzminimum(X) :- leistungsart(X, existenzsichernd).
rechtswidrig(X) :- abgelehnt(X), existenzminimum(X), not gesetzliche_rechtfertigung(X).
gesetzliche_rechtfertigung(X) :- norm_erlaubt_automatisierung(X), verhaeltnismaessig(X).
verhaeltnismaessig(X) :- milderes_mittel_geprueft(X).
bescheid(fall1).
leistungsart(fall1, existenzsichernd).
score_unter_schwelle(fall1).
""",
        "scasp_query": "rechtswidrig(fall1)",
        "scasp_repair_query": "gesetzliche_rechtfertigung(fall1)",
        "scasp_ground": [("bescheid", ("fall1",)), ("leistungsart", ("fall1", "existenzsichernd")), ("score_unter_schwelle", ("fall1",))],
    },
    {
        "id": "S02_sozialdaten_weitergabe_jugendamt",
        "topic": "Sozialrecht",
        "title": "Weitergabe von Sozialdaten zwischen Leistungsträgern ohne gesetzliche Befugnis",
        "question": (
            "Deckt § 69 ff. SGB X die Datenweitergabe zwischen zwei Leistungsträgern auch dann, "
            "wenn der Betroffene widersprochen hat, oder verlangt Art. 8 GRCh / Art. 8 EMRK eine "
            "normenklare, verhältnismäßige Ermächtigungsgrundlage?"
        ),
        "norms": ["SGB_X_Sec_69", "SGB_X_Sec_67", "GG_Art_2", "GG_Art_1"],
        "norms_fallback": ["SGB_X_Sec_67", "SGB_X_Sec_75", "GG_Art_2"],
        "evidence": {
            "betrifft_personenbezogene_daten": True,
            "betrifft_sozialleistung": True,
            "betrifft_kommunikation": False,
            "verkuerzung_festgestellt": True,
            "heimliche_ueberwachung": False,
            "gesetzliche_grundlage": False,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": True,
            "milderes_mittel_verfuegbar": True,
            "eingriffstiefe_hoch": True,
            "abwaegung_dokumentiert": False,
            "rechtsweg_eroeffnet": True,
            "entscheidung_begruendet": True,
            "anhoerung_erfolgt": False,
            "akteneinsicht_gewaehrt": False,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "scasp": """
weitergabe(X) :- leistungstraeger_a(X), leistungstraeger_b(X), datenuebermittlung(X).
unzulaessig(X) :- weitergabe(X), widerspruch(X), not spezialbefugnis(X).
bescheid(fall2). leistungstraeger_a(fall2). leistungstraeger_b(fall2).
datenuebermittlung(fall2). widerspruch(fall2).
""",
        "scasp_query": "unzulaessig(fall2)",
        "scasp_repair_query": "spezialbefugnis(fall2)",
        "scasp_ground": [
            ("bescheid", ("fall2",)), ("leistungstraeger_a", ("fall2",)),
            ("leistungstraeger_b", ("fall2",)), ("datenuebermittlung", ("fall2",)),
            ("widerspruch", ("fall2",)),
        ],
    },
    {
        "id": "D01_scoring_sozialdaten",
        "topic": "Datenschutzrecht",
        "title": "Scoring auf Sozialdaten als Eingriff in die informationelle Selbstbestimmung",
        "question": (
            "Ist die Bildung eines Persönlichkeitsprofils aus Sozialdaten nach § 28 BDSG / Art. 22 "
            "DSGVO zulässig, wenn der Score mittelbar über die Leistungshöhe entscheidet?"
        ),
        "norms": ["BDSG_Sec_28", "DSGVO_Art_22", "GG_Art_2", "GG_Art_1"],
        "norms_fallback": ["BDSG_Sec_28", "GG_Art_2", "GG_Art_1"],
        "evidence": {
            "betrifft_personenbezogene_daten": True,
            "betrifft_sozialleistung": True,
            "betrifft_kommunikation": False,
            "verkuerzung_festgestellt": True,
            "automatisierte_entscheidung_ohne_mensch": True,
            "gesetzliche_grundlage": True,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": True,
            "milderes_mittel_verfuegbar": True,
            "eingriffstiefe_hoch": True,
            "abwaegung_dokumentiert": False,
            "rechtsweg_eroeffnet": True,
            "entscheidung_begruendet": True,
            "anhoerung_erfolgt": True,
            "akteneinsicht_gewaehrt": False,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "scasp": """
profil(X) :- sozialdaten(X), score_gebildet(X).
eingriff(X) :- profil(X), verwendung_leistungshohe(X).
rechtfertigung(X) :- einwilligung(X).
rechtfertigung(X) :- gesetzliche_befugnis(X), erforderlich(X).
bescheid(fall3). sozialdaten(fall3). score_gebildet(fall3). verwendung_leistungshohe(fall3).
""",
        "scasp_query": "eingriff(fall3)",
        "scasp_repair_query": "rechtfertigung(fall3)",
        "scasp_ground": [("bescheid", ("fall3",)), ("sozialdaten", ("fall3",)), ("score_gebildet", ("fall3",)), ("verwendung_leistungshohe", ("fall3",))],
    },
    {
        "id": "D02_biometrische_identifikation_im_oeffentlichen_raum",
        "topic": "Datenschutzrecht",
        "title": "Biometrische Echtzeit-Identifikation im öffentlichen Raum durch Sozialbehörden",
        "question": (
            "Darf eine Sozial-/Ordnungsbehörde biometrische Echtzeitfernerkennung zur "
            "Leistungsbetrugsbekämpfung einsetzen, obwohl Art. 5 Abs. 1 lit. d KI-VO und "
            "Art. 9 DSGVO dies grundsätzlich verbieten?"
        ),
        "norms": ["DSGVO_Art_9", "DSGVO_Art_22", "GG_Art_2", "GG_Art_1"],
        "norms_fallback": ["DSGVO_Art_9", "GG_Art_2", "GG_Art_1"],
        "evidence": {
            "betrifft_personenbezogene_daten": True,
            "betrifft_kommunikation": True,
            "heimliche_ueberwachung": True,
            "verkuerzung_festgestellt": True,
            "gesetzliche_grundlage": False,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": True,
            "milderes_mittel_verfuegbar": True,
            "eingriffstiefe_hoch": True,
            "abwaegung_dokumentiert": False,
            "rechtsweg_eroeffnet": True,
            "entscheidung_begruendet": True,
            "anhoerung_erfolgt": True,
            "akteneinsicht_gewaehrt": True,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "scasp": """
einsatz(X) :- biometrie(X), echtzeit(X), oeffentlicher_raum(X).
verboten(X) :- einsatz(X), zweck(X, leistungsbetrug), not gesetzliche_ausnahme(X).
bescheid(fall4). biometrie(fall4). echtzeit(fall4). oeffentlicher_raum(fall4). zweck(fall4, leistungsbetrug).
""",
        "scasp_query": "verboten(fall4)",
        "scasp_repair_query": "gesetzliche_ausnahme(fall4)",
        "scasp_ground": [
            ("bescheid", ("fall4",)), ("biometrie", ("fall4",)), ("echtzeit", ("fall4",)),
            ("oeffentlicher_raum", ("fall4",)), ("zweck", ("fall4", "leistungsbetrug")),
        ],
    },
    {
        "id": "D03_auskunftsanspruch_algorithmische_entscheidung",
        "topic": "Datenschutzrecht",
        "title": "Auskunftsanspruch über die Logik eines Sozialleistungs-Algorithmus",
        "question": (
            "Umfasst Art. 15 Abs. 1 lit. h DSGVO einen Anspruch auf Offenlegung der "
            "Gewichtungsfaktoren eines Sozialleistungs-Scores, oder überwiegen "
            "Geschäftsgeheimnisse des eingesetzten Systems?"
        ),
        "norms": ["DSGVO_Art_15", "DSGVO_Art_22", "GG_Art_19", "GG_Art_2"],
        "norms_fallback": ["DSGVO_Art_15", "GG_Art_19", "GG_Art_2"],
        "evidence": {
            "betrifft_personenbezogene_daten": True,
            "betrifft_sozialleistung": True,
            "verkuerzung_festgestellt": True,
            "gesetzliche_grundlage": True,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": True,
            "milderes_mittel_verfuegbar": False,
            "eingriffstiefe_hoch": False,
            "abwaegung_dokumentiert": False,
            "rechtsweg_eroeffnet": False,
            "entscheidung_begruendet": False,
            "anhoerung_erfolgt": False,
            "akteneinsicht_gewaehrt": False,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "scasp": """
auskunft(X) :- betroffener(X), verantwortlicher(X).
verweigert(X) :- auskunft(X), not auskunft_erteilt(X).
verletzung(X) :- verweigert(X), not ausnahme(X).
ausnahme(X) :- geschaeftsgeheimnis(X), ueberwiegt(X).
betroffener(fall5). verantwortlicher(fall5).
""",
        "scasp_query": "verletzung(fall5)",
        "scasp_repair_query": "auskunft_erteilt(fall5)",
        "scasp_ground": [("betroffener", ("fall5",)), ("verantwortlicher", ("fall5",))],
    },
    {
        "id": "S03_sanktion_unter_regelbedarf",
        "topic": "Sozialrecht",
        "title": "Sanktion unter das physische Existenzminimum bei fehlender Mitwirkung",
        "question": (
            "Ist eine Kürzung unter das physische Existenzminimum bei fehlender Mitwirkung "
            "verhältnismäßig, wenn keine Arbeitsgelegenheit angeboten wurde und die "
            "Mitwirkungsobliegenheit unklar formuliert war?"
        ),
        "norms": ["GG_Art_1", "GG_Art_20", "SGB_II_Sec_31a", "SGB_II_Sec_32"],
        "norms_fallback": ["GG_Art_1", "GG_Art_20", "SGB_II_Sec_31", "SGB_II_Sec_32"],
        "evidence": {
            "betrifft_existenzminimum": True,
            "betrifft_sozialleistung": True,
            "verkuerzung_festgestellt": True,
            "gesetzliche_grundlage": True,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": False,
            "milderes_mittel_verfuegbar": True,
            "eingriffstiefe_hoch": True,
            "wesensgehalt_beruehrt": True,
            "abwaegung_dokumentiert": False,
            "rechtsweg_eroeffnet": True,
            "entscheidung_begruendet": True,
            "anhoerung_erfolgt": False,
            "akteneinsicht_gewaehrt": False,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "scasp": """
gekuerzt(X) :- bescheid(X), sanktion(X), not arbeitsgelegenheit(X).
unter_minimum(X) :- gekuerzt(X), kuerzungshoehe(X, H), H > 100.
unverhaeltnismaessig(X) :- unter_minimum(X), not besondere_haerte_geprueft(X).
bescheid(fall6). sanktion(fall6).
kuerzungshoehe(fall6, 150).
""",
        "scasp_query": "unverhaeltnismaessig(fall6)",
        "scasp_repair_query": "besondere_haerte_geprueft(fall6)",
        "scasp_ground": [("bescheid", ("fall6",)), ("sanktion", ("fall6",)), ("kuerzungshoehe", ("fall6", "150"))],
    },
]


def _norm_density(index: Dict[str, Any], norms: List[str]) -> Dict[str, Any]:
    """Return how many verified BVerfG decisions cite each norm (and the intersection)."""
    norm_index: Dict[str, List[str]] = index.get("norm_index", {})
    per_norm = {n: len(norm_index.get(n, [])) for n in norms}
    sets = [set(norm_index.get(n, [])) for n in norms]
    intersection = set.intersection(*sets) if sets else set()
    return {
        "per_norm": per_norm,
        "documents_union": len(set().union(*sets)) if sets else 0,
        "documents_intersection": len(intersection),
        "intersection_sample": sorted(intersection)[:8],
    }


def _module_context(evidence: Dict[str, Any]) -> Dict[str, Any]:
    base = {
        "lex": {"dignity_inviolable": True, "reciprocity_axiom": True, "equilibrium_anchor": 0.5},
        "evidence": {
            "betrifft_personenbezogene_daten": False,
            "betrifft_kommunikation": False,
            "betrifft_existenzminimum": False,
            "betrifft_sozialleistung": False,
            "betrifft_gleichbehandlung": False,
            "verkuerzung_festgestellt": False,
            "heimliche_ueberwachung": False,
            "automatisierte_entscheidung_ohne_mensch": False,
            "leistung_ohne_ermessenspruefung_abgelehnt": False,
            "wesensgehalt_beruehrt": False,
            "gesetzliche_grundlage": True,
            "legitimer_zweck": True,
            "geeignet": True,
            "milderes_mittel_geprueft": True,
            "milderes_mittel_verfuegbar": False,
            "eingriffstiefe_hoch": False,
            "abwaegung_dokumentiert": True,
            "rechtsweg_eroeffnet": True,
            "entscheidung_begruendet": True,
            "anhoerung_erfolgt": True,
            "akteneinsicht_gewaehrt": True,
            "vergleichsgruppe_benachteiligt": False,
            "sachlicher_grund_fuer_ungleichbehandlung": False,
            "claim_grade": "B",
        },
        "audit": {
            "flags": [],
            "steelman_present": True,
            "self_falsifiable": True,
            "burden_met": True,
            "epsilon_probes": {k: 0.05 for k in lu.EPSILON_KEYS},
        },
        "trace": {},
    }
    base["evidence"].update(evidence)
    return base


def _run_module(ast: Any, evidence: Dict[str, Any]) -> Dict[str, Any]:
    try:
        res = lu.evaluate(ast, _module_context(evidence))
        return {
            "status": "OK",
            "urteil": res["results"].get("gesamturteil"),
            "verhaeltnismaessigkeit": res["state"]["trace"].get("verhaeltnismaessigkeit"),
            "verfahrensgarantien": res["state"]["trace"].get("verfahrensgarantien"),
            "diskriminierung_zulaessig": res["state"]["trace"].get("diskriminierung_zulaessig"),
            "selbstkritik": res["results"].get("selbstkritik"),
        }
    except lu.EvaluationError as exc:
        return {"status": "BOTTOM", "error": str(exc)}


def _abduce(candidate: Dict[str, Any]) -> Dict[str, Any]:
    """Abduce what a *lawful* outcome would require.

    Querying the breach itself returns nothing: every missing element sits under
    negation, so a successful proof needs no extra fact. The informative question
    is the counterfactual — which minimal set of facts would make the measure
    justified? Those are exactly the elements the authority would have to prove.
    """
    if not candidate.get("scasp"):
        return {"satisfiable": None, "abduced_facts": [], "explanation_lines": []}

    doc = parse_blawx(candidate["scasp"], title=candidate["id"])
    ground = [(p, tuple(a)) for p, a in (candidate.get("scasp_ground") or [])]
    res = solve_scasp_query(
        doc,
        candidate["scasp_repair_query"],
        ground_facts=ground,
        allow_open_abduction=True,
    )
    model = res["models"][0] if res["models"] else {}
    return {
        "satisfiable": res["satisfiable"],
        "constraint_count": res.get("constraint_count", 0),
        "goal": candidate["scasp_repair_query"],
        "abduced_facts": model.get("abduced_facts", []),
        "explanation_lines": model.get("explanation_lines", []),
    }


SYNTHETIC_AZ = "12 F 9999/26"


def _synthetic_filing(candidate: Dict[str, Any]) -> str:
    """Build a filing that carries the markers the intake classifier keys on.

    The text is synthetic on purpose: it exercises the *methodology* (role
    detection, formal review, coverage probing), not the merits of a real case.
    """
    return (
        "An das Schleswig-Holsteinische Oberlandesgericht\n"
        "Gottorfstraße 1, 12345 Musterstadt\n\n"
        f"Geschäftszeichen: {SYNTHETIC_AZ}\n\n"
        "In der Familiensache betreffend die Beschwerde gegen den Beschluss des "
        f"Amtsgerichts Musterstadt vom 01.03.2026, Az. {SYNTHETIC_AZ}, überreiche ich in "
        "Selbstvertretung folgenden Schriftsatz:\n\n"
        f"Sachverhalt: {candidate['title']}.\n"
        f"Rechtsfrage: {candidate['question']}\n"
        "Es wird gerügt, dass die angegriffene Entscheidung den Sachverhalt nicht "
        "vollständig ermittelt hat. Die Anhörung unterblieb. Die Begründung lässt die "
        "tragenden Erwägungen nicht erkennen. Der Antragsgegner ergänzt, dass eine "
        "Wohnungsbegehung nach Art. 13 GG abgelehnt wurde.\n\n"
        "Ich beantrage, den Beschluss aufzuheben.\n"
    )


def _court_methodology_check(
    candidate: Dict[str, Any],
    registry: Any,
    coverage_report_path: Any = None,
) -> Dict[str, Any]:
    """Run the intake/coverage court-proceeding methodology over a synthetic filing.

    `run_coverage` writes its report to `examples/filing_coverage_report.json` on
    every call. That file documents the real sample filings, so the path is
    redirected here: a synthetic probe must never overwrite it.
    """
    from unittest.mock import patch

    from examples.document_intake import intake_document
    from examples.filing_coverage import run_coverage

    text = _synthetic_filing(candidate)
    intake = intake_document(candidate["id"] + ".txt", text, registry)

    filings = {candidate["id"] + ".txt": text}
    if coverage_report_path is None:
        coverage_report_path = pathlib.Path(tempfile.mkdtemp()) / "coverage.json"
    with patch("examples.filing_coverage.REPORT_PATH", coverage_report_path):
        coverage = run_coverage(filings)

    checks = (intake.get("audit") or {}).get("checks", [])
    return {
        "role": intake["role"]["role"],
        "role_confidence": intake["role"]["confidence"],
        "legal_history_status": intake["legal_history"]["status"],
        "own_file_numbers": intake["legal_history"].get("own_file_numbers", []),
        "audit_kind": intake.get("audit_kind"),
        "formal_checks": len(checks),
        "formal_failures": [c["id"] for c in checks if c["outcome"] == "FAIL"],
        "coverage_gaps_total": coverage["summary"]["gaps_total"],
        "coverage_gaps_open": coverage["summary"]["gaps_open"],
        "coverage_gaps_covered": coverage["summary"]["gaps_covered"],
        "coverage_traps_left_open": coverage["summary"]["traps_correctly_left_open"],
        "norms_cited": coverage["summary"]["norms_cited_total"],
    }


FOCUS_NORM_PREFIXES: Tuple[str, ...] = (
    "GG_Art_",
    "GRCH_Art_",
    "EMRK_Art_",
    "SGB_I_Sec_", "SGB_II_Sec_", "SGB_III_Sec_", "SGB_IV_Sec_",
    "SGB_V_Sec_", "SGB_VI_Sec_", "SGB_VII_Sec_", "SGB_VIII_Sec_",
    "SGB_IX_Sec_", "SGB_X_Sec_", "SGB_XI_Sec_", "SGB_XII_Sec_",
    "BDSG_Sec_",
    "DSGVO_Art_",
    "TTDSG_Sec_",
    "ASYLBLG_Sec_",
    "IFG_Sec_",
)


def _in_focus(norm: str) -> bool:
    """True for substantive fundamental-rights / social / data-protection norms.

    Procedure-only norms (BVerfGG, RVG, ZPO, SGG, FamFG) are excluded: two of them
    being cited together says nothing about a constitutional collision.
    """
    return norm.startswith(FOCUS_NORM_PREFIXES)


def _discover_candidates(
    index: Dict[str, Any],
    max_new: int = 4,
) -> List[Dict[str, Any]]:
    """Derive additional constellations from the corpus instead of hand-listing them.

    The rule is mechanical and therefore auditable: take the substantive norms the
    verified Sozial-/Datenschutz decisions cite most often, then look for pairs of
    those norms that **no** decision in the whole verified corpus cites together.

    Both halves of the test must run against the same index. Checking the
    co-citation in a filtered subset while reporting the gap against the full index
    would manufacture gaps that the corpus actually resolves.

    No legal content is invented here. Only corpus statistics decide.
    """
    norm_index: Dict[str, List[str]] = index.get("norm_index", {})
    focus_docs = set(index.get("sozialrecht_documents", [])) | set(index.get("datenschutz_documents", []))
    if not focus_docs:
        return []

    scoped: Dict[str, set] = {
        norm: set(docs) & focus_docs
        for norm, docs in norm_index.items()
        if _in_focus(norm)
    }
    scoped = {n: d for n, d in scoped.items() if len(d) >= 5}

    def relevance(item: Tuple[str, set]) -> Tuple[int, int]:
        return (len(item[1]), len(item[0]))

    top = sorted(scoped.items(), key=relevance, reverse=True)[:40]

    discovered: List[Dict[str, Any]] = []
    seen_pairs = set()
    for i, (norm_a, docs_a) in enumerate(top):
        for norm_b, docs_b in top[i + 1 :]:
            pair = tuple(sorted((norm_a, norm_b)))
            if pair in seen_pairs:
                continue
            # Full-corpus co-citation, not the filtered subset.
            if set(norm_index.get(norm_a, [])) & set(norm_index.get(norm_b, [])):
                continue
            seen_pairs.add(pair)
            discovered.append(
                {
                    "id": f"AUTO_{norm_a}__{norm_b}",
                    "topic": "Automatisch entdeckt",
                    "title": f"Nie gemeinsam zitierte Normkollision {norm_a} / {norm_b}",
                    "question": (
                        f"In keiner der {index['total_documents']:,} verifizierten "
                        f"Entscheidungen werden {norm_a} und {norm_b} gemeinsam zitiert. "
                        "Ist das eine offene Kollision oder nur eine Zufälligkeit des Korpus?"
                    ),
                    "norms": [norm_a, norm_b],
                    "norms_fallback": None,
                    "evidence": {},
                    "scasp": None,
                    "scasp_query": None,
                    "scasp_ground": None,
                    "auto_discovered": True,
                }
            )
            if len(discovered) >= max_new:
                return discovered
    return discovered


def run_gap_finder(write_reports: bool = True) -> Dict[str, Any]:
    """Execute the whole pipeline and optionally persist JSON + Markdown reports.

    `write_reports=False` exists for tests: a test run must not rewrite a tracked
    artefact merely because it carries a generation timestamp. A dirty working tree
    after `unittest discover` would mean the suite mutates the repository.
    """
    from examples.document_intake import HistoryRegistry

    verified = verify_fobbe_integrity()
    index = load_fobbe_artifact("ce_bverfg_normindex")
    with open(MODULE_PATH, encoding="utf-8") as fh:
        ast = lu.parse(fh.read())
    lu.verify_static_stability(ast)

    ctx = build_full_legal_context()
    registry = HistoryRegistry.from_corpus(ctx)

    discovered = _discover_candidates(index)
    candidates = CANDIDATES + discovered

    findings: List[Dict[str, Any]] = []
    for cand in candidates:
        density = _norm_density(index, cand["norms"])
        used_norms = cand["norms"]
        if density["documents_union"] == 0 and cand.get("norms_fallback"):
            density = _norm_density(index, cand["norms_fallback"])
            used_norms = cand["norms_fallback"]

        if cand.get("scasp"):
            module = _run_module(ast, cand["evidence"])
            abduction = _abduce(cand)
        else:
            module = {"status": "SKIPPED", "reason": "kein Sachverhalt hinterlegt"}
            abduction = {"satisfiable": None, "abduced_facts": [], "explanation_lines": []}

        methodology = _court_methodology_check(cand, registry)

        # A constellation is an empirically unlitigated gap only if no verified
        # decision cites all its norms together.
        is_gap = density["documents_intersection"] == 0
        findings.append(
            {
                "id": cand["id"],
                "topic": cand["topic"],
                "title": cand["title"],
                "question": cand["question"],
                "norms": used_norms,
                "auto_discovered": bool(cand.get("auto_discovered")),
                "density": density,
                "gap_status": "NO_VERIFIED_PRECEDENT" if is_gap else "PRECEDENT_EXISTS",
                "module_verdict": module,
                "abduction": abduction,
                "court_methodology": methodology,
            }
        )

    gaps = [f for f in findings if f["gap_status"] == "NO_VERIFIED_PRECEDENT"]
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": {
            "normindex_documents": index["total_documents"],
            "normindex_distinct_norms": index["total_distinct_norms"],
            "sozialrecht_decisions": len(index.get("sozialrecht_documents", [])),
            "datenschutz_decisions": len(index.get("datenschutz_documents", [])),
            "fobbe_artifacts_verified": len(verified),
            "module": os.path.relpath(MODULE_PATH, ROOT_DIR),
        },
        "summary": {
            "candidates": len(findings),
            "auto_discovered": sum(1 for f in findings if f["auto_discovered"]),
            "no_verified_precedent": len(gaps),
            "precedent_exists": len(findings) - len(gaps),
            "by_topic": {
                "Sozialrecht": sum(1 for f in findings if f["topic"] == "Sozialrecht"),
                "Datenschutzrecht": sum(1 for f in findings if f["topic"] == "Datenschutzrecht"),
                "Automatisch entdeckt": sum(1 for f in findings if f["topic"] == "Automatisch entdeckt"),
            },
        },
        "findings": findings,
    }
    if write_reports:
        with open(REPORT_JSON, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
        with open(REPORT_MD, "w", encoding="utf-8") as fh:
            fh.write(_render_markdown(report))
    return report


def _render_markdown(report: Dict[str, Any]) -> str:
    c = report["corpus"]
    s = report["summary"]
    lines = [
        "# Ungelöste Grundrechtskonstellationen in Sozial- und Datenschutzrecht",
        "",
        "Automatisch erzeugt durch `examples/precedent_gap_finder.py`.",
        "",
        "## Datengrundlage",
        "",
        f"- Amtliche BVerfG-Volltexte (Sean Fobbe, CE-BVerfG): **{c['normindex_documents']:,} Entscheidungen**",
        f"- Distinkte zitierte Normen: **{c['normindex_distinct_norms']:,}**",
        f"- Entscheidungen mit Sozialrechtsbezug: **{c['sozialrecht_decisions']:,}**",
        f"- Entscheidungen mit Datenschutzbezug: **{c['datenschutz_decisions']:,}**",
        f"- Formales Prüfmodul: `{c['module']}`",
        "",
        "## Ergebnis",
        "",
        f"- Geprüfte Konstellationen: **{s['candidates']}** "
        f"(Sozialrecht {s['by_topic']['Sozialrecht']}, Datenschutzrecht {s['by_topic']['Datenschutzrecht']}, "
        f"automatisch entdeckt {s['auto_discovered']})",
        f"- Ohne nachweisbaren Präzedenzfall: **{s['no_verified_precedent']}**",
        f"- Mit vorhandenem Präzedenzfall: **{s['precedent_exists']}**",
        "",
        "> [!IMPORTANT]",
        "> `NO_VERIFIED_PRECEDENT` bedeutet: Im **verifizierten** Korpus zitiert keine",
        "> Entscheidung diese Normen gemeinsam. Es ist **kein** Beweis, dass keine",
        "> Entscheidung existiert — nur, dass der Korpus sie nicht enthält.",
        "",
        "## Konstellationen",
        "",
    ]
    for f in report["findings"]:
        d = f["density"]
        m = f["module_verdict"]
        a = f["abduction"]
        lines.extend(
            [
                f"### `{f['id']}` — {f['title']}",
                "",
                f"*Rechtsgebiet:* {f['topic']} · *Status:* **{f['gap_status']}**",
                "",
                f"**Rechtsfrage:** {f['question']}",
                "",
                f"**Beteiligte Normen:** {', '.join(f['norms'])}",
                "",
                "| Norm | Entscheidungen im Korpus |",
                "|---|---:|",
            ]
        )
        for norm, count in d["per_norm"].items():
            lines.append(f"| `{norm}` | {count} |")
        lines.extend(
            [
                "",
                f"- Gemeinsame Zitierung (Schnittmenge): **{d['documents_intersection']}**",
                f"- Vereinigung: **{d['documents_union']}**",
                "",
                f"**Formale Prüfung (`p2law`):** `{m.get('status')}` — "
                f"{m.get('urteil', m.get('error', m.get('reason', '')))}, Verhältnismäßigkeit: "
                f"`{m.get('verhaeltnismaessigkeit', '')}`",
                "",
                (
                    f"**Abduktion (s(CASP)):** Was für `{a['goal']}` fehlt: "
                    f"{', '.join(f'`{x}`' for x in a['abduced_facts']) or '—'}"
                    if a.get("goal")
                    else "**Abduktion (s(CASP)):** nicht anwendbar (kein Sachverhalt hinterlegt)"
                ),
                "",
            ]
        )
        if a["explanation_lines"]:
            lines.append("```")
            lines.extend(a["explanation_lines"][:14])
            lines.append("```")
            lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = run_gap_finder()
    print(json.dumps(result["summary"], indent=2, ensure_ascii=False))
