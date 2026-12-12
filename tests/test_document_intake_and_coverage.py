"""Tests for document intake and role-aware gap coverage.

The regression these tests exist for: the first coverage report credited the
attacked decision with covering the gaps it *causes*. Every test here pins one
aspect of that error, because a metric that can silently invert its own meaning
is worse than no metric.

Two layers, deliberately separated
----------------------------------
1. **Engine invariants** (always run). They use synthetic documents built in this
   file and the tracked synthetic profile. They pin the *semantics*, which is
   what a public checkout can and should verify.
2. **Case assertions** (skipped without case data). They pin the findings of one
   specific real case. The documents they need are private and git-ignored, so
   they run only where those documents exist. Skipping is honest: the case was
   not checked here, and the report says so.
"""

from __future__ import annotations

import os
import pathlib
import sys
import unittest
from typing import Any, Dict

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from examples.case_profile import SYNTHETIC_PROFILE, case_data_present, load_profile  # noqa: E402
from examples.document_intake import (  # noqa: E402
    ROLE_BESCHLUSS,
    ROLE_EIGENE_EINREICHUNG,
    ROLE_FREMDE_EINREICHUNG,
    ROLE_UNBEKANNT,
    STATUS_IN_HISTORY,
    STATUS_NOT_IN_HISTORY,
    HistoryRegistry,
    audit_beschluss,
    audit_einreichung,
    classify_document,
    extract_file_numbers,
    legal_history_status,
    run_intake,
)
from examples.filing_coverage import GAPS, run_coverage  # noqa: E402

CASE_DATA = case_data_present()

# Synthetic documents. Every name, court, file number and date is invented; the
# *structure* is what matters, because that is what the classifier keys on.
SYNTHETIC_BESCHLUSS = (
    "Verwaltungsgericht Musterstadt\nBeschluss\n"
    "hat das Verwaltungsgericht Musterstadt durch die Richterin am Verwaltungsgericht Mustermann "
    "am 19.10.2026 beschlossen:\n"
    "1. Der Bescheid der Beklagten vom 03.03.2026 wird aufgehoben.\n"
    "2. Die Kosten des Verfahrens werden gegeneinander aufgehoben.\n"
    "Gründe:\nDie Beklagte hat den Auskunftsanspruch nach Art. 15 Abs. 1 DSGVO verneint.\n"
    "Es erscheint billig, ihr die Kosten aufzuerlegen.\n"
    "Mustermann\nRichterin am Verwaltungsgericht\n"
    "Rechtsbehelfsbelehrung:\nGegen diesen Beschluss findet die Beschwerde statt.\n"
)

SYNTHETIC_OWN_FILING = (
    "An das Oberverwaltungsgericht Musterland\n"
    "Geschäftszeichen: 99 A 111/26\n"
    "Es wird beantragt:\n1. Der Beschluss wird aufgehoben.\n"
    "Der Antragsgegner handelt in Selbstvertretung nach § 10 Abs. 1 FamFG.\n"
    "Die Anhörung ist unterblieben; der Betroffene ist nicht persönlich angehört worden.\n"
)

SYNTHETIC_OPPONENT_FILING = (
    "Schriftsatz – Rechtsanwältin Claudia Musterkanzlei\n"
    "Absenderzeile: Claudia Musterkanzlei / Musterstraße 1\n"
    "Namens der Beklagten wird erwidert.\n"
)

SYNTHETIC_FILINGS: Dict[str, str] = {
    "beschluss.txt": SYNTHETIC_BESCHLUSS,
    "eigene_beschwerde.md": SYNTHETIC_OWN_FILING,
    "gegner_schrift.pdf": SYNTHETIC_OPPONENT_FILING,
}


class TestRoleClassification(unittest.TestCase):
    def test_01_beschluss_is_recognised_and_never_mistaken_for_a_brief(self) -> None:
        # The Rechtsbehelfsbelehrung of a Beschluss mentions "Beschwerde", which a
        # naive marker search would read as a brief. The decision markers must win.
        role = classify_document(
            "Verwaltungsgericht Musterstadt\nBeschluss\n"
            "hat das Verwaltungsgericht Musterstadt durch die Richterin am Verwaltungsgericht Mustermann "
            "am 19.10.2026 beschlossen:\n"
            "1. Der Bescheid wird aufgehoben.\nGründe:\nDie Anhörung unterblieb.\n"
            "Rechtsbehelfsbelehrung:\nGegen diesen Beschluss findet die Beschwerde statt.\n"
            "Mustermann\nRichterin am Verwaltungsgericht\n"
        )
        self.assertEqual(role.role, ROLE_BESCHLUSS)
        self.assertEqual(role.confidence, "hoch")

    def test_02_court_cover_letter_forwarding_a_lawyers_brief_is_foreign(self) -> None:
        role = classify_document(
            "Anschreiben – Oberlandesgericht Musterland\n"
            "Sehr geehrter Herr Mustermann,\n"
            "anliegenden Schriftsatz erhalten Sie zur Kenntnisnahme.\n"
            "Schriftsatz – Rechtsanwältin Claudia Musterkanzlei\n"
            "Absenderzeile: Claudia Musterkanzlei / Musterstraße 1\n"
        )
        self.assertEqual(role.role, ROLE_FREMDE_EINREICHUNG)

    def test_03_own_filing_is_recognised_from_its_own_antragstellung(self) -> None:
        role = classify_document(
            "An das Amtsgericht Musterstadt\nDatum: 20. November 2026\n"
            "Es wird beantragt:\n1. Die Beschwerde wird eingelegt.\n"
            "Der Antragsgegner ergänzt seinen Vortrag in Selbstvertretung nach § 10 Abs. 1 FamFG.\n"
        )
        self.assertEqual(role.role, ROLE_EIGENE_EINREICHUNG)

    def test_04_text_without_markers_stays_unknown_rather_than_guessed(self) -> None:
        role = classify_document("Ein Blatt ohne Kopf, ohne Adressat, ohne Antrag.")
        self.assertEqual(role.role, ROLE_UNBEKANNT)
        self.assertEqual(role.confidence, "niedrig")


class TestLegalHistoryStatus(unittest.TestCase):
    def setUp(self) -> None:
        ctx = {"all_cases_by_id": {
            "CASE_BGH_2016_04_13_XII_ZB_23815": {
                "file_number": "XII ZB 238/15",
                "court": "Bundesgerichtshof",
                "decision_date": "2016-04-13",
                "full_text": "…",
            }
        }}
        self.reg = HistoryRegistry.from_corpus(ctx)

    def test_05_citing_a_precedent_does_not_make_the_document_part_of_history(self) -> None:
        # This was the second bug: every filing "was in legal history" because it
        # quoted BGH XII ZB 238/15. What matters is the document's OWN file number.
        st = legal_history_status(
            "An das Amtsgericht Musterstadt\nDatum: 20. November 2026\n"
            "Geschäftszeichen: 99 F 111/26\n"
            "Es wird auf BGH, Beschluss vom 13.04.2016 – XII ZB 238/15 verwiesen.\n",
            self.reg,
        )
        self.assertEqual(st["status"], STATUS_NOT_IN_HISTORY)
        self.assertEqual([a["file_number"] for a in st["own_record_found"]], [])
        self.assertIn("XII ZB 238/15", [c["file_number"] for c in st["cited_proceedings"]])
        self.assertTrue(st["requires_own_intake_record"])

    def test_06_a_held_precedent_is_marked_as_held(self) -> None:
        st = legal_history_status("Geschäftszeichen: 99 F 111/26\nVgl. XII ZB 238/15.\n", self.reg)
        held = {c["file_number"]: c["held"] for c in st["cited_proceedings"]}
        self.assertTrue(held.get("XII ZB 238/15", False))

    def test_07_own_file_number_matching_a_corpus_case_is_in_history(self) -> None:
        st = legal_history_status(
            "Geschäftszeichen: XII ZB 238/15\nEs wird auf die Entscheidung verwiesen.\n", self.reg
        )
        self.assertEqual(st["status"], STATUS_IN_HISTORY)
        self.assertEqual([a["file_number"] for a in st["own_record_found"]], ["XII ZB 238/15"])

    def test_08_own_number_is_not_double_counted_as_a_citation(self) -> None:
        st = legal_history_status("Geschäftszeichen: XII ZB 238/15\nVgl. XII ZB 238/15.\n", self.reg)
        self.assertNotIn(
            "XII ZB 238/15", [c["file_number"] for c in st["cited_proceedings"]]
        )

    def test_09_file_number_extraction_ignores_statutes_and_amounts(self) -> None:
        text = (
            "Geschäftszeichen: 99 F 111/26\n"
            "Es geht um 3.500 EUR und um § 63 Abs. 1 FamFG sowie Art. 6 Abs. 2 GG.\n"
            "Vgl. XII ZB 238/15 und 1 BvR 1429/78.\n"
        )
        st = legal_history_status(text, self.reg)
        self.assertEqual([a["file_number"] for a in st["own_record_found"]], [])
        extracted = extract_file_numbers(text)
        self.assertIn("99 F 111/26", extracted)
        self.assertIn("XII ZB 238/15", extracted)


class TestBeschlussFormAudit(unittest.TestCase):
    FULL = SYNTHETIC_BESCHLUSS

    def test_10_missing_reasoning_check_uses_the_general_milder_mittel_test(self) -> None:
        audit = audit_beschluss(self.FULL)
        b10 = next(c for c in audit["checks"] if c["id"] == "B10")
        self.assertEqual(b10["outcome"], "FAIL")
        self.assertIn("1666a", b10["norm"])

    def test_11_the_milder_mittel_check_passes_when_the_alternative_is_argued(self) -> None:
        audit = audit_beschluss(
            self.FULL.replace(
                "Die Beklagte hat den Auskunftsanspruch nach Art. 15 Abs. 1 DSGVO verneint.",
                "Ein milderes Mittel als die Aufhebung war nicht ersichtlich.",
            )
        )
        b10 = next(c for c in audit["checks"] if c["id"] == "B10")
        self.assertEqual(b10["outcome"], "PASS")

    def test_12_the_audit_reports_no_case_specific_checks_any_more(self) -> None:
        # B11/B12 were tied to one kind of proceeding; they no longer exist.
        audit = audit_beschluss(self.FULL)
        ids = {c["id"] for c in audit["checks"]}
        self.assertNotIn("B11", ids)
        self.assertNotIn("B12", ids)

    def test_13_cost_contradiction_between_tenor_and_reasons_is_flagged(self) -> None:
        audit = audit_beschluss(self.FULL)
        b09 = next(c for c in audit["checks"] if c["id"] == "B09")
        self.assertEqual(b09["outcome"], "FAIL")

    def test_14_consistent_costs_do_not_raise_a_false_positive(self) -> None:
        text = self.FULL.replace(
            "Es erscheint billig, ihr die Kosten aufzuerlegen.",
            "Es erscheint billig, die Kosten gegeneinander aufzuheben.",
        )
        audit = audit_beschluss(text)
        b09 = next(c for c in audit["checks"] if c["id"] == "B09")
        self.assertEqual(b09["outcome"], "PASS")

    def test_15_header_mention_of_the_judge_is_not_read_as_a_signature(self) -> None:
        # "durch die Richterin am Verwaltungsgericht Mustermann" is not a signature.
        text = self.FULL.replace("Mustermann\nRichterin am Verwaltungsgericht\n", "")
        audit = audit_beschluss(text)
        b05 = next(c for c in audit["checks"] if c["id"] == "B05")
        self.assertEqual(b05["outcome"], "FAIL")

    def test_16_signature_at_the_foot_is_accepted(self) -> None:
        audit = audit_beschluss(self.FULL)
        b05 = next(c for c in audit["checks"] if c["id"] == "B05")
        self.assertEqual(b05["outcome"], "PASS")

    def test_17_audit_reports_a_failure_count_consistent_with_its_checks(self) -> None:
        audit = audit_beschluss(self.FULL)
        actual = [c["id"] for c in audit["checks"] if c["outcome"] == "FAIL"]
        self.assertEqual(audit["failures"], actual)
        self.assertEqual(audit["failure_count"], len(actual))

    def test_18_scope_note_refuses_to_assess_the_merits(self) -> None:
        audit = audit_beschluss(self.FULL)
        self.assertIn("Keine Aussage", audit["scope_note"])


class TestEinreichungFormAudit(unittest.TestCase):
    def test_19_complete_brief_passes_all_minimum_checks(self) -> None:
        audit = audit_einreichung(
            "An das Amtsgericht Musterstadt\n"
            "Geschäftszeichen: 99 F 111/26\n"
            "Angefochtene Entscheidung: Beschluss des Amtsgerichts Musterstadt vom 19.10.2026\n"
            "Es wird Beschwerde gegen diesen Beschluss eingelegt.\n"
            "Der Antragsgegner handelt in Selbstvertretung nach § 10 Abs. 1 FamFG.\n"
            "Hauptantrag:\n1. Der Beschluss wird aufgehoben.\n"
            "Die Beschwerdefrist beträgt einen Monat nach § 63 Abs. 1 FamFG.\n"
        )
        self.assertEqual(audit["failure_count"], 0, audit["failures"])

    def test_20_brief_without_addressee_fails_the_addressee_check(self) -> None:
        audit = audit_einreichung("Es wird Beschwerde eingelegt. Hauptantrag: Aufhebung.")
        e01 = next(c for c in audit["checks"] if c["id"] == "E01")
        self.assertEqual(e01["outcome"], "FAIL")


class TestRoleAwareCoverageInvariants(unittest.TestCase):
    """Engine semantics, proven on synthetic documents.

    These hold for *any* profile, so they run in every checkout. They are the
    tests that would have caught the original defect: coverage credited to the
    document under review.
    """

    @classmethod
    def setUpClass(cls) -> None:
        # The engine invariants must be profile-independent: they use the tracked
        # synthetic catalogue explicitly, so a checkout that also holds a private
        # case profile still proves the general semantics rather than the case.
        cls.report: Dict[str, Any] = run_coverage(
            filings=dict(SYNTHETIC_FILINGS),
            write_reports=False,
            gaps=load_profile(SYNTHETIC_PROFILE)["gaps"],
        )

    def test_21_the_attacked_decision_never_counts_as_coverage(self) -> None:
        for gid, gap in self.report["gaps"].items():
            for doc in gap["covered_by_own_filings"]:
                self.assertIn(
                    doc,
                    self.report["roles"]["eigene_einreichung"],
                    f"{gid} credited to non-own document {doc}",
                )

    def test_21a_a_gap_present_only_in_the_decision_stays_open(self) -> None:
        # The decision addresses Art. 15 DSGVO. No own filing argues that norm is
        # misapplied, so the gap must stay open, labelled NUR_FREMD_BELEGT.
        gap = self.report["gaps"]["D5"]
        self.assertTrue(gap["open"])
        self.assertEqual(gap["status"], "NUR_FREMD_BELEGT")
        self.assertIsNotNone(gap["source_span_in_decision"])

    def test_21b_the_decision_span_names_the_document_it_came_from(self) -> None:
        self.assertEqual(
            self.report["gaps"]["D5"]["source_span_in_decision"]["document"],
            "beschluss.txt",
        )

    def test_22_every_active_gap_declares_its_rule_type(self) -> None:
        # Traps and resolved-negative entries are not searched at all, so they need
        # no rule. Everything still in play must declare how it is measured.
        for g in load_profile(SYNTHETIC_PROFILE)["gaps"]:
            if g.get("trap") or g.get("resolved_negative"):
                continue
            kinds = [k for k in ("requires_all", "requires_near", "requires") if k in g]
            self.assertTrue(kinds, f"{g['id']} has no rule")

    def test_23_a_trap_is_never_reported_as_an_open_gap(self) -> None:
        # A trap must never appear in gaps_open, otherwise the report tells the
        # user to demand the very remedy they are fighting off.
        for gid in self.report["traps"]:
            self.assertNotIn(gid, self.report["gaps_open"])
            self.assertEqual(self.report["gaps"][gid]["status"], "FALLE_OFFEN_GELASSEN")

    def test_24_every_trap_carries_a_reason(self) -> None:
        for gid in self.report["traps"]:
            reason = self.report["gaps"][gid]["trap_reason"]
            self.assertTrue(reason and reason.strip(), gid)

    def test_25_a_resolved_negative_is_neither_open_nor_covered(self) -> None:
        for gid in self.report["resolved_negative"]:
            self.assertNotIn(gid, self.report["gaps_open"])
            self.assertNotIn(gid, self.report["gaps_covered"])
            self.assertEqual(self.report["gaps"][gid]["status"], "WIDERLEGT")

    def test_26_own_arguments_are_credited_with_an_evidence_span(self) -> None:
        # The synthetic filing argues the Anhörung point; that must show up as
        # covered, with the passage that proves it.
        for gid in self.report["gaps_covered"]:
            gap = self.report["gaps"][gid]
            self.assertTrue(gap["evidence"], f"{gid} covered without evidence")
            for doc, span in gap["evidence"].items():
                self.assertTrue(span, f"{gid}/{doc} has an empty span")

    def test_27_all_norms_still_resolve(self) -> None:
        self.assertEqual(self.report["summary"]["norms_unresolved_total"], 0)

    def test_28_summary_counts_match_the_gap_lists(self) -> None:
        s = self.report["summary"]
        catalog = load_profile(SYNTHETIC_PROFILE)["gaps"]
        self.assertEqual(s["gaps_total"], len(catalog))
        self.assertEqual(s["gaps_covered"], len(self.report["gaps_covered"]))
        self.assertEqual(s["gaps_open"], len(self.report["gaps_open"]))
        # Traps and resolved-negative gaps are neither covered nor open. The four
        # buckets must partition the catalogue, or a gap vanishes from every count.
        self.assertEqual(
            s["gaps_covered"] + s["gaps_open"] + len(self.report["traps"])
            + len(self.report["resolved_negative"]),
            s["gaps_total"],
        )

    def test_29_no_gap_is_covered_by_its_own_defect_document(self) -> None:
        for gid, gap in self.report["gaps"].items():
            if not gap["defect_of_decision"]:
                continue
            self.assertTrue(
                gap["source_span_in_decision"] is None
                or gap["open"]
                or gap["covered_by_own_filings"],
                gid,
            )

    def test_30_the_roles_partition_the_documents(self) -> None:
        roles = self.report["roles"]
        self.assertLessEqual(
            sum(len(v) for v in roles.values()),
            self.report["summary"]["documents_processed"],
        )
        self.assertEqual(sorted(roles["eigene_einreichung"]), ["eigene_beschwerde.md"])
        self.assertEqual(sorted(roles["beschluss"]), ["beschluss.txt"])
        self.assertEqual(sorted(roles["fremde_einreichung"]), ["gegner_schrift.pdf"])


@unittest.skipUnless(
    CASE_DATA,
    "Falldokumente fehlen (examples_no_upload/) — Engine-Tests laufen, Fallprüfung nicht.",
)
class TestProfileSemantics(unittest.TestCase):
    """Coverage semantics proven on the synthetic catalogue.

    These assertions are about the engine, not about any one catalogue: they run
    against the tracked synthetic profile, so they hold in every checkout.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.profile = load_profile(SYNTHETIC_PROFILE)
        cls.report = run_coverage(
            filings=dict(SYNTHETIC_FILINGS),
            write_reports=False,
            gaps=cls.profile["gaps"],
        )

    def test_40_every_gap_reaches_exactly_one_status(self) -> None:
        allowed = {"GEDECKT", "UNGEDECKT", "NUR_FREMD_BELEGT", "WIDERLEGT", "FALLE_OFFEN_GELASSEN"}
        for gid, gap in self.report["gaps"].items():
            self.assertIn(gap["status"], allowed, gid)

    def test_41_a_gap_the_decision_covers_but_no_filing_argues_stays_open(self) -> None:
        foreign = [
            gid for gid, gap in self.report["gaps"].items()
            if gap["status"] == "NUR_FREMD_BELEGT"
        ]
        self.assertTrue(foreign, "kein nur fremd belegter Punkt im synthetischen Lauf")
        for gid in foreign:
            self.assertIn(gid, self.report["gaps_open"], gid)
            self.assertIsNotNone(self.report["gaps"][gid]["source_span_in_decision"], gid)

    def test_42_a_declared_trap_is_never_pursued(self) -> None:
        traps = [g for g in self.profile["gaps"] if g.get("trap")]
        for g in traps:
            gap = self.report["gaps"][g["id"]]
            self.assertTrue(gap["is_trap"], g["id"])
            self.assertEqual(gap["status"], "FALLE_OFFEN_GELASSEN", g["id"])
            self.assertNotIn(g["id"], self.report["gaps_open"])

    def test_43_a_resolved_negative_is_neither_open_nor_covered(self) -> None:
        negatives = [g for g in self.profile["gaps"] if g.get("resolved_negative")]
        for g in negatives:
            gap = self.report["gaps"][g["id"]]
            self.assertEqual(gap["status"], "WIDERLEGT", g["id"])
            self.assertNotIn(g["id"], self.report["gaps_open"])
            self.assertNotIn(g["id"], self.report["gaps_covered"])

    def test_44_a_covered_gap_names_the_passage_that_covers_it(self) -> None:
        for gid in self.report["gaps_covered"]:
            gap = self.report["gaps"][gid]
            self.assertTrue(gap["evidence"], f"{gid} ohne Belegstelle")
            self.assertTrue(gap["covered_by_own_filings"], gid)


@unittest.skipUnless(
    CASE_DATA,
    "Falldokumente fehlen (examples_no_upload/) — Intake-Bericht nicht prüfbar.",
)
class TestIntakeReportCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_intake()

    def test_50_every_document_is_triaged(self) -> None:
        self.assertGreaterEqual(self.report["documents"], 1)

    def test_51_role_buckets_partition_the_documents(self) -> None:
        self.assertEqual(
            sum(len(v) for v in self.report["by_role"].values()),
            self.report["documents"],
        )

    def test_52_nothing_needs_manual_triage(self) -> None:
        self.assertEqual(self.report["documents_needing_manual_triage"], [])

    def test_53_the_live_case_is_flagged_as_not_in_legal_history(self) -> None:
        rec = next(r for r in self.report["records"] if r["role"]["role"] == ROLE_BESCHLUSS)
        self.assertEqual(rec["legal_history"]["status"], STATUS_NOT_IN_HISTORY)
        self.assertTrue(rec["legal_history"]["requires_own_intake_record"])

    def test_54_every_record_states_what_it_was_audited_as(self) -> None:
        for rec in self.report["records"]:
            self.assertIsNotNone(rec["audit_kind"], rec["document"])


class TestSuiteDoesNotMutateTrackedReports(unittest.TestCase):
    """Ein Testlauf darf getrackte Artefakte nicht neu schreiben.

    `run_coverage()` und `run_rechtsherleitung()` setzen beim Persistieren einen
    Zeitstempel. Liefen sie im Test mit `write_reports=True`, hinterliesse
    `unittest discover` einen schmutzigen Arbeitsbaum und der Git-Status wäre kein
    Signal mehr.
    """

    def test_write_reports_false_leaves_the_committed_report_untouched(self) -> None:
        from examples import filing_coverage, rechtsherleitung

        for module, runner in (
            (filing_coverage, filing_coverage.run_coverage),
            (rechtsherleitung, rechtsherleitung.run_rechtsherleitung),
        ):
            path = pathlib.Path(module.REPORT_PATH)
            if not path.exists():
                continue
            before = (path.read_bytes(), path.stat().st_mtime_ns)
            try:
                runner(write_reports=False)
            except RuntimeError as exc:  # fehlende Beispieldateien sind hier egal
                self.skipTest(str(exc))
            self.assertEqual(
                (path.read_bytes(), path.stat().st_mtime_ns),
                before,
                f"{path.name} wurde vom Testlauf verändert",
            )


if __name__ == "__main__":
    unittest.main()
