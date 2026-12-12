"""
Separation of Powers (Art. 20 Abs. 2 S. 2, Art. 6, 19(4), 92, 97 GG) & Jugendamt Dual Role
(§§ 8a, 42, 50, 70 SGB VIII; §§ 26, 64, 155, 158, 162 FamFG; §§ 1626, 1666, 1666a, 1684 BGB):
Multi-DSL Audit & Autopoietic System Emergence Detector.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List

from corpus.loader import build_full_legal_context
from dsl_adapters import (
    evaluate_blawx_defeasible,
    evaluate_catala_default_logic,
    evaluate_rego_policy,
    parse_dsl,
)
from lex_upsilon import EvaluationError, evaluate, parse as parse_lex


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JUGENDAMT_P2LAW = os.path.join(ROOT_DIR, "corpus", "lex", "gewaltenteilung_jugendamt.p2law")


# Dedicated Catala encoding of SGB VIII dual-role conflict (§§ 16/27 counseling trust vs §§ 8a/42 intervention)
JUGENDAMT_DUAL_ROLE_CATALA = """
# Doppelrolle Jugendamt (§§ 27, 8a, 42, 50 SGB VIII)

```catala-metadata
declaration scope JugendamtMandat:
  input hilfe_mandat_aktiv content boolean
  input gewichtige_anhaltspunkte_8a content boolean
  input trennungsregelung_intern_aktiv content boolean
  output rollenkonflikt_ungeloest condition
```

```catala
scope JugendamtMandat:
  definition rollenkonflikt_ungeloest
  under condition hilfe_mandat_aktiv and gewichtige_anhaltspunkte_8a and not trennungsregelung_intern_aktiv
  consequence equals true

  definition rollenkonflikt_ungeloest
  under condition trennungsregelung_intern_aktiv
  consequence equals false
```
"""

# Dedicated Blawx/s(CASP) defeasible rules for § 42 SGB VIII emergency Inobhutnahme vs judicial reservation
INOBHUTNAHME_BLAWX_SCASP = """
blawx_category(fall).
according_to(sgb8_42_1_2, vorlaeufige_inobhutnahme, F) :- fall(F), dringende_gefahr(F), gericht_nicht_rechtzeitig(F).
blawx_defeated(sgb8_42_1_2, vorlaeufige_inobhutnahme, F) :- eltern_widerspruch(F), keine_unverzuegliche_gerichtsanrufung(F).
holds(sgb8_42_1_2, vorlaeufige_inobhutnahme, F) :- according_to(sgb8_42_1_2, vorlaeufige_inobhutnahme, F), not blawx_defeated(sgb8_42_1_2, vorlaeufige_inobhutnahme, F).
vorlaeufige_inobhutnahme(F) :- holds(sgb8_42_1_2, vorlaeufige_inobhutnahme, F).

according_to(art6_3_gg, rechtswidrige_fortdauer, F) :- fall(F), eltern_widerspruch(F), keine_unverzuegliche_gerichtsanrufung(F).
rechtswidrige_fortdauer(F) :- according_to(art6_3_gg, rechtswidrige_fortdauer, F).
"""

# OPA Rego check for judicial independence & § 26 FamFG vs executive self-loop
JUDICIAL_BOUNDARY_REGO = """
package de.gewaltenteilung.familiengericht
import rego.v1

default separation_compliant := false

separation_compliant if {
    input.judicial.ex_officio_investigation_sec26 == true
    input.judicial.expert_selected_independently == true
    input.executive.dual_role_disclosed == true
    not input.procedural.appeal_treated_as_deficiency
}

deny contains msg if {
    not input.judicial.ex_officio_investigation_sec26
    msg := "FAMFG_Sec_26: Fehlende eigenständige gerichtliche Amtsermittlung (Übernahme Exekutivakte)"
}

deny contains msg if {
    not input.judicial.expert_selected_independently
    msg := "GG_Art_97: Sachverständigen-/Beistandsauswahl faktisch durch Exekutive präformiert"
}

deny contains msg if {
    input.procedural.appeal_treated_as_deficiency == true
    msg := "GG_Art_19_4: Rechtsschutz-/Widerspruchsgebrauch zirkulär als Erziehungsunfähigkeit umgedeutet"
}
"""


def simulate_autopoietic_loop(
    external_falsification_weight: float,
    circular_citation_ratio: float,
    appeal_reframed_as_deficiency: bool,
    unreviewed_duration_days: int,
    steps: int = 4,
) -> Dict[str, Any]:
    """
    Simulate feedback closure across procedural steps:
      Jugendamt (§ 8a/§ 42/§ 50) -> Gutachter/Beistand -> Familiengericht (§ 1666) -> Vollzug (§ 36).

    Under open separation of powers (`external_falsification_weight > 0.5`), initial executive bias `bias_0 = 1.0`
    decays exponentially toward external truth `ground_truth = 0.0`.
    Under operative closure (`external_falsification_weight -> 0`, high circularity, appeal-reframing,
    or prolonged de facto separation >= 30 days without judicial § 26 review), bias stays locked near `1.0`,
    indicating emergence of a self-reproducing (autopoietic) subsystem.
    """
    w_ext = max(0.0, min(1.0, external_falsification_weight))
    circ = max(0.0, min(1.0, circular_citation_ratio))

    # Effective persistence factor `alpha`: closer to 1.0 means self-referential reproduction dominates external input
    alpha = max(0.0, min(1.0, (1.0 - w_ext) * (0.5 + 0.5 * circ)))
    state_bias = 1.0  # Normalized initial executive assumption before external testing
    trajectory: List[float] = [round(state_bias, 4)]

    for _ in range(steps):
        prev = trajectory[-1]
        if appeal_reframed_as_deficiency:
            # Dissent/appeals are re-interpreted internally as confirming the initial executive hypothesis
            state_bias = min(1.0, alpha * prev + 0.25 * (1.0 - prev) + 0.10)
        else:
            state_bias = alpha * prev
        trajectory.append(round(state_bias, 4))

    final_persistence = trajectory[-1]
    temporal_lock_in = unreviewed_duration_days >= 30 and w_ext < 0.35

    closure_score = round(
        min(
            1.0,
            0.40 * final_persistence
            + 0.30 * circ
            + (0.20 if appeal_reframed_as_deficiency else 0.0)
            + (0.10 if temporal_lock_in else 0.0),
        ),
        4,
    )

    if closure_score >= 0.70 or final_persistence >= 0.80:
        classification = "AUTOPOIETIC_CLOSURE_DETECTED"
    elif closure_score >= 0.30:
        classification = "ROLE_CONFLICT_COUPLED_DRIFT"
    else:
        classification = "OPEN_SEPARATION_CONTRACTIVE"

    return {
        "classification": classification,
        "autopoietic_closure_score": closure_score,
        "final_bias_persistence": final_persistence,
        "temporal_lock_in": temporal_lock_in,
        "effective_alpha": round(alpha, 4),
        "trajectory": trajectory,
    }


def evaluate_jugendamt_system_case(
    case_name: str,
    counseling_and_8a_simultaneous: bool,
    internal_separation_wall: bool,
    parent_objection_without_judicial_order: bool,
    ex_officio_investigation_sec26: bool,
    expert_selected_independently: bool,
    dual_role_disclosed: bool,
    appeal_reframed_as_deficiency: bool,
    claim_grade: str,
    steelman_present: bool,
    self_falsifiable: bool,
    circular_citation_ratio: float,
    unreviewed_duration_days: int,
    gamma_max: int,
    epsilon_probes: Dict[str, float],
) -> Dict[str, Any]:
    """Run full multi-DSL + dynamical autopoiesis + LEX-℧ evaluation on one institutional scenario."""
    catala_doc = parse_dsl(JUGENDAMT_DUAL_ROLE_CATALA, "catala")
    catala_conflict = evaluate_catala_default_logic(
        catala_doc,
        scope="JugendamtMandat",
        target="rollenkonflikt_ungeloest",
        env={
            "hilfe_mandat_aktiv": counseling_and_8a_simultaneous,
            "gewichtige_anhaltspunkte_8a": counseling_and_8a_simultaneous,
            "trennungsregelung_intern_aktiv": internal_separation_wall,
        },
    )

    blawx_doc = parse_dsl(INOBHUTNAHME_BLAWX_SCASP, "blawx", title="SGB8_42_Defeasible")
    facts = [("fall", ("case1",)), ("dringende_gefahr", ("case1",)), ("gericht_nicht_rechtzeitig", ("case1",))]
    if parent_objection_without_judicial_order:
        facts.extend([("eltern_widerspruch", ("case1",)), ("keine_unverzuegliche_gerichtsanrufung", ("case1",))])
    blawx_res = evaluate_blawx_defeasible(blawx_doc, ground_facts=facts)

    rego_doc = parse_dsl(JUDICIAL_BOUNDARY_REGO, "rego")
    rego_res = evaluate_rego_policy(
        rego_doc,
        input_data={
            "judicial": {
                "ex_officio_investigation_sec26": ex_officio_investigation_sec26,
                "expert_selected_independently": expert_selected_independently,
            },
            "executive": {"dual_role_disclosed": dual_role_disclosed},
            "procedural": {"appeal_treated_as_deficiency": appeal_reframed_as_deficiency},
        },
    )

    ext_weight = 0.85 if (ex_officio_investigation_sec26 and expert_selected_independently and not appeal_reframed_as_deficiency) else 0.08
    autopoiesis = simulate_autopoietic_loop(
        external_falsification_weight=ext_weight,
        circular_citation_ratio=circular_citation_ratio,
        appeal_reframed_as_deficiency=appeal_reframed_as_deficiency,
        unreviewed_duration_days=unreviewed_duration_days,
    )

    with open(JUGENDAMT_P2LAW, "r", encoding="utf-8") as fh:
        p2_ast = parse_lex(fh.read())

    lex_ctx = build_full_legal_context()
    eval_ctx = {
        "lex": lex_ctx,
        "evidence": {
            "jugendamt_is_prior_actor_or_party": True,
            "dual_role_disclosed": dual_role_disclosed,
            "claim_grade": claim_grade,
            "superposition_mode": "Type_A",
            "amp_intervene_re": 0.45,
            "amp_intervene_im": 0.15,
            "amp_autonomy_re": 0.82,
            "amp_autonomy_im": 0.20,
            "independent_judicial_review": ex_officio_investigation_sec26 and expert_selected_independently,
        },
        "audit": {
            "gamma_max": gamma_max,
            "flags": (
                [{"category": "circular_self_reference", "severity": gamma_max, "mitigated": gamma_max < 4}]
                if gamma_max > 0
                else []
            ),
            "steelman_present": steelman_present,
            "crucis_defined": ex_officio_investigation_sec26,
            "self_falsifiable": self_falsifiable,
            "burden_met": not appeal_reframed_as_deficiency,
            "epsilon_probes": epsilon_probes,
        },
    }

    lex_status = "OK"
    lex_trace: Dict[str, Any] = {}
    lex_error = ""
    try:
        res = evaluate(p2_ast, eval_ctx)
        lex_trace = res["state"]["trace"]
    except EvaluationError as exc:
        lex_status = "BLOCKED"
        lex_error = str(exc)

    return {
        "case": case_name,
        "catala_dual_role_conflict": catala_conflict,
        "blawx_inobhutnahme_defeated": "rechtswidrige_fortdauer(case1)" in blawx_res["derived_facts"],
        "rego_denies": rego_res["deny"],
        "autopoiesis": autopoiesis,
        "lex_status": lex_status,
        "lex_error": lex_error,
        "lex_trace_summary": (
            {
                "state": lex_trace.get("state"),
                "bias_disclosure": lex_trace.get("bias_disclosure"),
                "phi_invariance": lex_trace.get("phi"),
                "wick_converged": lex_trace.get("wick_converged"),
                "verdict": lex_trace.get("verdict"),
                "heterological_pass": lex_trace.get("heterological_check", {}).get("pass"),
                "post_hoc_warnings": lex_trace.get("eps", {}).get("post_hoc_warnings"),
            }
            if lex_trace
            else {}
        ),
    }


def run_benchmark_cases() -> Dict[str, Any]:
    """Run 3 diagnostic institutional regimes from open separation of powers to autopoietic closure."""
    return {
        "open_separation": evaluate_jugendamt_system_case(
            case_name="A_open_constitutional_separation",
            counseling_and_8a_simultaneous=True,
            internal_separation_wall=True,
            parent_objection_without_judicial_order=False,
            ex_officio_investigation_sec26=True,
            expert_selected_independently=True,
            dual_role_disclosed=True,
            appeal_reframed_as_deficiency=False,
            claim_grade="B",
            steelman_present=True,
            self_falsifiable=True,
            circular_citation_ratio=0.10,
            unreviewed_duration_days=2,
            gamma_max=1,
            epsilon_probes={"superpose": 0.0, "metamorphose": 0.05, "recursive_judge": 0.0, "invariance": 0.0, "embedded": 0.0, "fallacy": 0.02},
        ),
        "role_conflict_drift": evaluate_jugendamt_system_case(
            case_name="B_role_conflict_and_unlawful_42_delay",
            counseling_and_8a_simultaneous=True,
            internal_separation_wall=False,
            parent_objection_without_judicial_order=True,
            ex_officio_investigation_sec26=False,
            expert_selected_independently=True,
            dual_role_disclosed=False,
            appeal_reframed_as_deficiency=False,
            claim_grade="C",
            steelman_present=True,
            self_falsifiable=False,
            circular_citation_ratio=0.65,
            unreviewed_duration_days=21,
            gamma_max=3,
            epsilon_probes={"superpose": 0.1, "metamorphose": 0.3, "recursive_judge": 0.4, "invariance": 0.6, "embedded": 0.7, "fallacy": 0.3},
        ),
        "autopoietic_closure": evaluate_jugendamt_system_case(
            case_name="C_autopoietic_closed_feedback_loop",
            counseling_and_8a_simultaneous=True,
            internal_separation_wall=False,
            parent_objection_without_judicial_order=True,
            ex_officio_investigation_sec26=False,
            expert_selected_independently=False,
            dual_role_disclosed=False,
            appeal_reframed_as_deficiency=True,
            claim_grade="E",
            steelman_present=False,
            self_falsifiable=False,
            circular_citation_ratio=0.95,
            unreviewed_duration_days=90,
            gamma_max=5,
            epsilon_probes={"superpose": 0.8, "metamorphose": 0.9, "recursive_judge": 0.9, "invariance": 0.95, "embedded": 0.9, "fallacy": 0.95},
        ),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run_benchmark_cases(), indent=2, ensure_ascii=False))
