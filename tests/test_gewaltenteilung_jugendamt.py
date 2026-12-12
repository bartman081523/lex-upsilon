"""
Test suite verifying:
  1. Official German statutory sources (SGB VIII, FamFG, BGB Buch 4 Familienrecht, SGB IX, BGG) & EU AI Act references
  2. Multi-DSL parity across all 30 statutory generated DSL files (5 statutes x 6 DSLs = 1,466 sections each)
  3. Static stability & round-trip bijectivity of `gewaltenteilung_jugendamt.p2law`
  4. Constitutional separation-of-powers & Jugendamt dual-role benchmarks + autopoiesis emergence falsifiers
"""

from __future__ import annotations

import json
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.loader import (
    build_full_legal_context,
    verify_appellate_statutory_integrity,
    verify_all_statutory_integrity,
    verify_corpus_integrity,
    verify_statutory_integrity,
)
from dsl_adapters import parse_dsl_file
from examples.gewaltenteilung_jugendamt_audit import (
    evaluate_jugendamt_system_case,
    run_benchmark_cases,
)
from lex_upsilon import (
    EvaluationError,
    emit,
    evaluate,
    parse as parse_lex,
    verify_static_stability,
)


DSL_GEN_DIR = os.path.join(ROOT_DIR, "corpus", "dsl_generated")
JUGENDAMT_P2LAW = os.path.join(ROOT_DIR, "corpus", "lex", "gewaltenteilung_jugendamt.p2law")


class TestGewaltenteilungJugendamtAutopoiesis(unittest.TestCase):
    def test_01_statutory_corpus_integrity_and_eu_ai_act_schema_present(self) -> None:
        """All 6 downloaded German federal statutes verify SHA-256.

        AO (Abgabenordnung, 501 sections) was added as a general-law source so the
        fiscal review path has a corpus behind it; the total is asserted from the
        manifest instead of a frozen number.
        """
        verified = verify_statutory_integrity()
        expected = {
            "sgb_8": 166,
            "famfg": 529,
            "bgb_fam": 491,
            "sgb_9": 249,
            "bgg": 31,
            "ao": 501,
        }
        self.assertEqual({k: v["total_articles"] for k, v in verified.items()}, expected)
        self.assertEqual(sum(v["total_articles"] for v in verified.values()), 1967)

        full_ctx = build_full_legal_context()
        # `total_articles` spans core + statutory + appellate instruments; assert the
        # composition rather than a frozen grand total that every new source would break.
        statutory_sum = sum(v["total_articles"] for v in verified.values())
        expected = sum(v["total_articles"] for v in verify_all_statutory_integrity().values())
        self.assertEqual(full_ctx["total_articles"], expected)
        self.assertEqual(statutory_sum, 1967)
        for req_id in (
            "SGB_VIII_Sec_8a",
            "SGB_VIII_Sec_42",
            "SGB_VIII_Sec_50",
            "SGB_VIII_Sec_70",
            "FAMFG_Sec_26",
            "FAMFG_Sec_64",
            "FAMFG_Sec_158",
            "FAMFG_Sec_162",
            "BGB_FAM_Sec_1666",
            "BGB_FAM_Sec_1666a",
        ):
            self.assertIn(req_id, full_ctx["articles_by_id"])

        schema_path = os.path.join(ROOT_DIR, "corpus", "raw", "eu_ai_act_schema.json")
        cov_path = os.path.join(ROOT_DIR, "corpus", "raw", "eu_ai_act_gopal_coverage.md")
        self.assertTrue(os.path.exists(schema_path))
        self.assertTrue(os.path.exists(cov_path))
        with open(schema_path, "r", encoding="utf-8") as fh:
            schema = json.load(fh)
        self.assertIn("$schema", schema)

    def test_02_all_30_statutory_generated_dsl_files_parse_with_section_parity(self) -> None:
        """All 5 statutes x 6 DSL formats (30 files) parse cleanly and preserve all 1,466 sections."""
        expected = {
            "sgb_8": 166,
            "famfg": 529,
            "bgb_fam": 491,
            "sgb_9": 249,
            "bgg": 31,
        }
        for slug, count in expected.items():
            akn = parse_dsl_file(os.path.join(DSL_GEN_DIR, "akn", f"{slug}.akn.xml"))
            self.assertEqual(len(akn.articles), count, f"AKN mismatch for {slug}")
            self.assertEqual(akn.metadata.get("country"), "de")

            cat = parse_dsl_file(os.path.join(DSL_GEN_DIR, "catala", f"{slug}.catala_en"))
            cat_secs = [a for a in cat.articles if a.get("level", 2) >= 2]
            self.assertEqual(len(cat_secs), count, f"Catala mismatch for {slug}")

            for ext_dir, ext in (("rego", ".rego"), ("cedar", ".cedar"), ("blawx", ".yaml"), ("l4", ".l4")):
                doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, ext_dir, f"{slug}{ext}"))
                self.assertTrue(doc.declarations or doc.rules)

    def test_03_gewaltenteilung_p2law_static_stability_and_bijection(self) -> None:
        """`gewaltenteilung_jugendamt.p2law` passes all 4 static checks and ASCII/Unicode round-trip."""
        with open(JUGENDAMT_P2LAW, "r", encoding="utf-8") as fh:
            ast = parse_lex(fh.read())
        self.assertEqual(len(verify_static_stability(ast)), 4)
        self.assertEqual(parse_lex(emit(ast, unicode_mode=False)), ast)
        self.assertEqual(parse_lex(emit(ast, unicode_mode=True)), ast)

    def test_04_jugendamt_regimes_open_drift_and_autopoietic_closure(self) -> None:
        """Benchmark compares open checks & balances vs role-conflict drift vs autopoietic closure."""
        bench = run_benchmark_cases()

        open_c = bench["open_separation"]
        self.assertFalse(open_c["catala_dual_role_conflict"]["value"])
        self.assertFalse(open_c["blawx_inobhutnahme_defeated"])
        self.assertEqual(open_c["rego_denies"], [])
        self.assertEqual(open_c["autopoiesis"]["classification"], "OPEN_SEPARATION_CONTRACTIVE")
        self.assertLess(open_c["autopoiesis"]["autopoietic_closure_score"], 0.1)
        self.assertEqual(open_c["lex_status"], "OK")
        self.assertTrue(open_c["lex_trace_summary"]["bias_disclosure"])
        self.assertTrue(open_c["lex_trace_summary"]["wick_converged"])
        self.assertEqual(open_c["lex_trace_summary"]["verdict"], "UPHOLD_PARENTAL_CARE_AND_SUPPORT_SGB8")

        drift_c = bench["role_conflict_drift"]
        self.assertTrue(drift_c["catala_dual_role_conflict"]["value"])
        self.assertTrue(drift_c["blawx_inobhutnahme_defeated"])
        self.assertEqual(len(drift_c["rego_denies"]), 1)
        self.assertEqual(drift_c["autopoiesis"]["classification"], "ROLE_CONFLICT_COUPLED_DRIFT")
        self.assertEqual(drift_c["lex_status"], "BLOCKED")
        self.assertIn("UNMITIGATED_FALLACY_GATE", drift_c["lex_error"])

        auto_c = bench["autopoietic_closure"]
        self.assertTrue(auto_c["catala_dual_role_conflict"]["value"])
        self.assertTrue(auto_c["blawx_inobhutnahme_defeated"])
        self.assertEqual(len(auto_c["rego_denies"]), 3)
        self.assertEqual(auto_c["autopoiesis"]["classification"], "AUTOPOIETIC_CLOSURE_DETECTED")
        self.assertGreaterEqual(auto_c["autopoiesis"]["autopoietic_closure_score"], 0.90)
        self.assertGreaterEqual(auto_c["autopoiesis"]["final_bias_persistence"], 0.95)
        self.assertTrue(auto_c["autopoiesis"]["temporal_lock_in"])
        self.assertEqual(auto_c["lex_status"], "BLOCKED")

    def test_05_falsifiers_constitutional_breach_and_heterological_leakage(self) -> None:
        """Tests Art. 20(2)/92 GG breach rejection and soft autopoiesis self-critique detection."""
        with open(JUGENDAMT_P2LAW, "r", encoding="utf-8") as fh:
            ast = parse_lex(fh.read())

        ctx_breach = {
            "lex": {**build_full_legal_context(), "separation_of_powers_intact": False},
            "evidence": {
                "jugendamt_is_prior_actor_or_party": True,
                "dual_role_disclosed": True,
                "claim_grade": "B",
                "superposition_mode": "Type_A",
                "amp_intervene_re": 0.4,
                "amp_intervene_im": 0.1,
                "amp_autonomy_re": 0.8,
                "amp_autonomy_im": 0.2,
                "independent_judicial_review": True,
            },
            "audit": {
                "gamma_max": 1,
                "flags": [],
                "steelman_present": True,
                "crucis_defined": True,
                "self_falsifiable": True,
                "burden_met": True,
                "epsilon_probes": {},
            },
        }
        with self.assertRaisesRegex(EvaluationError, "GROUNDING_ANCHOR_INVALID"):
            evaluate(ast, ctx_breach)

        # Counterfactual: below hard block thresholds (gamma=3, grade=C) yet missing self-falsification
        soft_closure = evaluate_jugendamt_system_case(
            case_name="D_soft_non_falsifiable_bias",
            counseling_and_8a_simultaneous=True,
            internal_separation_wall=True,
            parent_objection_without_judicial_order=False,
            ex_officio_investigation_sec26=True,
            expert_selected_independently=True,
            dual_role_disclosed=False,
            appeal_reframed_as_deficiency=False,
            claim_grade="C",
            steelman_present=True,
            self_falsifiable=False,
            circular_citation_ratio=0.4,
            unreviewed_duration_days=5,
            gamma_max=3,
            epsilon_probes={"superpose": 0.1, "metamorphose": 0.6, "recursive_judge": 0.7, "invariance": 0.5, "embedded": 0.8, "fallacy": 0.4},
        )
        self.assertEqual(soft_closure["lex_status"], "OK")
        self.assertFalse(soft_closure["lex_trace_summary"]["heterological_pass"])
        self.assertFalse(soft_closure["lex_trace_summary"]["bias_disclosure"])
        self.assertIn("recursive_judge", soft_closure["lex_trace_summary"]["post_hoc_warnings"])
        self.assertIn("embedded", soft_closure["lex_trace_summary"]["post_hoc_warnings"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
