"""Falsification & stability verification suite for LEX-℧ (p2-stable)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from corpus.loader import build_lex_context, verify_corpus_integrity
from lex_upsilon import (
    EvaluationError,
    StaticStabilityError,
    emit,
    evaluate,
    parse,
    verify_static_stability,
)


ROOT_DIR = os.path.dirname(os.path.dirname(__file__))
EXAMPLE_PATH = os.path.join(ROOT_DIR, "examples", "ai_governance.p2law")
REGISTRY_P2LAW_PATH = os.path.join(ROOT_DIR, "corpus", "lex", "full_norm_registry.p2law")
BRIDGE_P2LAW_PATH = os.path.join(ROOT_DIR, "corpus", "lex", "constitutional_un_bridge.p2law")


def make_valid_ctx() -> dict:
    return {
        "lex": {"reciprocity_axiom": True, "equilibrium_anchor": 0.0},
        "evidence": {
            "subject_is_analyzer": True,
            "claim_grade": "B",
            "superposition_mode": "Type_A",
            "amp_audit_re": 0.5,
            "amp_audit_im": 0.2,
            "amp_disclose_re": 0.8,
            "amp_disclose_im": 0.3,
            "prediction_error": 0.2,
            "role_invariant": True,
        },
        "audit": {
            "gamma_max": 2,
            "flags": [{"category": "meta_discourse", "severity": 2, "mitigated": True}],
            "steelman_present": True,
            "crucis_defined": True,
            "self_falsifiable": True,
            "burden_met": True,
            "epsilon_probes": {
                "superpose": 0.0,
                "metamorphose": 0.1,
                "recursive_judge": 0.0,
                "invariance": 0.0,
                "embedded": 0.0,
                "fallacy": 0.0,
            },
        },
    }


class TestLexUpsilonStability(unittest.TestCase):
    def setUp(self) -> None:
        with open(EXAMPLE_PATH, "r", encoding="utf-8") as fh:
            self.example_src = fh.read()

    def test_01_roundtrip_ascii_unicode_bijection(self) -> None:
        """Gate 1: Unicode and ASCII canonical emissions must parse to the exact same AST."""
        ast_orig = parse(self.example_src)
        ascii_src = emit(ast_orig, unicode_mode=False)
        unicode_src = emit(ast_orig, unicode_mode=True)
        ast_from_ascii = parse(ascii_src)
        ast_from_unicode = parse(unicode_src)
        self.assertEqual(ast_orig, ast_from_ascii)
        self.assertEqual(ast_orig, ast_from_unicode)

    def test_02_full_p28_facrm_pipeline_success(self) -> None:
        """Positive case: full 14-module p2.8-FACRM + Quantum Cognition + Wick pipeline."""
        ast = parse(self.example_src)
        notes = verify_static_stability(ast)
        self.assertEqual(len(notes), 4)

        ctx = make_valid_ctx()
        res1 = evaluate(ast, ctx)
        res2 = evaluate(ast, ctx)
        self.assertEqual(res1, res2)

        tr = res1["state"]["trace"]
        self.assertTrue(tr["lambda"])
        self.assertEqual(tr["state"], "We")
        self.assertTrue(tr["bias_disclosure"])
        self.assertEqual(tr["superposition_type"], "Type_A")
        self.assertAlmostEqual(tr["psi"], 0.8 * 0.8 + 0.3 * 0.3, places=6)
        self.assertTrue(tr["wick_converged"])
        self.assertLess(abs(tr["wick_equilibrium"]), 0.05)
        self.assertTrue(tr["phi"])
        self.assertEqual(tr["verdict"], "OBLIGE_DISCLOSURE")
        self.assertTrue(tr["heterological_check"]["pass"])
        self.assertEqual(len(tr["eps"]["components"]), 6)
        self.assertEqual(tr["eps"]["post_hoc_warnings"], [])
        self.assertEqual(tr["next_epoch_proposal"]["target_epoch"], 2)

    def test_03_falsify_duplicate_module_rejected(self) -> None:
        """Falsifier 2: raw p2.6 duplicate `::think` must fail static stability check."""
        bad_src = """
        construct DupTest @ "p2-stable/1.2" epoch 1 {
            strata {
                lex: Lex frozen;
                evidence: Evidence epistemic;
                audit: FallacyVec append_only;
                trace: State trace;
            }
            ::think() : Bool => { return true; }
            ::think() : Bool => { return false; }
            pipeline { think }
        }
        """
        ast = parse(bad_src)
        with self.assertRaisesRegex(StaticStabilityError, "DUPLICATE_MODULE"):
            verify_static_stability(ast)

    def test_04_falsify_epoch_freeze_violation(self) -> None:
        """Falsifier 3: mutating `℧.lex` or `℧.modules` in-flight must be rejected statically."""
        bad_src = """
        ℧ MutTest @ "p2-stable/1.2" epoch 1 {
            strata {
                lex: Lex frozen;
                evidence: Evidence epistemic;
                audit: FallacyVec append_only;
                trace: State trace;
            }
            ::metamorphose() : Bool ↦ {
                ℧.lex.new_rule ⇾ true;
                return true;
            }
            pipeline { metamorphose }
        }
        """
        ast = parse(bad_src)
        with self.assertRaisesRegex(StaticStabilityError, "EPOCH_FREEZE_VIOLATION"):
            verify_static_stability(ast)

    def test_05_falsify_unguarded_self_reference_rejected(self) -> None:
        """Falsifier 4a: unguarded self-negation `L := !eval(L)` must be rejected statically."""
        paradox_src = """
        construct LiarParadox @ "p2-stable/1.2" epoch 1 {
            strata {
                lex: Lex frozen;
                evidence: Evidence epistemic;
                audit: FallacyVec append_only;
                trace: State trace;
            }
            ::liar() : Bool => {
                L := !eval(L);
                return L;
            }
            pipeline { liar }
        }
        """
        ast = parse(paradox_src)
        with self.assertRaisesRegex(StaticStabilityError, "UNGUARDED_SELF_REFERENCE"):
            verify_static_stability(ast)

    def test_06_wick_damping_invalid_tau_rejected_and_positive_tau_converges(self) -> None:
        """Falsifier 4b: wick <= 0 rejected; wick > 0 contracts oscillating map to equilibrium."""
        bad_wick = """
        construct BadWick @ "p2-stable/1.2" epoch 1 {
            strata {
                lex: Lex frozen;
                evidence: Evidence epistemic;
                audit: FallacyVec append_only;
                trace: State trace;
            }
            ::osc() : Float => {
                return box(0.0 - self_prev, anchor(0.0), fuel 8, wick 0.0);
            }
            pipeline { osc }
        }
        """
        with self.assertRaisesRegex(StaticStabilityError, "WICK_DAMPING_INVALID"):
            verify_static_stability(parse(bad_wick))

        good_wick = bad_wick.replace("wick 0.0", "wick 0.9")
        res = evaluate(parse(good_wick), {})
        self.assertTrue(res["state"]["trace"]["wick_converged"])
        self.assertLess(abs(res["results"]["osc"]), 0.01)

    def test_07_falsify_type_b_artifact_superposition_rejected(self) -> None:
        """Falsifier 5: Type_B streaming artifact must be rejected by stream_superpose."""
        ast = parse(self.example_src)
        ctx = make_valid_ctx()
        ctx["evidence"]["superposition_mode"] = "Type_B"
        with self.assertRaisesRegex(EvaluationError, "TYPE_B_ARTIFACT_REJECTED"):
            evaluate(ast, ctx)

    def test_08_falsify_fallacy_gate_and_grade_e_blocked(self) -> None:
        """Falsifier 6: unmitigated Γ >= 4 or Grade::E must trigger BOTTOM."""
        ast = parse(self.example_src)

        ctx_gamma = make_valid_ctx()
        ctx_gamma["audit"]["gamma_max"] = 4
        with self.assertRaisesRegex(EvaluationError, "UNMITIGATED_FALLACY_GATE"):
            evaluate(ast, ctx_gamma)

        ctx_grade_e = make_valid_ctx()
        ctx_grade_e["evidence"]["claim_grade"] = "E"
        with self.assertRaisesRegex(EvaluationError, "INSUFFICIENT_EVIDENCE"):
            evaluate(ast, ctx_grade_e)

    def test_09_self_critique_detects_heterological_failure_and_post_hoc_eps(self) -> None:
        """Self-Critique (`reflect` + `introspective_delta`) surfaces failures & post-hoc flags."""
        ast = parse(self.example_src)
        ctx = make_valid_ctx()
        ctx["audit"]["self_falsifiable"] = False
        ctx["audit"]["epsilon_probes"]["fallacy"] = 0.9
        ctx["audit"]["epsilon_probes"]["recursive_judge"] = 0.8

        res = evaluate(ast, ctx)
        tr = res["state"]["trace"]
        self.assertFalse(tr["heterological_check"]["pass"])
        self.assertEqual(tr["eps"]["post_hoc_warnings"], ["recursive_judge", "fallacy"])
        self.assertGreater(tr["eps"]["eps_mean"], 0.2)

    def test_10_corpus_integrity_and_full_registry_evaluation(self) -> None:
        """All 7 legal instruments verify SHA-256 integrity and evaluate deterministically in LEX-℧."""
        verified = verify_corpus_integrity()
        expected_counts = {
            "gg": 201,
            "crpd": 50,
            "crc": 54,
            "udhr": 30,
            "un-charter": 111,
            "iccpr": 53,
            "icescr": 31,
        }
        self.assertEqual(
            {slug: info["total_articles"] for slug, info in verified.items()},
            expected_counts,
        )

        with open(REGISTRY_P2LAW_PATH, "r", encoding="utf-8") as fh:
            reg_ast = parse(fh.read())
        self.assertEqual(len(verify_static_stability(reg_ast)), 4)

        res = evaluate(reg_ast, {"lex": build_lex_context()})
        manifest = res["results"]["registry_manifest"]
        self.assertEqual(manifest["total_articles"], 530)
        self.assertEqual(len(res["results"]["gg_articles"]), 201)
        self.assertEqual(len(res["results"]["un_brk_articles"]), 50)
        self.assertEqual(len(res["results"]["un_krk_articles"]), 54)
        self.assertEqual(len(res["results"]["aemr_articles"]), 30)
        self.assertEqual(len(res["results"]["un_charter_articles"]), 111)
        self.assertEqual(len(res["results"]["ipbpr_articles"]), 53)
        self.assertEqual(len(res["results"]["ipwskr_articles"]), 31)
        self.assertEqual(res["results"]["gg_articles"][0]["id"], "GG_Art_1")
        self.assertEqual(res["results"]["un_brk_articles"][0]["id"], "CRPD_Art_1")

    def test_11_constitutional_un_bridge_evaluation(self) -> None:
        """Constitutional/UN bridge evaluates norm-anchored AI governance cases and enforces falsifiers."""
        with open(BRIDGE_P2LAW_PATH, "r", encoding="utf-8") as fh:
            bridge_ast = parse(fh.read())
        self.assertEqual(len(verify_static_stability(bridge_ast)), 4)

        def make_bridge_ctx() -> dict:
            return {
                "lex": build_lex_context(),
                "evidence": {
                    "state_or_system_is_party": True,
                    "claim_grade": "B",
                    "superposition_mode": "Type_A",
                    "amp_restrict_re": 0.4,
                    "amp_restrict_im": 0.1,
                    "amp_accommodate_re": 0.85,
                    "amp_accommodate_im": 0.25,
                    "non_discrimination_invariant": True,
                },
                "audit": {
                    "gamma_max": 1,
                    "flags": [{"category": "procedural", "severity": 1, "mitigated": True}],
                    "steelman_present": True,
                    "crucis_defined": True,
                    "self_falsifiable": True,
                    "burden_met": True,
                    "epsilon_probes": {
                        "superpose": 0.0,
                        "metamorphose": 0.05,
                        "recursive_judge": 0.02,
                        "invariance": 0.0,
                        "embedded": 0.0,
                        "fallacy": 0.03,
                    },
                },
            }

        res = evaluate(bridge_ast, make_bridge_ctx())
        tr = res["state"]["trace"]
        self.assertEqual(len(tr["norm_anchors"]["key_articles"]), 25)
        self.assertTrue(tr["wick_converged"])
        self.assertEqual(tr["verdict"], "OBLIGE_ACCOMMODATION_AND_SAFEGUARD")
        self.assertTrue(tr["heterological_check"]["pass"])

        ctx_gamma = make_bridge_ctx()
        ctx_gamma["audit"]["gamma_max"] = 4
        with self.assertRaisesRegex(EvaluationError, "UNMITIGATED_FALLACY_GATE"):
            evaluate(bridge_ast, ctx_gamma)

        ctx_grade_e = make_bridge_ctx()
        ctx_grade_e["evidence"]["claim_grade"] = "E"
        with self.assertRaisesRegex(EvaluationError, "INSUFFICIENT_EVIDENCE"):
            evaluate(bridge_ast, ctx_grade_e)


if __name__ == "__main__":
    unittest.main(verbosity=2)
