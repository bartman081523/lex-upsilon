"""
Tests for the automatic legal derivation (`Rechtsherleitung`) and the generated
Richtervorlage under Art. 100 Abs. 1 GG.

The point of these tests is not "the template renders". It is that the pipeline
refuses to overstate:
  - a rung the engine never reached must not be reported as carried;
  - a rung that fails because the court misapplied a valid norm must not be
    dressed up as a constitutional defect of that norm;
  - the Vorlage gate must come out NOT ripe for this constellation, and say why.
"""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import lex_upsilon as lu  # noqa: E402
from examples.case_profile import case_data_present  # noqa: E402
from examples.rechtsherleitung import (  # noqa: E402
    MODULE_PATH,
    REPORT_PATH,
    derivation_ladder,
    extract_evidence,
    extract_norms,
    render_richtervorlage,
    resolve_citations,
    run_derivation,
    run_rechtsherleitung,
    vorlage_gate,
)
from typing import Any, Dict  # noqa: E402


class TestDerivationDSLModule(unittest.TestCase):
    def test_01_module_parses_and_passes_static_gates(self) -> None:
        ast = lu.parse(MODULE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(lu.verify_static_stability(ast)), 4)
        self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=False)), ast)

    def test_02_module_anchors_the_governing_norms(self) -> None:
        ast = lu.parse(MODULE_PATH.read_text(encoding="utf-8"))
        refs = {law.ref for law in ast.laws}
        self.assertIn("Art. 2 Abs. 1 i.V.m. Art. 1 Abs. 1 GG", refs)
        self.assertIn("Art. 8 Abs. 2 EMRK", refs)
        self.assertIn("Art. 19 Abs. 4 GG", refs)
        self.assertIn("§ 28 Abs. 1 VwVfG", refs)
        self.assertIn("Art. 52 Abs. 1 GRCh", refs)

    def test_03_module_raises_bottom_on_a_failing_rung(self) -> None:
        """A failed rung must stop the pipeline with a typed BOTTOM, not pass silently."""
        evidence = {k: {"value": False} for k in (
            "grundrecht_beruehrt", "eingriff_festgestellt", "eingriff_langfristig",
            "legitimer_zweck_dargetan", "massnahme_geeignet", "milderes_mittel_geprueft",
            "milderes_mittel_verfuegbar", "sachverhalt_aufgeklaert", "fachgutachten_erforderlich",
            "fachgutachten_vorhanden", "anlass_der_pruefung", "erhebliche_gruende",
        )}
        evidence["sachverhalt_aufgeklaert"] = {"value": True, "mentioned_in_filing": False}
        outcome = run_derivation(evidence)
        self.assertTrue(outcome["executed"])
        self.assertFalse(outcome["all_rungs_carry"])
        self.assertEqual(outcome["bottom"]["code"], "SCHUTZBEREICH_NICHT_EROEFFNET")


class TestEvidenceExtraction(unittest.TestCase):
    def test_01_negative_polarity_inverts_the_value(self) -> None:
        """`milderes Mittel` is cited by the filing to DENY that the court considered it."""
        text = "Das Gericht hat ein milderes Mittel nicht erwogen."
        ev = extract_evidence(text)
        self.assertTrue(ev["milderes_mittel_geprueft"]["mentioned_in_filing"])
        self.assertFalse(ev["milderes_mittel_geprueft"]["value"])
        self.assertIn("negativ", ev["milderes_mittel_geprueft"]["polarity"])

    def test_02_positive_polarity_keeps_the_value(self) -> None:
        ev = extract_evidence("Der Schutzbereich ist eröffnet.")
        self.assertTrue(ev["grundrecht_beruehrt"]["mentioned_in_filing"])
        self.assertTrue(ev["grundrecht_beruehrt"]["value"])

    def test_03_absent_fact_is_reported_not_assumed(self) -> None:
        ev = extract_evidence("Ein völlig anderer Text ohne die einschlägigen Begriffe.")
        self.assertFalse(ev["eingriff_festgestellt"]["mentioned_in_filing"])
        self.assertIsNone(ev["eingriff_festgestellt"]["provenance"])

    def test_04_every_probe_carries_provenance_when_found(self) -> None:
        ev = extract_evidence("Die Untersagung der Datenverarbeitung ist erfolgt.")
        self.assertTrue(ev["eingriff_festgestellt"]["mentioned_in_filing"])
        self.assertIsNotNone(ev["eingriff_festgestellt"]["provenance"])


class TestNormExtraction(unittest.TestCase):
    def test_01_extracts_german_statutory_and_constitutional_norms(self) -> None:
        text = "§ 1684 Abs. 4 S. 2 BGB i.V.m. Art. 6 Abs. 2 S. 1 GG und § 26 FamFG sowie Art. 8 EMRK."
        labels = {n["label"] for n in extract_norms(text)}
        self.assertIn("§ 1684 BGB Abs. 4 S. 2", labels)
        self.assertIn("Art. 6 Abs. 2 GG", labels)
        self.assertIn("§ 26 FamFG", labels)
        self.assertIn("Art. 8 EMRK", labels)

    def test_02_deduplicates(self) -> None:
        text = "§ 1684 BGB ... § 1684 BGB ... § 1684 BGB"
        norms = extract_norms(text)
        self.assertEqual(len(norms), 1)

    def test_03_maps_to_corpus_section_ids(self) -> None:
        norms = {n["label"]: n["norm_id"] for n in extract_norms("§ 1684 BGB, Art. 23 UN-BRK")}
        self.assertEqual(norms["§ 1684 BGB"], "BGB_FAM_Sec_1684")
        self.assertEqual(norms["Art. 23 UN-BRK"], "CRPD_DE_Art_23")


@unittest.skipUnless(
    case_data_present(),
    "Falldokumente fehlen (examples_no_upload/) — die Rechtsherleitung braucht einen Fall.",
)
class TestLadderHonesty(unittest.TestCase):
    def test_01_unreached_rungs_are_not_reported_as_carried(self) -> None:
        """The pipeline short-circuits; rungs after the blocker were never evaluated."""
        # Everything up to Erforderlichkeit carries; Angemessenheit then fails, so
        # Erheblichkeit is never reached and must not be reported as carried.
        evidence = {
            "grundrecht_beruehrt": {"value": True},
            "eingriff_festgestellt": {"value": True},
            "eingriff_langfristig": {"value": True},
            "legitimer_zweck_dargetan": {"value": True},
            "massnahme_geeignet": {"value": True},
            "milderes_mittel_geprueft": {"value": True},
            "milderes_mittel_verfuegbar": {"value": False},
            "sachverhalt_aufgeklaert": {"value": False, "mentioned_in_filing": True},
            "fachgutachten_erforderlich": {"value": True},
            "fachgutachten_vorhanden": {"value": False},
            "anlass_der_pruefung": {"value": True},
            "erhebliche_gruende": {"value": True},
        }
        outcome = run_derivation(evidence)
        self.assertEqual(outcome["bottom"]["code"], "AUFKLAERUNG_UNZUREICHEND")
        ladder = derivation_ladder(evidence, outcome)
        statuses = [r["status"] for r in ladder]

        self.assertEqual(statuses.count("NICHT_GETRAGEN"), 1)
        blocker_idx = statuses.index("NICHT_GETRAGEN")
        self.assertEqual(ladder[blocker_idx]["rung"], "Angemessenheit")
        for r in ladder[blocker_idx + 1 :]:
            self.assertEqual(r["status"], "NICHT_ERREICHT", r["rung"])
        self.assertNotIn("GETRAGEN", {r["status"] for r in ladder[blocker_idx + 1 :]})

    def test_02_exactly_one_blocker(self) -> None:
        report = run_rechtsherleitung(write_reports=False)
        blockers = [r for r in report["dsl_derivation"]["ladder"] if r["status"] == "NICHT_GETRAGEN"]
        self.assertEqual(len(blockers), 1)


class TestVorlageGateSemantics(unittest.TestCase):
    """The gate must not certify a Vorlage that the material does not support."""

    @staticmethod
    def _gate(evidence: Dict[str, Any]) -> Dict[str, Any]:
        outcome = run_derivation(evidence)
        ladder = derivation_ladder(evidence, outcome)
        citations = resolve_citations([], "")
        return vorlage_gate({}, ladder, citations)

    def test_01_a_failed_rung_is_an_application_question_not_a_norm_defect(self) -> None:
        # A rung that does not carry because the facts were not established (or
        # were misjudged) says nothing about the constitutionality of the norm.
        evidence = extract_evidence(
            "Der Schutzbereich ist eröffnet. Die Untersagung ist erfolgt und wirkt dauerhaft. "
            "Der Schutz der öffentlichen Sicherheit ist ein legitimer Zweck, die Maßnahme geeignet. "
            "Ein milderes Mittel wurde nicht erwogen."
        )
        outcome = run_derivation(evidence)
        self.assertFalse(outcome["all_rungs_carry"])
        self.assertEqual(outcome["bottom"]["code"], "ERFORDERLICHKEIT_NICHT_GEPRUEFT")
        gate = self._gate(evidence)
        check = next(
            c for c in gate["checks"] if c["prerequisite"] == "Konkreter Verfassungsverstoß benannt"
        )
        self.assertFalse(check["met"])
        self.assertIn("Anwendungsfrage", check["reason"])
        self.assertFalse(gate["ripe_for_vorlage"])

    def test_02_gate_never_declares_itself_ripe_while_the_abgrenzung_is_unmet(self) -> None:
        evidence = {
            "grundrecht_beruehrt": {"value": True},
            "eingriff_festgestellt": {"value": False, "mentioned_in_filing": True},
        }
        gate = self._gate(evidence)
        self.assertFalse(gate["ripe_for_vorlage"])
        self.assertIn("Nicht bloße Rechtsanwendungsfehler (Abgrenzung zur Revision)", gate["blocking_issues"])

    def test_03_gate_names_alternative_routes(self) -> None:
        gate = self._gate({"grundrecht_beruehrt": {"value": False}})
        routes = " ".join(gate["alternative_routes"])
        self.assertIn("Verfassungsbeschwerde", routes)
        self.assertIn("Art. 93 Abs. 1 Nr. 4a GG", routes)

    def test_04_every_check_names_its_reason(self) -> None:
        gate = self._gate({"grundrecht_beruehrt": {"value": False}})
        for c in gate["checks"]:
            self.assertTrue(c["reason"].strip(), c["prerequisite"])


@unittest.skipUnless(
    case_data_present(),
    "Falldokumente fehlen (examples_no_upload/) — die Rechtsherleitung braucht einen Fall.",
)
class TestGeneratedDocument(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        evidence = extract_evidence(
            "Der Schutzbereich ist eröffnet. Die Untersagung ist erfolgt und wirkt dauerhaft. "
            "Der Schutz der öffentlichen Sicherheit ist ein legitimer Zweck, die Maßnahme geeignet. "
            "Ein milderes Mittel wurde nicht erwogen."
        )
        outcome = run_derivation(evidence)
        ladder = derivation_ladder(evidence, outcome)
        gate = vorlage_gate({}, ladder, resolve_citations([], ""))
        cls.doc = render_richtervorlage(
            {
                "case": {
                    "amtsgericht": "Amtsgericht Musterstadt",
                    "az_amtsgericht": "99 F 111/26",
                    "olg": "Oberlandesgericht Musterland",
                    "az_olg": "7 UF 222/26",
                    "kind": "Musterkind",
                    "synthetic": True,
                },
                "dsl_derivation": {**outcome, "ladder": ladder, "module": "corpus/lex/rechtsherleitung_grundrechte.p2law"},
                "vorlage_gate": gate,
                "evidence": evidence,
                "citations": {
                    "norms_resolved": [],
                    "norms_unresolved": [],
                    "appellate_statutes_verified": 0,
                    "precedents_relying_on": [],
                },
                "source_filing": "synthetische Beschwerdeschrift",
            }
        )

    def test_01_document_states_it_is_not_ripe(self) -> None:
        self.assertIn("NICHT vorlagefähig", self.doc)

    def test_02_document_contains_the_full_ladder(self) -> None:
        for rung in ("Schutzbereich", "Eingriff", "Legitimer Zweck", "Geeignetheit",
                     "Erforderlichkeit", "Angemessenheit", "Erheblichkeit"):
            self.assertIn(rung, self.doc)
        self.assertIn("BOTTOM(ERFORDERLICHKEIT_NICHT_GEPRUEFT)", self.doc)

    def test_03_document_does_not_fabricate_a_vorlage(self) -> None:
        """It must not present itself as a ready-to-file Art. 100 submission."""
        self.assertNotIn("hiermit wird vorgelegt", self.doc.lower())
        self.assertIn("Was eine echte Vorlage stattdessen bräuchte", self.doc)


if __name__ == "__main__":
    unittest.main()
