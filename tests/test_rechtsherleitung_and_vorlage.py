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
    run_derivation,
    run_rechtsherleitung,
    vorlage_gate,
)


class TestDerivationDSLModule(unittest.TestCase):
    def test_01_module_parses_and_passes_static_gates(self) -> None:
        ast = lu.parse(MODULE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(lu.verify_static_stability(ast)), 4)
        self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=False)), ast)

    def test_02_module_anchors_the_five_governing_norms(self) -> None:
        ast = lu.parse(MODULE_PATH.read_text(encoding="utf-8"))
        refs = {law.ref for law in ast.laws}
        self.assertIn("Art. 6 Abs. 2 S. 1 GG", refs)
        self.assertIn("§ 1684 Abs. 4 S. 2 BGB", refs)
        self.assertIn("§ 1696 Abs. 1 S. 1 BGB", refs)
        self.assertIn("§ 1666a Abs. 1 S. 1 BGB", refs)
        self.assertIn("§ 26 FamFG", refs)
        self.assertEqual(len(refs), 5)

    def test_03_module_raises_bottom_on_a_failing_rung(self) -> None:
        """A failed rung must stop the pipeline with a typed BOTTOM, not pass silently."""
        evidence = {k: {"value": False} for k in (
            "umgang_gelebte_bindung", "umgang_eingeschraenkt", "kindeswohlgefaehrdung_geltend",
            "massnahme_geeignet", "milderes_mittel_geprueft", "milderes_mittel_verfuegbar",
            "aufklaerung_ausreichend", "fachgutachten_erforderlich", "fachgutachten_vorhanden",
            "abanderung_eines_vergleichs", "stufe1_triftige_gruende",
        )}
        evidence["aufklaerung_ausreichend"] = {"value": True, "mentioned_in_filing": False}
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
        ev = extract_evidence("Es besteht eine gelebte Eltern-Kind-Bindung.")
        self.assertTrue(ev["umgang_gelebte_bindung"]["mentioned_in_filing"])
        self.assertTrue(ev["umgang_gelebte_bindung"]["value"])

    def test_03_absent_fact_is_reported_not_assumed(self) -> None:
        ev = extract_evidence("Ein völlig anderer Text ohne die einschlägigen Begriffe.")
        self.assertFalse(ev["umgang_eingeschraenkt"]["mentioned_in_filing"])
        self.assertIsNone(ev["umgang_eingeschraenkt"]["provenance"])

    def test_04_every_probe_carries_provenance_when_found(self) -> None:
        ev = extract_evidence("Streichung der Dienstagsumgänge und faktischer Übernachtungsausschluss.")
        self.assertTrue(ev["umgang_eingeschraenkt"]["mentioned_in_filing"])
        self.assertIsNotNone(ev["umgang_eingeschraenkt"]["provenance"])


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
            "umgang_gelebte_bindung": {"value": True},
            "umgang_eingeschraenkt": {"value": True},
            "eingriff_langfristig": {"value": True},
            "kindeswohlgefaehrdung_geltend": {"value": True},
            "massnahme_geeignet": {"value": True},
            "milderes_mittel_geprueft": {"value": True},
            "milderes_mittel_verfuegbar": {"value": False},
            "aufklaerung_ausreichend": {"value": False, "mentioned_in_filing": True},
            "fachgutachten_erforderlich": {"value": True},
            "fachgutachten_vorhanden": {"value": False},
            "abanderung_eines_vergleichs": {"value": True},
            "stufe1_triftige_gruende": {"value": True},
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


@unittest.skipUnless(
    case_data_present(),
    "Falldokumente fehlen (examples_no_upload/) — die Rechtsherleitung braucht einen Fall.",
)
class TestVorlageGate(unittest.TestCase):
    def test_01_gate_is_not_ripe_for_this_constellation(self) -> None:
        """The filings attack the court's application of valid norms - not the norms."""
        report = run_rechtsherleitung(write_reports=False)
        gate = report["vorlage_gate"]
        self.assertFalse(gate["ripe_for_vorlage"])
        self.assertIn("Nicht bloße Rechtsanwendungsfehler (Abgrenzung zur Revision)", gate["blocking_issues"])

    def test_02_application_error_is_not_a_norm_defect(self) -> None:
        """A failure on the Erforderlichkeit rung is an application question."""
        report = run_rechtsherleitung(write_reports=False)
        blocker = next(
            r for r in report["dsl_derivation"]["ladder"] if r["status"] == "NICHT_GETRAGEN"
        )
        self.assertEqual(blocker["rung"], "Erforderlichkeit")
        check = next(
            c for c in report["vorlage_gate"]["checks"]
            if c["prerequisite"] == "Konkreter Verfassungsverstoß benannt"
        )
        self.assertFalse(check["met"])
        self.assertIn("Anwendungsfrage", check["reason"])

    def test_03_gate_names_alternative_routes(self) -> None:
        report = run_rechtsherleitung(write_reports=False)
        routes = " ".join(report["vorlage_gate"]["alternative_routes"])
        self.assertIn("Beschwerde zum OLG", routes)
        self.assertIn("Verfassungsbeschwerde", routes)
        self.assertIn("§ 44 FamFG", routes)

    def test_04_formal_statute_prerequisite_is_met(self) -> None:
        report = run_rechtsherleitung(write_reports=False)
        check = next(
            c for c in report["vorlage_gate"]["checks"]
            if c["prerequisite"] == "Vorgelegte Norm ist formelles Gesetz"
        )
        self.assertTrue(check["met"])


@unittest.skipUnless(
    case_data_present(),
    "Falldokumente fehlen (examples_no_upload/) — die Rechtsherleitung braucht einen Fall.",
)
class TestGeneratedDocument(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_rechtsherleitung(write_reports=False)
        cls.doc = render_richtervorlage(cls.report)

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

    def test_04_document_cites_verified_corpus_figures(self) -> None:
        self.assertIn("17 Instrumente", self.doc)
        self.assertIn("3.459 Normen", self.doc)
        self.assertIn("SHA-256-verifiziert", self.doc)

    def test_05_report_is_written_to_disk(self) -> None:
        self.assertTrue(REPORT_PATH.exists())
        data = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data["source_filing"].startswith("nur Fax Beschwerdeschrift"), True)
        self.assertEqual(data["dsl_derivation"]["module"], "corpus/lex/rechtsherleitung_umgangsrecht.p2law")


if __name__ == "__main__":
    unittest.main()
