"""
Automated verification tests for:
1. Downloaded German & EU jurisprudence (`Rechtsprechung`: 24 BVerfG, BGH, BVerwG, BSG, EuGH, VGH/OVG, OLG rulings)
2. Converted caselaw `.p2law` buckets, `CaselawNormRegistry`, and `JudicialPrecedentBridge`
3. Empirical 10-point Head-to-Head Benchmark (`LEX-℧` vs. `Catala` vs. `Lexpedite/Blawx`)
   including honest falsifier assertions proving measured strengths AND measured deficits.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.export_all_to_lex import LEX_DIR, _runtime_eval_ctx
from corpus.loader import (
    build_full_legal_context,
    verify_appellate_statutory_integrity,
    verify_caselaw_integrity,
    verify_all_statutory_integrity,
    verify_statutory_integrity,
)
from examples.benchmark_vs_catala_lexpedite import run_head_to_head_benchmark
from lex_upsilon import EvaluationError, evaluate, parse, verify_static_stability


class TestCatalaLexpediteBenchmarkAndCaselaw(unittest.TestCase):
    def test_01_caselaw_corpus_sha256_and_24_decisions_present(self) -> None:
        """All 5 caselaw JSON buckets (24 rulings) pass SHA-256 integrity verification."""
        verified = verify_caselaw_integrity()
        self.assertEqual(
            {k: v["total_cases"] for k, v in verified.items()},
            {
                "bverfg": 9,
                "bgh": 3,
                "bverwg_bsg": 4,
                "appellate_ai_fam": 5,
                "bmj_rii_official": 3,
            },
        )
        ctx = build_full_legal_context()
        # `total_articles` now spans core + statutory + appellate instruments.
        # Anchor on the composition instead of a frozen grand total, so that adding
        # an instrument cannot silently look like a regression.
        expected = sum(v["total_articles"] for v in verify_all_statutory_integrity().values())
        self.assertEqual(ctx["total_articles"], expected)
        appellate = sum(v["total_articles"] for v in verify_appellate_statutory_integrity().values())
        self.assertGreater(appellate, 0, "appellate statutes (EMRK, ZPO, BVerfGG, SGB I) must be loaded")
        self.assertEqual(ctx["total_decisions"], 24)
        self.assertIn("CASE_BVERFG_2022_11_15_1_BVR_166722", ctx["cases_by_id"])
        self.assertIn("CASE_BGH_2016_11_23_XII_ZB_14916", ctx["cases_by_id"])

    def test_02_caselaw_p2law_buckets_and_precedent_bridge_evaluate(self) -> None:
        """All 5 caselaw `.p2law` buckets + `CaselawNormRegistry` + `JudicialPrecedentBridge` evaluate & enforce § 31 BVerfGG."""
        reg_path = os.path.join(LEX_DIR, "caselaw_norm_registry.p2law")
        with open(reg_path, "r", encoding="utf-8") as fh:
            reg_ast = parse(fh.read())
        self.assertEqual(len(verify_static_stability(reg_ast)), 4)
        res_reg = evaluate(reg_ast, {"lex": build_full_legal_context()})
        self.assertEqual(res_reg["results"]["caselaw_manifest"]["total_decisions"], 24)

        jp_path = os.path.join(LEX_DIR, "judicial_precedent_bridge.p2law")
        with open(jp_path, "r", encoding="utf-8") as fh:
            jp_ast = parse(fh.read())
        self.assertEqual(len(verify_static_stability(jp_ast)), 4)
        res_jp = evaluate(jp_ast, _runtime_eval_ctx())
        self.assertEqual(res_jp["state"]["trace"]["verdict"], "FOLLOW_CONSTITUTIONAL_PRECEDENT")
        self.assertTrue(res_jp["state"]["trace"]["wick_converged"])

        # Falsifier: ignoring binding BVerfG precedent (§ 31 BVerfGG) triggers BOTTOM
        bad_ctx = _runtime_eval_ctx()
        bad_ctx["lex"]["binding_precedent_respected"] = False
        with self.assertRaisesRegex(EvaluationError, "GROUNDING_ANCHOR_INVALID"):
            evaluate(jp_ast, bad_ctx)

    def test_03_head_to_head_benchmark_measures_strengths_and_honest_deficits(self) -> None:
        """10-point benchmark empirically confirms 2 real deficits vs Catala/Lexpedite, 3 parity/mixed, 5 wins."""
        report = run_head_to_head_benchmark()
        by_id = {b["id"]: b for b in report["benchmarks"]}

        # Honest deficits must actually reproduce:
        b02 = by_id["B02_exact_money_and_date_arithmetic"]
        self.assertEqual(b02["verdict"], "WORSE_THAN_CATALA")
        self.assertFalse(b02["measured"]["lex_0_1_plus_0_2_equals_0_3"])
        self.assertFalse(b02["measured"]["has_native_money_fixed_point_type"])

        b04 = by_id["B04_abduction_stable_models_and_nlg_proofs"]
        self.assertEqual(b04["verdict"], "WORSE_THAN_LEXPEDITE")
        self.assertTrue(b04["measured"]["order_dependent_cycle_instead_of_multi_answer_sets"])
        self.assertFalse(b04["measured"]["abductive_missing_prerequisite_explained"])

        # Parity & Clear Strengths:
        b03 = by_id["B03_defeasible_horn_and_contradiction"]
        self.assertTrue(b03["measured"]["tweety_flies"])
        self.assertTrue(b03["measured"]["opus_negated_flies"])
        self.assertTrue(b03["measured"]["skipper_exception_on_plane_flies"])

        for strong_id in (
            "B06_constitutional_un_norm_hierarchy",
            "B07_verified_caselaw_precedent_binding",
            "B08_wick_recursion_and_autopoiesis",
            "B09_epistemic_grades_fallacies_and_self_critique",
            "B10_quantum_cognition_balancing",
        ):
            self.assertTrue(by_id[strong_id]["verdict"].startswith("BETTER"))

        self.assertEqual(report["tally"], {"worse_or_missing": 2, "parity_or_mixed": 3, "better": 5})


if __name__ == "__main__":
    unittest.main(verbosity=2)
