"""Regressionstests für den Präzedenzfall-Finder und das Grundrechtsmodul.

Die Tests prüfen die *Mechanik*: dass das Modul parst und stabil rechnet, dass die
Dichtemessung korrekt zählt, dass die Abduktion eine konkrete fehlende
Rechtfertigungstatsache liefert, und dass der Finder die Berichte schreibt.

Sie behaupten ausdrücklich nicht, dass eine bestimmte Entscheidung nicht existiert.
`NO_VERIFIED_PRECEDENT` ist eine Aussage über den Korpus, nicht über die Welt.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from unittest import mock

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import lex_upsilon as lu  # noqa: E402
from corpus.loader import load_fobbe_artifact  # noqa: E402
from examples import precedent_gap_finder as pgf  # noqa: E402


class GroundRightsModuleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(pgf.MODULE_PATH, encoding="utf-8") as fh:
            cls.source = fh.read()
        cls.ast = lu.parse(cls.source)

    def test_module_parses_with_expected_structure(self) -> None:
        self.assertEqual(len(self.ast.laws), 14)
        self.assertEqual(len(self.ast.modules), 8)
        notes = lu.verify_static_stability(self.ast)
        self.assertTrue(any(n.startswith("STRATA_OK") for n in notes))
        self.assertTrue(any(n.startswith("MODULES_OK") for n in notes))

    def test_module_roundtrips(self) -> None:
        for unicode_mode in (True, False):
            emitted = lu.emit(self.ast, unicode_mode=unicode_mode)
            lu.verify_static_stability(lu.parse(emitted))

    def test_without_legal_basis_is_unlawful(self) -> None:
        verdict = pgf._run_module(
            self.ast, {"verkuerzung_festgestellt": True, "gesetzliche_grundlage": False}
        )
        self.assertEqual(verdict["status"], "OK")
        self.assertEqual(verdict["urteil"], "RECHTSWIDRIG")
        self.assertEqual(verdict["verhaeltnismaessigkeit"], "UNVERHAELTNISMAESSIG_OHNE_GRUNDLAGE")

    def test_proportionate_measure_is_lawful(self) -> None:
        verdict = pgf._run_module(
            self.ast,
            {
                "verkuerzung_festgestellt": True,
                "gesetzliche_grundlage": True,
                "milderes_mittel_geprueft": True,
                "abwaegung_dokumentiert": True,
                "anhoerung_erfolgt": True,
                "entscheidung_begruendet": True,
                "rechtsweg_eroeffnet": True,
                "akteneinsicht_gewaehrt": True,
            },
        )
        self.assertEqual(verdict["status"], "OK")
        self.assertEqual(verdict["urteil"], "RECHTMAESSIG")
        self.assertEqual(verdict["verhaeltnismaessigkeit"], "VERHAELTNISMAESSIG")

    def test_module_reports_procedural_defect(self) -> None:
        verdict = pgf._run_module(
            self.ast,
            {
                "verkuerzung_festgestellt": True,
                "gesetzliche_grundlage": True,
                "milderes_mittel_geprueft": True,
                "abwaegung_dokumentiert": True,
                "anhoerung_erfolgt": False,
                "entscheidung_begruendet": False,
            },
        )
        self.assertEqual(verdict["status"], "OK")
        self.assertFalse(verdict["verfahrensgarantien"])
        self.assertEqual(verdict["urteil"], "RECHTSWIDRIG")

    def test_no_breach_halts_the_examination(self) -> None:
        """Ohne festgestellte Verkürzung darf gar kein Eingriff konstruiert werden."""
        verdict = pgf._run_module(self.ast, {"gesetzliche_grundlage": False})
        self.assertEqual(verdict["status"], "BOTTOM")
        self.assertIn("Kein Eingriff festgestellt", verdict["error"])


class NormDensityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = load_fobbe_artifact("ce_bverfg_normindex")

    def test_single_norm_counts_match_index(self) -> None:
        norm = "GG_Art_1"
        density = pgf._norm_density(self.index, [norm])
        self.assertEqual(density["per_norm"][norm], len(self.index["norm_index"][norm]))

    def test_intersection_is_a_subset_of_each_norm(self) -> None:
        norms = ["GG_Art_1", "GG_Art_2"]
        density = pgf._norm_density(self.index, norms)
        self.assertLessEqual(density["documents_intersection"], min(density["per_norm"].values()))
        self.assertGreaterEqual(density["documents_union"], max(density["per_norm"].values()))

    def test_unindexed_norm_yields_zero(self) -> None:
        density = pgf._norm_density(self.index, ["GIBT_ES_NICHT_Sec_999"])
        self.assertEqual(density["per_norm"]["GIBT_ES_NICHT_Sec_999"], 0)
        self.assertEqual(density["documents_intersection"], 0)


class DiscoveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = load_fobbe_artifact("ce_bverfg_normindex")

    def test_discovered_pairs_are_never_co_cited(self) -> None:
        discovered = pgf._discover_candidates(self.index, max_new=4)
        for cand in discovered:
            a, b = cand["norms"]
            shared = set(self.index["norm_index"].get(a, [])) & set(self.index["norm_index"].get(b, []))
            self.assertFalse(shared, f"{a} und {b} werden gemeinsam zitiert ({len(shared)} Dokumente)")

    def test_discovery_excludes_procedural_norms(self) -> None:
        discovered = pgf._discover_candidates(self.index, max_new=8)
        for cand in discovered:
            for norm in cand["norms"]:
                self.assertTrue(pgf._in_focus(norm), f"{norm} ist keine materielle Norm")

    def test_discovery_respects_max_new(self) -> None:
        self.assertLessEqual(len(pgf._discover_candidates(self.index, max_new=2)), 2)


class FinderEndToEndTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # The existing artefacts were produced by a real run; the test run must not
        # rewrite them, otherwise `unittest discover` leaves a dirty working tree.
        cls.report = pgf.run_gap_finder(write_reports=False)

    def test_report_structure(self) -> None:
        self.assertIn("corpus", self.report)
        self.assertIn("summary", self.report)
        self.assertEqual(self.report["summary"]["candidates"], len(self.report["findings"]))
        self.assertGreaterEqual(self.report["summary"]["candidates"], 6)

    def test_every_finding_has_a_status(self) -> None:
        for finding in self.report["findings"]:
            self.assertIn(finding["gap_status"], {"NO_VERIFIED_PRECEDENT", "PRECEDENT_EXISTS"})
            self.assertTrue(finding["norms"])

    def test_gap_status_matches_density(self) -> None:
        """Der Status darf nicht unabhängig von der Messung gesetzt werden."""
        for finding in self.report["findings"]:
            expected = (
                "NO_VERIFIED_PRECEDENT"
                if finding["density"]["documents_intersection"] == 0
                else "PRECEDENT_EXISTS"
            )
            self.assertEqual(finding["gap_status"], expected, finding["id"])

    def test_handlisted_candidates_have_module_verdicts(self) -> None:
        handlisted = [f for f in self.report["findings"] if not f["auto_discovered"]]
        self.assertTrue(handlisted)
        for finding in handlisted:
            self.assertEqual(finding["module_verdict"]["status"], "OK", finding["id"])
            self.assertIn(finding["module_verdict"]["urteil"], {"RECHTMAESSIG", "RECHTSWIDRIG"})

    def test_abduction_names_a_concrete_missing_fact(self) -> None:
        handlisted = [f for f in self.report["findings"] if not f["auto_discovered"]]
        for finding in handlisted:
            facts = finding["abduction"]["abduced_facts"]
            self.assertTrue(facts, f"{finding['id']}: keine fehlende Tatsache benannt")
            for fact in facts:
                # A fabricated comparison (`H > f(X)()`) must never appear as a fact.
                self.assertNotIn(">", fact, finding["id"])
                self.assertRegex(fact, r"^[a-z_][a-z0-9_]*\([^()]*\)$", finding["id"])

    def test_court_methodology_runs(self) -> None:
        for finding in self.report["findings"]:
            m = finding["court_methodology"]
            self.assertEqual(m["role"], "eigene_einreichung", finding["id"])
            self.assertEqual(m["legal_history_status"], "NOT_IN_LEGAL_HISTORY", finding["id"])
            self.assertEqual(m["audit_kind"], "einreichung", finding["id"])
            self.assertGreater(m["coverage_gaps_total"], 0, finding["id"])

    def test_the_generated_artefacts_match_the_pipeline(self) -> None:
        """Die Artefakte müssen zum aktuellen Code passen -- erzeugt, nicht gelesen.

        Frueher pruefte dieser Test zwei eingecheckte Dateien. Das machte den
        Arbeitsbaum zur Datenquelle: der Test konnte nur gruen sein, wenn jemand
        den Generator zuletzt laufen liess, und ein veralteter Commit sah wie ein
        Regressionsfehler aus. Die Berichte sind Ausgaben, also erzeugt der Test
        sie in einem Wegwerf-Verzeichnis und prueft sie dort.
        """
        import tempfile

        with tempfile.TemporaryDirectory(prefix="lex-gap-") as tmp:
            json_ziel = os.path.join(tmp, "precedent_gap_report.json")
            md_ziel = os.path.join(tmp, "precedent_gaps_social_privacy.md")
            with mock.patch.object(pgf, "REPORT_JSON", json_ziel), mock.patch.object(
                pgf, "REPORT_MD", md_ziel
            ):
                pgf.run_gap_finder(write_reports=True)

            self.assertTrue(os.path.exists(json_ziel))
            self.assertTrue(os.path.exists(md_ziel))
            with open(json_ziel, encoding="utf-8") as fh:
                payload = json.load(fh)

            self.assertEqual(
                payload["summary"]["candidates"], self.report["summary"]["candidates"]
            )
            self.assertEqual(
                payload["summary"]["no_verified_precedent"],
                self.report["summary"]["no_verified_precedent"],
            )
            with open(md_ziel, encoding="utf-8") as fh:
                markdown = fh.read()
            self.assertIn("NO_VERIFIED_PRECEDENT", markdown)
            self.assertIn("kein** Beweis", markdown)

    def test_finder_does_not_write_reports_when_asked_not_to(self) -> None:
        """`write_reports=False` darf keine Datei anfassen.

        Geprüft wird gegen ein Verzeichnis, das der Test kontrolliert, nicht gegen
        ein eingechecktes Artefakt: der Punkt ist, dass *nichts* geschrieben wird.
        """
        import tempfile

        with tempfile.TemporaryDirectory(prefix="lex-gap-ro-") as tmp:
            json_ziel = os.path.join(tmp, "precedent_gap_report.json")
            md_ziel = os.path.join(tmp, "precedent_gaps_social_privacy.md")
            with open(json_ziel, "w", encoding="utf-8") as fh:
                fh.write("sentinel-json")
            with open(md_ziel, "w", encoding="utf-8") as fh:
                fh.write("sentinel-md")
            with mock.patch.object(pgf, "REPORT_JSON", json_ziel), mock.patch.object(
                pgf, "REPORT_MD", md_ziel
            ):
                pgf.run_gap_finder(write_reports=False)
            with open(json_ziel, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "sentinel-json")
            with open(md_ziel, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "sentinel-md")

    def test_finder_does_not_clobber_coverage_report(self) -> None:
        """Der synthetische Probe-Schriftsatz darf den echten Report nicht ersetzen."""
        from examples import filing_coverage as fc

        before = fc.REPORT_PATH.read_text(encoding="utf-8") if fc.REPORT_PATH.exists() else None
        pgf.run_gap_finder(write_reports=False)
        after = fc.REPORT_PATH.read_text(encoding="utf-8") if fc.REPORT_PATH.exists() else None
        self.assertEqual(before, after)


class AbductionGuardTest(unittest.TestCase):
    def test_unevaluated_comparison_is_not_abduced(self) -> None:
        """`H > f(X)` ist kein fehlendes Faktum, sondern ein unauswertbarer Vergleich."""
        from dsl_adapters.blawx_parser import parse_blawx
        from dsl_adapters.scasp_solver import solve_scasp_query

        doc = parse_blawx(
            "unter(X) :- hoehe(X, H), H > grenze(X).\nhoehe(f, 150).\n",
            title="guard",
        )
        res = solve_scasp_query(doc, "unter(f)", ground_facts=[], allow_open_abduction=True)
        facts = (res["models"][0] if res["models"] else {}).get("abduced_facts", [])
        self.assertFalse(any(">" in f for f in facts), facts)

    def test_proper_abduction_still_works(self) -> None:
        from dsl_adapters.blawx_parser import parse_blawx
        from dsl_adapters.scasp_solver import solve_scasp_query

        doc = parse_blawx(
            "rechtfertigung(X) :- befugnis(X), erforderlich(X).\nfall(a).\n",
            title="guard-ok",
        )
        res = solve_scasp_query(doc, "rechtfertigung(a)", ground_facts=[], allow_open_abduction=True)
        facts = (res["models"][0] if res["models"] else {}).get("abduced_facts", [])
        self.assertEqual(sorted(facts), ["befugnis(a)", "erforderlich(a)"])


if __name__ == "__main__":
    unittest.main()
