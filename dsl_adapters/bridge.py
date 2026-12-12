"""
Unified DSL dispatcher and compiler bridge from Catala / OPA Rego / Cedar / Blawx /
CLEAN / L4 / Akoma Ntoso / LegalRuleML / gii-norm into verified LEX-℧ (`p2-stable/1.2`).
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from typing import Any, Dict, List, Optional

from dsl_adapters.blawx_parser import (
    enumerate_stable_answer_sets,
    evaluate_blawx_defeasible,
    parse_blawx,
    parse_clean,
    solve_scasp_query,
)
from dsl_adapters.catala_parser import evaluate_catala_default_logic, parse_catala
from dsl_adapters.cedar_parser import evaluate_cedar_policies, parse_cedar
from dsl_adapters.ir import DslDocument, DslParseError
from dsl_adapters.l4_and_xml_parsers import parse_l4, parse_xml_legal_dsl
from dsl_adapters.rego_parser import evaluate_rego_policy, parse_rego
from lex_upsilon import parse as parse_lex, verify_static_stability


def detect_dsl_type(path: str) -> str:
    """Infer DSL family from filename extension."""
    low = path.lower()
    if low.endswith((".catala_en", ".catala_fr", ".catala_pl")):
        return "catala"
    if low.endswith(".rego"):
        return "rego"
    if low.endswith(".cedar"):
        return "cedar"
    if low.endswith((".yaml", ".yml", ".blawx", ".scasp")):
        return "blawx"
    if low.endswith(".clean"):
        return "clean"
    if low.endswith(".l4"):
        return "l4"
    if low.endswith(".xml") or low.endswith(".zip"):
        return "xml"
    raise DslParseError(f"Unsupported DSL extension for path: {path}")


def parse_dsl(source: str, dsl_type: str, title: str = "DslSource") -> DslDocument:
    """Parse raw DSL source text using the named adapter."""
    kind = dsl_type.lower()
    if kind == "catala":
        return parse_catala(source, title=title)
    if kind == "rego":
        return parse_rego(source, title=title)
    if kind == "cedar":
        return parse_cedar(source, title=title)
    if kind in ("blawx", "scasp"):
        return parse_blawx(source, title=title)
    if kind == "clean":
        return parse_clean(source, title=title)
    if kind == "l4":
        return parse_l4(source, title=title)
    if kind in ("xml", "akoma_ntoso", "akn", "legalruleml", "gii_norm"):
        return parse_xml_legal_dsl(source, title=title)
    raise DslParseError(f"Unknown DSL type: {dsl_type}")


def parse_dsl_file(path: str, dsl_type: Optional[str] = None) -> DslDocument:
    """Load and parse any supported DSL file (including gii-norm `.xml.zip`)."""
    kind = dsl_type or detect_dsl_type(path)
    title = os.path.basename(path)
    if path.lower().endswith(".zip"):
        with zipfile.ZipFile(path, "r") as zf:
            xml_names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
            if not xml_names:
                raise DslParseError(f"No XML payload inside archive {path}")
            raw_xml = zf.read(xml_names[0]).decode("utf-8", errors="replace")
            return parse_xml_legal_dsl(raw_xml, title=xml_names[0])

    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()
    return parse_dsl(content, dsl_type=kind, title=title)


def _sanitize_ident(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", name).strip("_")
    if not cleaned or not (cleaned[0].isalpha() or cleaned[0] == "_"):
        cleaned = f"Mod_{cleaned}"
    return cleaned


def _p2_str(s: str) -> str:
    """Format a Python string as a UTF-8-safe LEX-℧ string literal."""
    cleaned = s.replace("\r\n", "\n").replace("\r", "\n").replace("\b", " ").replace("\f", " ")
    cleaned = "".join(ch if (ord(ch) >= 32 or ch in "\n\t") else " " for ch in cleaned)
    escaped = (
        cleaned.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def compile_dsl_to_lex_upsilon(
    doc: DslDocument,
    norm_anchor: str = "Art. 1 Abs. 1, 3 GG / UN-BRK / UN-KRK / EU AI Act",
    wick_tau: float = 0.85,
    module_name: Optional[str] = None,
    source_path: Optional[str] = None,
    source_sha256: Optional[str] = None,
) -> str:
    """
    Compile any normalized `DslDocument` (Catala, Rego, Cedar, Blawx, L4, AKN, LRML, gii-norm)
    into a statically verified `LEX-℧` (`p2-stable/1.2`) `.p2law` accountability module
    preserving all parsed declarations, rules, and articles without truncation.
    """
    mod_name = _sanitize_ident(module_name or f"Bridge_{doc.dsl}_{doc.package_or_module}")[:64]
    rule_records: List[str] = []
    for r in doc.rules:
        rule_records.append(
            f"{{ id: {_p2_str(r.rule_id)}, kind: {_p2_str(r.kind)}, "
            f"target: {_p2_str(r.target)}, condition: {_p2_str(r.condition)}, "
            f"body: {_p2_str(r.body)}, defeasible: {'true' if r.defeasible else 'false'}, "
            f"exception_of: {_p2_str(r.exception_of)} }}"
        )
    decl_records: List[str] = []
    for d in doc.declarations:
        decl_records.append(
            f"{{ name: {_p2_str(d.name)}, kind: {_p2_str(d.kind)}, field_count: {len(d.fields)} }}"
        )
    art_records: List[str] = []
    for a in doc.articles:
        art_records.append(
            f"{{ id: {_p2_str(str(a.get('id', '')))}, label: {_p2_str(str(a.get('label', '')))}, "
            f"title: {_p2_str(str(a.get('title', a.get('title_de', a.get('title_en', '')))))} }}"
        )

    def _rec_list(recs: List[str]) -> str:
        if not recs:
            return "[]"
        return "[\n                " + ",\n                ".join(recs) + "\n            ]"

    src = f"""℧ {mod_name} @ "p2-stable/1.2" epoch 1 {{
    strata {{
        lex: Lex frozen;
        evidence: Evidence epistemic;
        audit: FallacyVec append_only;
        trace: State trace;
    }}

    ::embedded_check() : Bool stage 0 ↦ {{
        is_self ≔ ℧.evidence.state_or_system_is_party;
        ℧.trace.lambda ⇾ is_self;
        if is_self {{
            ℧.trace.state ⇾ |We⟩;
            ℧.trace.bias_disclosure ⇾ true;
        }} else {{
            ℧.trace.state ⇾ |I⟩;
            ℧.trace.bias_disclosure ⇾ false;
        }}
        return is_self;
    }}

    ::anchor_source_dsl() : Bool stage 1 ↦ {{
        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "Constitutional dignity floor violated");
        ℧.trace.source_dsl ⇾ {{
            dsl: {_p2_str(doc.dsl)},
            module: {_p2_str(doc.package_or_module)},
            source_path: {_p2_str(source_path or doc.title)},
            source_sha256: {_p2_str(source_sha256 or "")},
            norm_anchor: {_p2_str(norm_anchor)},
            declarations_count: {len(doc.declarations)},
            rules_count: {len(doc.rules)},
            articles_count: {len(doc.articles)},
            declarations: {_rec_list(decl_records)},
            rules: {_rec_list(rule_records)},
            articles: {_rec_list(art_records)}
        }};
        return true;
    }}

    ::fallacy_scanner() : Bool stage 2 ↦ {{
        scan ≔ scan_fallacies(℧.audit.flags);
        ℧.trace.fallacy_scan ⇾ scan;
        eff_gamma ≔ scan.gamma_max;
        if ℧.audit.gamma_max > eff_gamma {{
            eff_gamma ≔ ℧.audit.gamma_max;
        }}
        ⊢ eff_gamma < 4 else ⊥(UNMITIGATED_FALLACY_GATE, "Unmitigated DSL conflict or fallacy >= 4");
        return true;
    }}

    ::falsification_engine() : Bool stage 3 ↦ {{
        ⊢ ℧.audit.steelman_present else ⊥(UNMITIGATED_FALLACY_GATE, "Steelman counter-model required");
        ℧.trace.falsification ⇾ {{
            steelman_checked: ℧.audit.steelman_present,
            crucis_defined: ℧.audit.crucis_defined
        }};
        return true;
    }}

    ::evidence_grade() : Float stage 4 ↦ {{
        g ≔ ℧.evidence.claim_grade;
        ⊢ min_grade_ok(g) else ⊥(INSUFFICIENT_EVIDENCE, "Grade::E cannot justify rights restriction");
        cred ≔ grade_credibility(g);
        ℧.trace.credibility ⇾ cred;
        return cred;
    }}

    ::superpose() : Superpose<Verdict> stage 5 ↦ {{
        st_type ≔ classify_superpose(℧.evidence.superposition_mode);
        ℧.trace.superposition_type ⇾ st_type;
        p_accommodate ≔ born_prob(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im);
        ℧.trace.psi ⇾ p_accommodate;
        cands ≔ q_amp(℧.evidence.amp_restrict_re, ℧.evidence.amp_restrict_im, "ENFORCE_DSL_RESTRICTION")
              ⨁ q_amp(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im, "OBLIGE_RIGHTS_SAFEGUARD");
        ℧.trace.candidates ⇾ cands;
        return cands;
    }}

    ::recursive_judge() : Float stage 8 ↦ {{
        relaxed ≔ □(0.0 - self_prev, ⚓(℧.lex.equilibrium_anchor), fuel 12, wick {wick_tau});
        ℧.trace.wick_equilibrium ⇾ relaxed;
        return relaxed;
    }}

    ::invariance_check() : Bool stage 9 ↦ {{
        phi_ok ≔ ℧.lex.reciprocity_axiom && ℧.evidence.non_discrimination_invariant;
        ℧.trace.phi ⇾ phi_ok;
        return phi_ok;
    }}

    ::consensus() : Verdict stage 11 ↦ {{
        score_acc ≔ consensus_score(℧.trace.credibility, ℧.trace.psi, ℧.trace.phi, 0.0);
        score_res ≔ consensus_score(℧.trace.credibility, 0.25, ℧.trace.phi, 0.0);
        bal ≔ weighted(score_res, "ENFORCE_DSL_RESTRICTION")
            ⨁ weighted(score_acc, "OBLIGE_RIGHTS_SAFEGUARD");
        chosen ≔ select_ruling(bal);
        ℧.trace.verdict ⇾ chosen;
        return chosen;
    }}

    ::reflect() : Bool stage 13 ↦ {{
        hc ≔ heterological_check(℧.audit.self_falsifiable, ℧.audit.burden_met, ℧.audit.steelman_present);
        ℧.trace.heterological_check ⇾ hc;
        return hc.pass;
    }}

    ::introspective_delta() : Float stage 14 ↦ {{
        eps ≔ compute_epsilon(℧.audit.epsilon_probes);
        ℧.trace.eps ⇾ eps;
        return eps.eps_mean;
    }}

    pipeline {{
        embedded_check,
        anchor_source_dsl,
        fallacy_scanner,
        falsification_engine,
        evidence_grade,
        superpose,
        recursive_judge,
        invariance_check,
        consensus,
        reflect,
        introspective_delta
    }}
}}
"""
    ast = parse_lex(src)
    verify_static_stability(ast)
    return src


__all__ = [
    "DslDocument",
    "DslParseError",
    "parse_dsl",
    "parse_dsl_file",
    "parse_catala",
    "evaluate_catala_default_logic",
    "parse_rego",
    "evaluate_rego_policy",
    "parse_cedar",
    "evaluate_cedar_policies",
    "parse_blawx",
    "evaluate_blawx_defeasible",
    "solve_scasp_query",
    "enumerate_stable_answer_sets",
    "parse_clean",
    "parse_l4",
    "parse_xml_legal_dsl",
    "compile_dsl_to_lex_upsilon",
]
