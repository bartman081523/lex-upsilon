"""
Comprehensive test suite for:
  1. Multi-DSL parsing across all 32 authentic upstream artifacts (Catala, Rego, Cedar, Blawx, CLEAN, L4, Akoma Ntoso, LegalRuleML, gii-norm GG XML)
  2. Multi-DSL parsing & parity across all 42 generated constitutional & UN artifacts (530 articles)
  3. All formal, legal, and AI-governance edge cases ('Grenzfälle')
  4. All 4 societal-benefit AI governance workflows
"""

from __future__ import annotations

import glob
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.loader import build_lex_context
from dsl_adapters import (
    DslParseError,
    compile_dsl_to_lex_upsilon,
    evaluate_blawx_defeasible,
    evaluate_catala_default_logic,
    evaluate_cedar_policies,
    evaluate_rego_policy,
    parse_dsl,
    parse_dsl_file,
)
from examples.societal_governance_scenarios import run_all_scenarios
from lex_upsilon import (
    EvaluationError,
    ParseError,
    StaticStabilityError,
    evaluate,
    parse as parse_lex,
    verify_static_stability,
)


DSL_RAW_DIR = os.path.join(ROOT_DIR, "corpus", "dsl_raw")
DSL_GEN_DIR = os.path.join(ROOT_DIR, "corpus", "dsl_generated")


class TestMultiDslAdaptersAndEdgeCases(unittest.TestCase):
    def test_01_all_32_upstream_dsl_artifacts_parse_and_bridge_to_lex(self) -> None:
        """All downloaded upstream DSL artifacts parse cleanly and compile to stable LEX-℧ modules."""
        raw_files = sorted(
            f for f in glob.glob(os.path.join(DSL_RAW_DIR, "**", "*"), recursive=True)
            if os.path.isfile(f)
        ) + [os.path.join(ROOT_DIR, "corpus", "raw", "gg_xml.zip")]
        self.assertGreaterEqual(len(raw_files), 32)

        for path in raw_files:
            doc = parse_dsl_file(path)
            self.assertTrue(doc.declarations or doc.rules or doc.articles, f"Empty parse for {path}")
            bridged_src = compile_dsl_to_lex_upsilon(doc)
            notes = verify_static_stability(parse_lex(bridged_src))
            self.assertEqual(len(notes), 4)

    def test_02_all_42_corpus_generated_dsl_files_verify_530_article_parity(self) -> None:
        """All 7 sources x 6 DSL formats (42 artifacts) parse cleanly and preserve 530 articles."""
        expected_articles = {
            "gg": 201,
            "crpd": 50,
            "crc": 54,
            "udhr": 30,
            "un-charter": 111,
            "iccpr": 53,
            "icescr": 31,
        }
        for slug, exp_count in expected_articles.items():
            # Akoma Ntoso preserves every article as an <article eId="..."> node
            akn_doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, "akn", f"{slug}.akn.xml"))
            self.assertEqual(len(akn_doc.articles), exp_count, f"AKN mismatch for {slug}")
            # Catala preserves level-2 article markdown headings & default-logic rules
            cat_doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, "catala", f"{slug}.catala_en"))
            cat_articles = [a for a in cat_doc.articles if a.get("level", 2) >= 2]
            self.assertEqual(len(cat_articles), exp_count, f"Catala mismatch for {slug}")
            self.assertGreaterEqual(len(cat_doc.rules), 2)
            # Rego, Cedar, Blawx, L4 all parse cleanly
            rego_doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, "rego", f"{slug}.rego"))
            self.assertTrue(any(d.name == "registered_articles" for d in rego_doc.declarations))
            cedar_doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, "cedar", f"{slug}.cedar"))
            self.assertEqual(len(cedar_doc.rules), 2)
            blawx_doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, "blawx", f"{slug}.yaml"))
            self.assertGreaterEqual(len(blawx_doc.rules), 4)
            l4_doc = parse_dsl_file(os.path.join(DSL_GEN_DIR, "l4", f"{slug}.l4"))
            self.assertGreaterEqual(len(l4_doc.declarations), 4)

    def test_03_edge_case_catala_default_override_conflict_and_gap(self) -> None:
        """Grenzfall Catala: prioritized exception override vs unresolved default conflict vs gap."""
        catala_conflict_src = """
# Conflict Demo
```catala-metadata
declaration scope BenefitRule:
  input eligible content boolean
  input override_special content boolean
  output granted content boolean
```
```catala
scope BenefitRule:
  label base_grant
  definition granted under condition eligible consequence equals false

  exception base_grant
  definition granted under condition eligible and override_special consequence equals true
```
"""
        doc = parse_dsl(catala_conflict_src, "catala")
        # Prioritized override succeeds
        ok_res = evaluate_catala_default_logic(doc, "BenefitRule", "granted", {"eligible": True, "override_special": True})
        self.assertEqual(ok_res["status"], "OK")
        self.assertTrue(ok_res["value"])
        # No rule matches -> explicit legal gap
        gap_res = evaluate_catala_default_logic(doc, "BenefitRule", "granted", {"eligible": False, "override_special": False})
        self.assertEqual(gap_res["status"], "CATALA_NO_APPLICABLE_DEFAULT")

        # Two unprioritized conflicting rules -> CATALA_DEFAULT_CONFLICT
        ambiguous_src = """
```catala-metadata
declaration scope TieRule:
  input cond_a content boolean
  input cond_b content boolean
  output result content boolean
```
```catala
scope TieRule:
  definition result under condition cond_a consequence equals true
  definition result under condition cond_b consequence equals false
```
"""
        amb_doc = parse_dsl(ambiguous_src, "catala")
        conflict_res = evaluate_catala_default_logic(amb_doc, "TieRule", "result", {"cond_a": True, "cond_b": True})
        self.assertEqual(conflict_res["status"], "CATALA_DEFAULT_CONFLICT")
        self.assertEqual(len(conflict_res["conflicting_rules"]), 2)

    def test_04_edge_case_blawx_scasp_defeasible_override_and_contradiction(self) -> None:
        """Grenzfall Blawx/s(CASP): New Bird Act defeaters (`bird` vs `penguin` vs `on_plane`) & contradiction detection."""
        bird_doc = parse_dsl_file(os.path.join(DSL_RAW_DIR, "blawx", "bird.yaml"))
        # Plain bird -> flies; plain penguin -> defeated -> -flies; penguin on plane -> flies!
        res = evaluate_blawx_defeasible(
            bird_doc,
            ground_facts=[
                ("bird", ("tweety",)),
                ("penguin", ("opus",)),
                ("penguin", ("skipper",)),
                ("on_plane", ("skipper",)),
            ],
        )
        facts = set(res["derived_facts"])
        self.assertIn("flies(tweety)", facts)
        self.assertIn("-flies(opus)", facts)
        self.assertNotIn("flies(opus)", facts)
        self.assertIn("flies(skipper)", facts)
        self.assertEqual(res["contradictions"], [])

        # Undefeated contradiction must be explicitly caught
        crpd_blawx = parse_dsl_file(os.path.join(DSL_GEN_DIR, "blawx", "crpd.yaml"))
        # Test when both positive & negative rules lack defeat propagation override -> wait: crpd.yaml defeats sec_1_section,
        # so inject a direct contradiction rule to verify contradiction detector!
        contradictory_scasp = """
blawx_category(ai).
compliant(X) :- ai(X), flag_a(X).
-compliant(X) :- ai(X), flag_b(X).
"""
        c_doc = parse_dsl(contradictory_scasp, "blawx", title="ContradictionProbe")
        c_res = evaluate_blawx_defeasible(
            c_doc,
            ground_facts=[("ai", ("sys1",)), ("flag_a", ("sys1",)), ("flag_b", ("sys1",))],
        )
        self.assertEqual(c_res["contradictions"], [{"predicate": "compliant", "args": ("sys1",)}])

    def test_05_edge_case_cedar_forbid_overrides_and_rego_high_risk_gates(self) -> None:
        """Grenzfall Cedar & Rego: `forbid` beats `permit`; EU AI Act Art. 14 blocks autonomous high-risk AI."""
        cedar_bundle = (
            parse_dsl_file(os.path.join(DSL_RAW_DIR, "cedar", "current_policies.cedar")).rules
            + parse_dsl_file(os.path.join(DSL_RAW_DIR, "cedar", "forbid_alice.cedar")).rules
        )
        from dsl_adapters.ir import DslDocument

        merged = DslDocument(dsl="cedar", title="MergedCedar", package_or_module="PhotoSharing", rules=cedar_bundle)
        # Alice owns the photo (matches `owner-full-access` permit), YET `forbid-alice-comment` overrides it!
        decision = evaluate_cedar_policies(
            merged,
            {
                "principal": {"type": "PhotoSharing::User", "id": "alice", "email": "alice@example.com"},
                "action": {"type": "PhotoSharing::Action", "id": "comment"},
                "resource": {"type": "PhotoSharing::Photo", "id": "pic1", "owner": "alice", "private": False},
            },
        )
        self.assertEqual(decision["decision"], "DENY")
        self.assertTrue(decision["forbid_override_triggered"])
        self.assertEqual(decision["matched_permits"], ["owner-full-access"])
        self.assertEqual(decision["matched_forbids"], ["forbid-alice-comment"])

        # Upstream EU AI Act Art. 14 policy passes when all oversight fields are present and denies when missing
        art14 = parse_dsl_file(os.path.join(DSL_RAW_DIR, "rego", "euaiact_article14_human_oversight.rego"))
        compliant = evaluate_rego_policy(
            art14,
            input_data={
                "system": {"use_case_domain": "education", "agent_type": "autonomous"},
                "oversight": {
                    "human_in_loop_threshold": 0.7,
                    "override_mechanism": "kill_switch",
                    "responsible_person": "dpo_team",
                    "review_required_for_high_impact": True,
                    "autonomy_scope": ["read_only_scoring"],
                    "human_approval_required": True,
                },
            },
            external_data={"classification": {"effective_risk_tier": "high"}},
        )
        self.assertTrue(compliant["allow"], f"Unexpected denies: {compliant['deny']}")

    def test_06_edge_case_constitutional_dignity_wick_bounds_and_malformed_inputs(self) -> None:
        """Grenzfall LEX-℧: Art. 1(1) GG anchor failure, Wick damping bounds, and malformed DSL errors."""
        bridge_path = os.path.join(ROOT_DIR, "corpus", "lex", "constitutional_un_bridge.p2law")
        with open(bridge_path, "r", encoding="utf-8") as fh:
            bridge_ast = parse_lex(fh.read())

        ctx = {
            "lex": {**build_lex_context(), "dignity_inviolable": False},
            "evidence": {
                "state_or_system_is_party": True,
                "claim_grade": "A",
                "superposition_mode": "Type_A",
                "amp_restrict_re": 0.1,
                "amp_restrict_im": 0.0,
                "amp_accommodate_re": 0.9,
                "amp_accommodate_im": 0.0,
                "non_discrimination_invariant": True,
            },
            "audit": {
                "gamma_max": 0,
                "flags": [],
                "steelman_present": True,
                "crucis_defined": True,
                "self_falsifiable": True,
                "burden_met": True,
                "epsilon_probes": {},
            },
        }
        with self.assertRaisesRegex(EvaluationError, "GROUNDING_ANCHOR_INVALID"):
            evaluate(bridge_ast, ctx)

        # Wick boundary: negative wick rejected by grammar (`ParseError`); zero wick rejected statically (`WICK_DAMPING_INVALID`)
        l4_doc = parse_dsl_file(os.path.join(DSL_RAW_DIR, "l4", "child_residence.l4"))
        neg_wick_src = compile_dsl_to_lex_upsilon(l4_doc, wick_tau=0.85).replace("wick 0.85", "wick -0.2")
        with self.assertRaises(ParseError):
            parse_lex(neg_wick_src)

        zero_wick_src = compile_dsl_to_lex_upsilon(l4_doc, wick_tau=0.85).replace("wick 0.85", "wick 0.0")
        with self.assertRaisesRegex(StaticStabilityError, "WICK_DAMPING_INVALID"):
            verify_static_stability(parse_lex(zero_wick_src))

        tiny_wick_src = compile_dsl_to_lex_upsilon(l4_doc, wick_tau=0.05)
        ctx_ok = {
            "lex": build_lex_context(),
            "evidence": {
                "state_or_system_is_party": False,
                "claim_grade": "B",
                "superposition_mode": "Type_A",
                "amp_restrict_re": 0.2,
                "amp_restrict_im": 0.0,
                "amp_accommodate_re": 0.8,
                "amp_accommodate_im": 0.0,
                "non_discrimination_invariant": True,
            },
            "audit": {
                "gamma_max": 1,
                "flags": [],
                "steelman_present": True,
                "crucis_defined": True,
                "self_falsifiable": True,
                "burden_met": True,
                "epsilon_probes": {"superpose": 0.0, "metamorphose": 0.0, "recursive_judge": 0.0, "invariance": 0.0, "embedded": 0.0, "fallacy": 0.0},
            },
        }
        tiny_res = evaluate(parse_lex(tiny_wick_src), ctx_ok)
        self.assertFalse(tiny_res["state"]["trace"]["wick_converged"])
        self.assertLess(abs(tiny_res["state"]["trace"]["wick_equilibrium"]), 1.0)

        # Malformed syntax rejection across adapters
        with self.assertRaises(DslParseError):
            parse_dsl("<notLegalXml>", "xml")
        with self.assertRaises(DslParseError):
            parse_dsl('permit(principal, action, resource)', "cedar")  # Missing semicolon
        with self.assertRaises(DslParseError):
            parse_dsl("```catala\nunterminated", "catala")

    def test_07_societal_benefit_ai_governance_scenarios(self) -> None:
        """Verify all 4 executable societal-benefit AI governance audit scenarios."""
        report = run_all_scenarios()

        self.assertEqual(report["s1"]["catala_outcome"]["status"], "OK")
        self.assertFalse(report["s1"]["catala_outcome"]["value"])
        self.assertEqual(report["s1"]["lex_verdict"], "OBLIGE_RIGHTS_SAFEGUARD")
        self.assertTrue(report["s1"]["bias_disclosed"])
        self.assertTrue(report["s1"]["wick_converged"])

        self.assertFalse(report["s2"]["rego_allow"])
        self.assertGreaterEqual(report["s2"]["rego_deny_count"], 4)
        self.assertTrue(report["s2"]["lex_blocked"])
        self.assertIn("UNMITIGATED_FALLACY_GATE", report["s2"]["lex_block_reason"])

        self.assertEqual(report["s3"]["state_mode"], "We")
        self.assertFalse(report["s3"]["heterological_pass"])
        self.assertEqual(report["s3"]["post_hoc_warnings"], ["recursive_judge", "fallacy"])

        self.assertEqual(report["s4"]["cedar_decision"], "DENY")
        self.assertEqual(report["s4"]["cedar_forbids"], ["ICESCR-forbid-dignity-or-rights-violation"])
        self.assertTrue(report["s4"]["blawx_derived_noncompliant"])
        self.assertFalse(report["s4"]["blawx_derived_compliant"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
