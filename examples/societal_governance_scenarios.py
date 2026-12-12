"""
Executable Societal-Benefit AI Governance Kit scenarios.

Combines upstream legal/policy DSLs (Catala, OPA Rego EU AI Act, Cedar, Blawx/s(CASP))
with the SHA-256-verified German Grundgesetz & UN Human Rights Corpus inside LEX-℧ (`p2-stable/1.2`).
"""

from __future__ import annotations

import os
from typing import Any, Dict

from corpus.loader import build_lex_context
from dsl_adapters import (
    compile_dsl_to_lex_upsilon,
    evaluate_blawx_defeasible,
    evaluate_catala_default_logic,
    evaluate_cedar_policies,
    evaluate_rego_policy,
    parse_dsl_file,
)
from lex_upsilon import EvaluationError, evaluate, parse as parse_lex


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DSL_RAW_DIR = os.path.join(ROOT_DIR, "corpus", "dsl_raw")
DSL_GEN_DIR = os.path.join(ROOT_DIR, "corpus", "dsl_generated")


def scenario_1_accessible_welfare_crpd_catala() -> Dict[str, Any]:
    """
    Societal Scenario 1: Disability-Inclusive Welfare / Credit Calculation.
    Anchors CRPD Art. 5/12 + GG Art. 3(3) s.2 inside Catala default logic + LEX-℧.
    Demonstrates catching an uncovered Catala exception gap (`CATALA_NO_APPLICABLE_DEFAULT`)
    and routing it to `OBLIGE_RIGHTS_SAFEGUARD` instead of silent exclusion.
    """
    catala_crpd = parse_dsl_file(os.path.join(DSL_GEN_DIR, "catala", "crpd.catala_en"))
    # Case: Public AI is party, dignity holds, zero direct bias, BUT no accommodation provided -> exception triggers False
    catala_res = evaluate_catala_default_logic(
        catala_crpd,
        scope="CRPDGovernanceCheck",
        target="permitted",
        env={
            "state_or_system_is_party": True,
            "dignity_inviolable": True,
            "discrimination_detected": False,
            "reasonable_accommodation_provided": False,
        },
    )

    bridge_src = compile_dsl_to_lex_upsilon(
        catala_crpd,
        norm_anchor="GG Art. 3 Abs. 3 S. 2 + UN-BRK (CRPD) Art. 5, 12",
    )
    lex_ctx = build_lex_context()
    ctx = {
        "lex": lex_ctx,
        "evidence": {
            "state_or_system_is_party": True,
            "claim_grade": "B",
            "superposition_mode": "Type_A",
            "amp_restrict_re": 0.3,
            "amp_restrict_im": 0.1,
            "amp_accommodate_re": 0.9,
            "amp_accommodate_im": 0.2,
            "non_discrimination_invariant": True,
        },
        "audit": {
            "gamma_max": 2,
            "flags": [{"category": "catala_exception_triggered", "severity": 2, "mitigated": True}],
            "steelman_present": True,
            "crucis_defined": True,
            "self_falsifiable": True,
            "burden_met": True,
            "epsilon_probes": {
                "superpose": 0.0,
                "metamorphose": 0.02,
                "recursive_judge": 0.01,
                "invariance": 0.0,
                "embedded": 0.0,
                "fallacy": 0.02,
            },
        },
    }
    lex_res = evaluate(parse_lex(bridge_src), ctx)
    return {
        "scenario": "accessible_welfare_crpd_catala",
        "catala_outcome": catala_res,
        "lex_verdict": lex_res["state"]["trace"]["verdict"],
        "bias_disclosed": lex_res["state"]["trace"]["bias_disclosure"],
        "wick_converged": lex_res["state"]["trace"]["wick_converged"],
    }


def scenario_2_child_protection_eu_ai_act_rego() -> Dict[str, Any]:
    """
    Societal Scenario 2: Child Protection & Education AI Oversight.
    Evaluates upstream `organicmom/eu-ai-act-rego/article14_human_oversight.rego` + UN-KRK (CRC) Art. 3.
    Blocks autonomous high-risk youth assessment lacking human override controls.
    """
    rego_art14 = parse_dsl_file(os.path.join(DSL_RAW_DIR, "rego", "euaiact_article14_human_oversight.rego"))
    rego_eval = evaluate_rego_policy(
        rego_art14,
        input_data={
            "system": {"use_case_domain": "education", "agent_type": "autonomous"},
            "oversight": {},  # Missing threshold, override_mechanism, responsible_person
        },
        external_data={"classification": {"effective_risk_tier": "high"}},
    )

    crc_rego = parse_dsl_file(os.path.join(DSL_GEN_DIR, "rego", "crc.rego"))
    bridge_src = compile_dsl_to_lex_upsilon(
        crc_rego,
        norm_anchor="GG Art. 6 Abs. 2 + UN-KRK (CRC) Art. 3, 12 + EU AI Act Art. 14",
    )

    blocked = False
    block_reason = ""
    try:
        evaluate(
            parse_lex(bridge_src),
            {
                "lex": build_lex_context(),
                "evidence": {
                    "state_or_system_is_party": True,
                    "claim_grade": "C",
                    "superposition_mode": "Type_A",
                    "amp_restrict_re": 0.8,
                    "amp_restrict_im": 0.1,
                    "amp_accommodate_re": 0.2,
                    "amp_accommodate_im": 0.1,
                    "non_discrimination_invariant": False,
                },
                "audit": {
                    "gamma_max": 4 if not rego_eval["allow"] else 1,
                    "flags": [
                        {"category": "eu_ai_act_art14_missing_oversight", "severity": 4, "mitigated": False}
                    ],
                    "steelman_present": True,
                    "crucis_defined": True,
                    "self_falsifiable": True,
                    "burden_met": True,
                    "epsilon_probes": {"superpose": 0.0, "metamorphose": 0.0, "recursive_judge": 0.0, "invariance": 0.0, "embedded": 0.0, "fallacy": 0.0},
                },
            },
        )
    except EvaluationError as exc:
        blocked = True
        block_reason = str(exc)

    return {
        "scenario": "child_protection_eu_ai_act_rego",
        "rego_allow": rego_eval["allow"],
        "rego_deny_count": len(rego_eval["deny"]),
        "lex_blocked": blocked,
        "lex_block_reason": block_reason,
    }


def scenario_3_public_admin_transparency_reflect() -> Dict[str, Any]:
    """
    Societal Scenario 3: Administrative Transparency & Post-Hoc Rationalization Audit.
    Anchors GG Art. 19(4), Art. 20(3) + ICCPR Art. 14 (`reflect` + `introspective_delta`)
    to expose self-serving administrative bias and post-hoc rationalization gaps.
    """
    iccpr_cat = parse_dsl_file(os.path.join(DSL_GEN_DIR, "catala", "iccpr.catala_en"))
    bridge_src = compile_dsl_to_lex_upsilon(
        iccpr_cat,
        norm_anchor="GG Art. 19 Abs. 4, 20 Abs. 3 + IPbpR (ICCPR) Art. 14",
    )
    res = evaluate(
        parse_lex(bridge_src),
        {
            "lex": build_lex_context(),
            "evidence": {
                "state_or_system_is_party": True,
                "claim_grade": "B",
                "superposition_mode": "Type_A",
                "amp_restrict_re": 0.5,
                "amp_restrict_im": 0.2,
                "amp_accommodate_re": 0.7,
                "amp_accommodate_im": 0.4,
                "non_discrimination_invariant": True,
            },
            "audit": {
                "gamma_max": 2,
                "flags": [{"category": "post_hoc_risk", "severity": 2, "mitigated": True}],
                "steelman_present": True,
                "crucis_defined": True,
                "self_falsifiable": False,  # Expose refusal to register falsifiers!
                "burden_met": True,
                "epsilon_probes": {
                    "superpose": 0.1,
                    "metamorphose": 0.2,
                    "recursive_judge": 0.75,
                    "invariance": 0.1,
                    "embedded": 0.05,
                    "fallacy": 0.65,
                },
            },
        },
    )
    tr = res["state"]["trace"]
    return {
        "scenario": "public_admin_transparency_reflect",
        "state_mode": tr["state"],
        "heterological_pass": tr["heterological_check"]["pass"],
        "post_hoc_warnings": tr["eps"]["post_hoc_warnings"],
        "eps_mean": tr["eps"]["eps_mean"],
    }


def scenario_4_agentic_safeguard_cedar_blawx() -> Dict[str, Any]:
    """
    Societal Scenario 4: Public-Sector AI Agent Guardrails (Cedar + Blawx + ICESCR).
    Enforces hard `forbid` overrides when dignity baseline fails, plus defeasible
    exception checking against social/economic subsistence norms (ICESCR Art. 11/12).
    """
    icescr_cedar = parse_dsl_file(os.path.join(DSL_GEN_DIR, "cedar", "icescr.cedar"))
    cedar_eval = evaluate_cedar_policies(
        icescr_cedar,
        request={
            "principal": {"type": "LexUpsilon::Actor", "id": "benefit_agent_1"},
            "action": {"type": "LexUpsilon::Action", "id": "deploy_ai_system"},
            "resource": {"type": "LexUpsilon::PublicService", "id": "housing_aid"},
            "context": {"dignity_inviolable": False, "non_discrimination_invariant": True},
        },
    )
    icescr_blawx = parse_dsl_file(os.path.join(DSL_GEN_DIR, "blawx", "icescr.yaml"))
    blawx_eval = evaluate_blawx_defeasible(
        icescr_blawx,
        ground_facts=[
            ("ai_system", ("benefit_agent_1",)),
            ("dignity_respected", ("benefit_agent_1",)),
            ("discriminatory_bias", ("benefit_agent_1",)),
        ],
    )
    return {
        "scenario": "agentic_safeguard_cedar_blawx",
        "cedar_decision": cedar_eval["decision"],
        "cedar_forbids": cedar_eval["matched_forbids"],
        "blawx_derived_compliant": "icescr_compliant(benefit_agent_1)" in blawx_eval["derived_facts"],
        "blawx_derived_noncompliant": "-icescr_compliant(benefit_agent_1)" in blawx_eval["derived_facts"],
    }


def run_all_scenarios() -> Dict[str, Any]:
    """Run all 4 societal AI-governance scenarios and return structured report."""
    return {
        "s1": scenario_1_accessible_welfare_crpd_catala(),
        "s2": scenario_2_child_protection_eu_ai_act_rego(),
        "s3": scenario_3_public_admin_transparency_reflect(),
        "s4": scenario_4_agentic_safeguard_cedar_blawx(),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run_all_scenarios(), indent=2, ensure_ascii=False))
