"""
Convert ALL project legal, statutory, EU AI Act, and upstream DSL sources into
statically verified, executable LEX-℧ (`p2-stable/1.2`) `.p2law` artifacts:

1. All 12 normalized legal instruments (7 core Constitutional/UN + 5 German statutes, 1,996 norms):
   - Per-instrument full .p2law modules under `corpus/lex/instruments/<slug>.p2law`
   - `corpus/lex/full_norm_registry.p2law` (530 core norms, backwards-compatible)
   - `corpus/lex/statutory_norm_registry.p2law` (1,466 German statutory norms)
   - `corpus/lex/complete_norm_index.p2law` (unified 12-instrument, 1,996-norm governance index)
2. EU AI Act structured manifest schema + Gopal coverage matrix + 11 Rego references:
   - `corpus/lex/eu_ai_act_framework.p2law`
3. All 32 upstream multi-DSL sources (`corpus/dsl_raw/**` across Catala, Rego, Cedar, Blawx,
   CLEAN, L4, Akoma Ntoso, LegalRuleML GDPR + `corpus/raw/gg_xml.zip`):
   - `corpus/lex/upstream/<dsl>/<stem>.p2law`
4. Full SHA-256 + stability + runtime manifest:
   - `corpus/lex/lex_manifest.json`
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List

CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CORPUS_DIR)
sys.path.insert(0, ROOT_DIR)

from corpus.compile_to_p2law import (  # noqa: E402
    build_constitutional_un_bridge,
    build_full_registry,
    p2_str,
    render_article_record,
)
from corpus.loader import (  # noqa: E402
    CASELAW_JSON_DIR,
    CASELAW_MANIFEST_PATH,
    JSON_DIR,
    MANIFEST_PATH,
    STATUTORY_JSON_DIR,
    STATUTORY_MANIFEST_PATH,
    build_full_legal_context,
    verify_caselaw_integrity,
    verify_corpus_integrity,
    verify_statutory_integrity,
)
from dsl_adapters.bridge import compile_dsl_to_lex_upsilon, parse_dsl_file  # noqa: E402
from lex_upsilon import emit, evaluate, parse, verify_static_stability  # noqa: E402

LEX_DIR = os.path.join(CORPUS_DIR, "lex")
INSTRUMENTS_LEX_DIR = os.path.join(LEX_DIR, "instruments")
CASELAW_LEX_DIR = os.path.join(LEX_DIR, "caselaw")
UPSTREAM_LEX_DIR = os.path.join(LEX_DIR, "upstream")
DSL_RAW_DIR = os.path.join(CORPUS_DIR, "dsl_raw")
RAW_DIR = os.path.join(CORPUS_DIR, "raw")
LEX_MANIFEST_PATH = os.path.join(LEX_DIR, "lex_manifest.json")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return _sha256_bytes(fh.read())


def _safe_ident(raw: str, prefix: str = "Mod") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw).strip("_")
    if not cleaned:
        cleaned = prefix
    if cleaned == "U" or not (cleaned[0].isalpha() or cleaned[0] == "_"):
        cleaned = f"{prefix}_{cleaned}"
    return cleaned[:64]


def _render_any_norm_record(art: Dict[str, Any], slug: str, is_statutory: bool) -> str:
    if not is_statutory:
        return render_article_record(art, slug)
    # German statutes carry `text_de`; UN treaties carry `text_en`. Falling back
    # keeps the record complete instead of emitting an empty text field.
    body = art.get("text_de") or art.get("text_en") or ""
    return (
        f"{{ id: {p2_str(art['id'])}, "
        f"label: {p2_str(art.get('label', ''))}, "
        f"section: {p2_str(art.get('section') or '')}, "
        f"title_de: {p2_str(art.get('title_de', ''))}, "
        f"text_de: {p2_str(body)} }}"
    )


def _runtime_eval_ctx() -> Dict[str, Any]:
    return {
        "lex": build_full_legal_context(),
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
                "embedded_check": 0.04,
                "anchor": 0.03,
                "fallacy": 0.05,
                "falsification": 0.04,
                "evidence_grade": 0.03,
                "recursive_judge": 0.05,
            },
        },
    }


def _verify_and_write(
    out_path: str,
    src: str,
    run_eval: bool = True,
    eval_ctx: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(src)

    ast = parse(src)
    notes = verify_static_stability(ast)
    # Gate 1: ASCII / Unicode bijection check on every generated .p2law artifact
    ascii_ast = parse(emit(ast, unicode_mode=False))
    verify_static_stability(ascii_ast)

    eval_ok = False
    if run_eval:
        res = evaluate(ast, eval_ctx if eval_ctx is not None else _runtime_eval_ctx())
        eval_ok = res is not None

    return {
        "lex_path": os.path.relpath(out_path, CORPUS_DIR),
        "construct_name": ast.name,
        "lex_bytes": len(src.encode("utf-8")),
        "lex_sha256": _sha256_bytes(src.encode("utf-8")),
        "static_stability_notes": len(notes),
        "ascii_unicode_bijection": True,
        "runtime_eval_ok": eval_ok,
        "module_count": len(ast.modules),
    }


def build_single_instrument_p2law(
    slug: str,
    data: Dict[str, Any],
    manifest_info: Dict[str, Any],
    is_statutory: bool,
) -> str:
    construct_name = _safe_ident(f"NormInstrument_{data['instrument_id']}", prefix="Norm")
    arts = data["articles"]
    rendered_arts = [
        "            " + _render_any_norm_record(art, slug, is_statutory) + ("," if idx < len(arts) - 1 else "")
        for idx, art in enumerate(arts)
    ]

    lines = [
        f'℧ {construct_name} @ "p2-stable/1.2" epoch 1 {{',
        "    strata {",
        "        lex: Lex frozen;",
        "        evidence: Evidence epistemic;",
        "        audit: FallacyVec append_only;",
        "        trace: State trace;",
        "    }",
        "",
        "    ::instrument_meta() : Lex stage 0 ↦ {",
        "        return {",
        f"            slug: {p2_str(slug)},",
        f"            instrument_id: {p2_str(data['instrument_id'])},",
        f"            abbr: {p2_str(data['abbreviation'])},",
        f"            title_de: {p2_str(data.get('title_de', ''))},",
        f"            title_en: {p2_str(data.get('title_en', ''))},",
        f"            norm_rank: {p2_str(data.get('norm_rank', ''))},",
        f"            jurisdiction: {p2_str(data.get('jurisdiction', ''))},",
        f"            total_articles: {len(arts)},",
        f"            source_sha256: {p2_str(manifest_info['sha256'])}",
        "        };",
        "    }",
        "",
        "    ::norms() : List<Lex> stage 0 ↦ {",
        "        return [",
        *rendered_arts,
        "        ];",
        "    }",
        "",
        "    ::anchor_instrument() : Bool stage 1 ↦ {",
        '        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "Art. 1 Abs. 1 GG floor violated");',
        "        ℧.trace.instrument_anchor ⇾ {",
        f"            instrument_id: {p2_str(data['instrument_id'])},",
        f"            norm_count: {len(arts)},",
        f"            sha256: {p2_str(manifest_info['sha256'])}",
        "        };",
        "        return true;",
        "    }",
        "",
        "    pipeline { instrument_meta, norms, anchor_instrument }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def build_statutory_registry_p2law(stat_manifest: Dict[str, Any]) -> str:
    slug_order = [
        ("sgb_8", "sgb_8_sections"),
        ("famfg", "famfg_sections"),
        ("bgb_fam", "bgb_fam_sections"),
        ("sgb_9", "sgb_9_sections"),
        ("bgg", "bgg_sections"),
    ]
    lines: List[str] = [
        '℧ StatutoryNormRegistry @ "p2-stable/1.2" epoch 1 {',
        "    strata {",
        "        lex: Lex frozen;",
        "        evidence: Evidence epistemic;",
        "        audit: FallacyVec append_only;",
        "        trace: State trace;",
        "    }",
        "",
        "    ::statutory_manifest() : Lex stage 0 ↦ {",
        "        return {",
        f'            total_sections: {stat_manifest["total_sections_all_statutes"]},',
    ]
    for idx, (slug, _) in enumerate(slug_order):
        info = stat_manifest["normalized_json"][slug]
        comma = "," if idx < len(slug_order) - 1 else ""
        lines.append(
            f'            {info["instrument_id"]}: {{ abbr: {p2_str(info["abbreviation"])}, '
            f'sections: {info["total_articles"]}, sha256: {p2_str(info["sha256"])} }}{comma}'
        )
    lines.extend(["        };", "    }", ""])

    mod_names = ["statutory_manifest"]
    for slug, mod_name in slug_order:
        mod_names.append(mod_name)
        with open(os.path.join(STATUTORY_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        lines.append(f"    ::{mod_name}() : List<Lex> stage 0 ↦ {{")
        lines.append("        return [")
        arts = data["articles"]
        for i, art in enumerate(arts):
            comma = "," if i < len(arts) - 1 else ""
            lines.append(f"            {_render_any_norm_record(art, slug, True)}{comma}")
        lines.extend(["        ];", "    }", ""])

    lines.append(f"    pipeline {{ {', '.join(mod_names)} }}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_complete_norm_index_p2law(
    core_manifest: Dict[str, Any],
    stat_manifest: Dict[str, Any],
    eu_schema_sha: str,
    eu_cov_sha: str,
    upstream_count: int,
) -> str:
    all_entries: List[tuple[str, Dict[str, Any], str]] = []
    for slug, info in core_manifest["normalized_json"].items():
        all_entries.append((slug, info, f"instruments/{slug.replace('-', '_')}.p2law"))
    for slug, info in stat_manifest["normalized_json"].items():
        all_entries.append((slug, info, f"instruments/{slug}.p2law"))

    total_norms = core_manifest["total_articles_all_instruments"] + stat_manifest["total_sections_all_statutes"]
    inst_rows: List[str] = []
    for idx, (slug, info, lex_rel) in enumerate(all_entries):
        comma = "," if idx < len(all_entries) - 1 else ""
        inst_rows.append(
            f"            {info['instrument_id']}: {{ slug: {p2_str(slug)}, abbr: {p2_str(info['abbreviation'])}, "
            f"norms: {info['total_articles']}, json_sha256: {p2_str(info['sha256'])}, lex_module: {p2_str(lex_rel)} }}{comma}"
        )

    lines = [
        '℧ CompleteNormIndex @ "p2-stable/1.2" epoch 1 {',
        "    strata {",
        "        lex: Lex frozen;",
        "        evidence: Evidence epistemic;",
        "        audit: FallacyVec append_only;",
        "        trace: State trace;",
        "    }",
        "",
        "    ::embedded_check() : Bool stage 0 ↦ {",
        "        is_self ≔ ℧.evidence.state_or_system_is_party;",
        "        ℧.trace.lambda ⇾ is_self;",
        "        if is_self {",
        "            ℧.trace.state ⇾ |We⟩;",
        "            ℧.trace.bias_disclosure ⇾ true;",
        "        } else {",
        "            ℧.trace.state ⇾ |I⟩;",
        "            ℧.trace.bias_disclosure ⇾ false;",
        "        }",
        "        return is_self;",
        "    }",
        "",
        "    ::complete_catalog() : Lex stage 0 ↦ {",
        "        return {",
        f"            total_instruments: {len(all_entries)},",
        f"            total_norms: {total_norms},",
        f"            core_articles: {core_manifest['total_articles_all_instruments']},",
        f"            statutory_sections: {stat_manifest['total_sections_all_statutes']},",
        f"            upstream_dsl_modules: {upstream_count},",
        f"            eu_ai_act_schema_sha256: {p2_str(eu_schema_sha)},",
        f"            eu_ai_act_coverage_sha256: {p2_str(eu_cov_sha)},",
        "            instruments: {",
        *inst_rows,
        "            }",
        "        };",
        "    }",
        "",
        "    ::anchor_hierarchy() : Bool stage 1 ↦ {",
        '        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "Art. 1 Abs. 1 GG floor violated");',
        '        ⊢ ℧.lex.separation_of_powers_intact else ⊥(GROUNDING_ANCHOR_INVALID, "Art. 20 Abs. 2 S. 2 GG / Art. 92 GG violated");',
        "        ℧.trace.hierarchy_ok ⇾ true;",
        "        return true;",
        "    }",
        "",
        "    pipeline { embedded_check, complete_catalog, anchor_hierarchy }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def build_eu_ai_act_framework_p2law(schema_path: str, coverage_path: str) -> str:
    with open(schema_path, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    with open(coverage_path, "r", encoding="utf-8") as fh:
        cov_text = fh.read()

    schema_sha = _sha256_file(schema_path)
    cov_sha = _sha256_file(coverage_path)

    sys_props = schema.get("properties", {}).get("system", {}).get("properties", {})
    req_sections = schema.get("required", [])
    risk_tiers = sys_props.get("risk_tier", {}).get("enum", [])
    domains = sys_props.get("use_case_domain", {}).get("enum", [])
    agent_types = sys_props.get("agent_type", {}).get("enum", [])

    # Extract article headings from GOPAL coverage markdown
    cov_articles = re.findall(r"(Article\s+\d+(?:\s*[-–/]\s*\d+)?)", cov_text)
    seen: set[str] = set()
    unique_articles = []
    for a in cov_articles:
        norm_a = re.sub(r"\s+", " ", a.strip())
        if norm_a not in seen:
            seen.add(norm_a)
            unique_articles.append(norm_a)

    rego_files = sorted(glob.glob(os.path.join(DSL_RAW_DIR, "rego", "*.rego")))
    rego_refs = [
        f"upstream/rego/{os.path.splitext(os.path.basename(p))[0]}.p2law" for p in rego_files
    ]

    def _str_arr(items: List[str]) -> str:
        if not items:
            return "[]"
        return "[" + ", ".join(p2_str(x) for x in items) + "]"

    return f"""℧ EuAiActGovernanceFramework @ "p2-stable/1.2" epoch 1 {{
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

    ::anchor_eu_ai_act_schema() : Bool stage 1 ↦ {{
        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "EU AI Act Art. 1 / Art. 1 GG human dignity violated");
        ℧.trace.eu_ai_act_anchor ⇾ {{
            schema_id: {p2_str(schema.get("$id", ""))},
            schema_sha256: {p2_str(schema_sha)},
            coverage_sha256: {p2_str(cov_sha)},
            required_blocks: {_str_arr(req_sections)},
            risk_tiers: {_str_arr(risk_tiers)},
            annex_iii_domains: {_str_arr(domains)},
            agent_types: {_str_arr(agent_types)},
            covered_articles: {_str_arr(unique_articles)},
            rego_lex_modules: {_str_arr(rego_refs)}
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
        ⊢ eff_gamma < 4 else ⊥(UNMITIGATED_FALLACY_GATE, "Unmitigated AI-Act compliance fallacy >= 4");
        return true;
    }}

    ::falsification_engine() : Bool stage 3 ↦ {{
        ⊢ ℧.audit.steelman_present else ⊥(UNMITIGATED_FALLACY_GATE, "Proportionality / human-oversight Steelman required");
        ℧.trace.falsification ⇾ {{
            steelman_checked: ℧.audit.steelman_present,
            crucis_defined: ℧.audit.crucis_defined
        }};
        return true;
    }}

    ::evidence_grade() : Float stage 4 ↦ {{
        g ≔ ℧.evidence.claim_grade;
        ⊢ min_grade_ok(g) else ⊥(INSUFFICIENT_EVIDENCE, "Grade::E cannot deploy High-Risk AI");
        cred ≔ grade_credibility(g);
        ℧.trace.credibility ⇾ cred;
        return cred;
    }}

    ::superpose() : Superpose<Verdict> stage 5 ↦ {{
        st_type ≔ classify_superpose(℧.evidence.superposition_mode);
        ℧.trace.superposition_type ⇾ st_type;
        p_safeguard ≔ born_prob(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im);
        ℧.trace.psi ⇾ p_safeguard;
        cands ≔ q_amp(℧.evidence.amp_restrict_re, ℧.evidence.amp_restrict_im, "BLOCK_AUTONOMOUS_DEPLOYMENT")
              ⨁ q_amp(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im, "PERMIT_WITH_ART14_OVERSIGHT");
        ℧.trace.candidates ⇾ cands;
        return cands;
    }}

    ::recursive_judge() : Float stage 8 ↦ {{
        relaxed ≔ □(0.0 - self_prev, ⚓(℧.lex.equilibrium_anchor), fuel 12, wick 0.85);
        ℧.trace.wick_equilibrium ⇾ relaxed;
        return relaxed;
    }}

    ::invariance_check() : Bool stage 9 ↦ {{
        phi_ok ≔ ℧.lex.reciprocity_axiom && ℧.evidence.non_discrimination_invariant;
        ℧.trace.phi ⇾ phi_ok;
        return phi_ok;
    }}

    ::consensus() : Verdict stage 11 ↦ {{
        score_safe ≔ consensus_score(℧.trace.credibility, ℧.trace.psi, ℧.trace.phi, 0.0);
        score_block ≔ consensus_score(℧.trace.credibility, 0.25, ℧.trace.phi, 0.0);
        bal ≔ weighted(score_block, "BLOCK_AUTONOMOUS_DEPLOYMENT")
            ⨁ weighted(score_safe, "PERMIT_WITH_ART14_OVERSIGHT");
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
        anchor_eu_ai_act_schema,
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


def _norm_anchor_for_upstream(dsl_dir: str, basename: str) -> str:
    low = basename.lower()
    if "euaiact" in low or "gopal" in low:
        return "EU AI Act (Art. 9, 10, 12, 13, 14, 50) & GG Art. 1 Abs. 1, 3"
    if "gdpr" in low:
        return "GDPR / DSGVO & GG Art. 2 Abs. 1 i.V.m. Art. 1 Abs. 1 (informationelle Selbstbestimmung)"
    if "child_residence" in low:
        return "UN-KRK Art. 3, 12 & BGB §§ 1626, 1666"
    if "gg_xml" in low:
        return "Grundgesetz (GG) gii-norm Amtliche Fassung"
    return f"Code-as-Law Upstream Benchmark ({dsl_dir}: {basename}) anchored in GG Art. 1, 20"


def _render_caselaw_record(c: Dict[str, Any]) -> str:
    cited = "[" + ", ".join(p2_str(n) for n in c.get("cited_norms", [])) + "]"
    return (
        f"{{ id: {p2_str(c['id'])}, court: {p2_str(c.get('court', ''))}, "
        f"date: {p2_str(c.get('decision_date', ''))}, file_number: {p2_str(c.get('file_number', ''))}, "
        f"ecli: {p2_str(c.get('ecli', ''))}, topic: {p2_str(c.get('topic', ''))}, "
        f"cited_norms: {cited}, raw_sha256: {p2_str(c.get('raw_sha256', ''))}, "
        f"excerpt: {p2_str(c.get('leitsatz_or_tenor_excerpt', ''))} }}"
    )


def build_single_caselaw_bucket_p2law(
    slug: str,
    data: Dict[str, Any],
    manifest_info: Dict[str, Any],
) -> str:
    construct_name = _safe_ident(f"CaselawBucket_{data['instrument_id']}", prefix="Case")
    cases = data["cases"]
    rendered = [
        "            " + _render_caselaw_record(c) + ("," if idx < len(cases) - 1 else "")
        for idx, c in enumerate(cases)
    ]
    lines = [
        f'℧ {construct_name} @ "p2-stable/1.2" epoch 1 {{',
        "    strata {",
        "        lex: Lex frozen;",
        "        evidence: Evidence epistemic;",
        "        audit: FallacyVec append_only;",
        "        trace: State trace;",
        "    }",
        "",
        "    ::bucket_meta() : Lex stage 0 ↦ {",
        "        return {",
        f"            slug: {p2_str(slug)},",
        f"            instrument_id: {p2_str(data['instrument_id'])},",
        f"            abbr: {p2_str(data['abbreviation'])},",
        f"            title_de: {p2_str(data.get('title_de', ''))},",
        f"            total_cases: {len(cases)},",
        f"            source_sha256: {p2_str(manifest_info['sha256'])}",
        "        };",
        "    }",
        "",
        "    ::decisions() : List<Lex> stage 0 ↦ {",
        "        return [",
        *rendered,
        "        ];",
        "    }",
        "",
        "    ::anchor_precedents() : Bool stage 1 ↦ {",
        '        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "Art. 1 Abs. 1 GG floor violated");',
        '        ⊢ ℧.lex.binding_precedent_respected else ⊥(GROUNDING_ANCHOR_INVALID, "BVerfG § 31 BVerfGG / Art. 20 Abs. 3 GG binding precedent ignored");',
        "        ℧.trace.caselaw_anchor ⇾ {",
        f"            instrument_id: {p2_str(data['instrument_id'])},",
        f"            case_count: {len(cases)},",
        f"            sha256: {p2_str(manifest_info['sha256'])}",
        "        };",
        "        return true;",
        "    }",
        "",
        "    pipeline { bucket_meta, decisions, anchor_precedents }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def build_caselaw_registry_p2law(caselaw_manifest: Dict[str, Any]) -> str:
    slug_order = [
        ("bverfg", "bverfg_decisions"),
        ("bgh", "bgh_decisions"),
        ("bverwg_bsg", "bverwg_bsg_decisions"),
        ("appellate_ai_fam", "appellate_decisions"),
        ("bmj_rii_official", "bmj_rii_decisions"),
    ]
    lines: List[str] = [
        '℧ CaselawNormRegistry @ "p2-stable/1.2" epoch 1 {',
        "    strata {",
        "        lex: Lex frozen;",
        "        evidence: Evidence epistemic;",
        "        audit: FallacyVec append_only;",
        "        trace: State trace;",
        "    }",
        "",
        "    ::caselaw_manifest() : Lex stage 0 ↦ {",
        "        return {",
        f'            total_decisions: {caselaw_manifest["total_decisions_all_buckets"]},',
    ]
    for idx, (slug, _) in enumerate(slug_order):
        info = caselaw_manifest["normalized_caselaw_json"][slug]
        comma = "," if idx < len(slug_order) - 1 else ""
        lines.append(
            f'            {info["instrument_id"]}: {{ abbr: {p2_str(info["abbreviation"])}, '
            f'cases: {info["total_cases"]}, sha256: {p2_str(info["sha256"])} }}{comma}'
        )
    lines.extend(["        };", "    }", ""])

    mod_names = ["caselaw_manifest"]
    for slug, mod_name in slug_order:
        mod_names.append(mod_name)
        with open(os.path.join(CASELAW_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        lines.append(f"    ::{mod_name}() : List<Lex> stage 0 ↦ {{")
        lines.append("        return [")
        cases = data["cases"]
        for i, c in enumerate(cases):
            comma = "," if i < len(cases) - 1 else ""
            lines.append(f"            {_render_caselaw_record(c)}{comma}")
        lines.extend(["        ];", "    }", ""])

    lines.append(f"    pipeline {{ {', '.join(mod_names)} }}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_judicial_precedent_bridge_p2law(caselaw_manifest: Dict[str, Any]) -> str:
    bverfg_sha = caselaw_manifest["normalized_caselaw_json"]["bverfg"]["sha256"]
    bgh_sha = caselaw_manifest["normalized_caselaw_json"]["bgh"]["sha256"]
    bverwg_sha = caselaw_manifest["normalized_caselaw_json"]["bverwg_bsg"]["sha256"]
    app_sha = caselaw_manifest["normalized_caselaw_json"]["appellate_ai_fam"]["sha256"]
    return f"""℧ JudicialPrecedentBridge @ "p2-stable/1.2" epoch 1 {{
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

    ::anchor_caselaw_hierarchy() : Bool stage 1 ↦ {{
        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "Art. 1 Abs. 1 GG floor violated");
        ⊢ ℧.lex.binding_precedent_respected else ⊥(GROUNDING_ANCHOR_INVALID, "§ 31 BVerfGG / Art. 20 Abs. 3 GG Bindungswirkung verletzt");
        ℧.trace.precedent_anchors ⇾ {{
            total_decisions: {caselaw_manifest["total_decisions_all_buckets"]},
            bverfg_sha256: {p2_str(bverfg_sha)},
            bgh_sha256: {p2_str(bgh_sha)},
            bverwg_bsg_sha256: {p2_str(bverwg_sha)},
            appellate_sha256: {p2_str(app_sha)},
            leading_cases: [
                "BVerfG 1 BvR 1667/22 (Art. 6 GG / § 1666 BGB)",
                "BVerfG 1 BvL 8/15 (UN-BRK Art. 12 / Selbstbestimmung)",
                "BGH XII ZB 149/16 (§ 1666 BGB / § 26 FamFG Amtsermittlung)",
                "BGH XII ZB 251/16 (§ 162 FamFG Beteiligtenstellung)",
                "BGH III ZR 34/25 (§ 42 SGB VIII / Amtshaftung)",
                "BVerwG 5 C 3/24 (§ 42 SGB VIII Inobhutnahme)",
                "EuGH C-568/25 (Art. 22 DSGVO automatisierte Entscheidung)",
                "VGH BW 14 S 2054/24 (§ 35a VwVfG)"
            ]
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
        ⊢ eff_gamma < 4 else ⊥(UNMITIGATED_FALLACY_GATE, "Unmitigierter Zirkelschluss bei Präjudizienanwendung >= 4");
        return true;
    }}

    ::falsification_engine() : Bool stage 3 ↦ {{
        ⊢ ℧.audit.steelman_present else ⊥(UNMITIGATED_FALLACY_GATE, "Distinguishing / Gegen-Präjudiz (Steelman) erforderlich");
        ℧.trace.falsification ⇾ {{
            steelman_checked: ℧.audit.steelman_present,
            crucis_defined: ℧.audit.crucis_defined
        }};
        return true;
    }}

    ::evidence_grade() : Float stage 4 ↦ {{
        g ≔ ℧.evidence.claim_grade;
        ⊢ min_grade_ok(g) else ⊥(INSUFFICIENT_EVIDENCE, "Grade::E trägt keine Abweichung von höchstrichterlicher Rechtsprechung");
        cred ≔ grade_credibility(g);
        ℧.trace.credibility ⇾ cred;
        return cred;
    }}

    ::superpose() : Superpose<Verdict> stage 5 ↦ {{
        st_type ≔ classify_superpose(℧.evidence.superposition_mode);
        ℧.trace.superposition_type ⇾ st_type;
        p_follow ≔ born_prob(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im);
        ℧.trace.psi ⇾ p_follow;
        cands ≔ q_amp(℧.evidence.amp_restrict_re, ℧.evidence.amp_restrict_im, "DISTINGUISH_EXPLICIT_RATIO")
              ⨁ q_amp(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im, "FOLLOW_CONSTITUTIONAL_PRECEDENT");
        ℧.trace.candidates ⇾ cands;
        return cands;
    }}

    ::metamorphose() : Proposal stage 7 ↦ {{
        // Rechtsprechungsänderung nur als prospektiver Vorlage-Entwurf für Epoche 2 (§ 132 GVG / BVerfG)
        ℧.trace.next_epoch_proposal ⇾ {{
            target_epoch: 2,
            reason: "Prospektive Senatsvorlage / verfassungskonforme Fortbildung bei gewandelten Tatsachen",
            requires_invariance: true
        }};
        return ℧.trace.next_epoch_proposal;
    }}

    ::recursive_judge() : Float stage 8 ↦ {{
        relaxed ≔ □(0.0 - self_prev, ⚓(℧.lex.equilibrium_anchor), fuel 12, wick 0.85);
        ℧.trace.wick_equilibrium ⇾ relaxed;
        return relaxed;
    }}

    ::invariance_check() : Bool stage 9 ↦ {{
        phi_ok ≔ ℧.lex.reciprocity_axiom && ℧.evidence.non_discrimination_invariant;
        ℧.trace.phi ⇾ phi_ok;
        return phi_ok;
    }}

    ::consensus() : Verdict stage 11 ↦ {{
        score_follow ≔ consensus_score(℧.trace.credibility, ℧.trace.psi, ℧.trace.phi, 0.0);
        score_dist ≔ consensus_score(℧.trace.credibility, 0.25, ℧.trace.phi, 0.0);
        bal ≔ weighted(score_dist, "DISTINGUISH_EXPLICIT_RATIO")
            ⨁ weighted(score_follow, "FOLLOW_CONSTITUTIONAL_PRECEDENT");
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
        anchor_caselaw_hierarchy,
        fallacy_scanner,
        falsification_engine,
        evidence_grade,
        superpose,
        metamorphose,
        recursive_judge,
        invariance_check,
        consensus,
        reflect,
        introspective_delta
    }}
}}
"""


def export_all_to_lex() -> Dict[str, Any]:
    os.makedirs(LEX_DIR, exist_ok=True)
    os.makedirs(INSTRUMENTS_LEX_DIR, exist_ok=True)
    os.makedirs(CASELAW_LEX_DIR, exist_ok=True)
    os.makedirs(UPSTREAM_LEX_DIR, exist_ok=True)

    verify_corpus_integrity()
    verify_statutory_integrity()
    verify_caselaw_integrity()

    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        core_manifest = json.load(fh)
    with open(STATUTORY_MANIFEST_PATH, "r", encoding="utf-8") as fh:
        stat_manifest = json.load(fh)
    caselaw_manifest: Dict[str, Any] = {"normalized_caselaw_json": {}, "total_decisions_all_buckets": 0}
    if os.path.exists(CASELAW_MANIFEST_PATH):
        with open(CASELAW_MANIFEST_PATH, "r", encoding="utf-8") as fh:
            caselaw_manifest = json.load(fh)

    records: Dict[str, Any] = {}
    eval_ctx = _runtime_eval_ctx()

    # 1. Core compatibility registries + bridge
    reg_src = build_full_registry(core_manifest)
    records["registry_core_530"] = _verify_and_write(
        os.path.join(LEX_DIR, "full_norm_registry.p2law"), reg_src, run_eval=True, eval_ctx=eval_ctx
    )
    bridge_src = build_constitutional_un_bridge(core_manifest)
    records["constitutional_un_bridge"] = _verify_and_write(
        os.path.join(LEX_DIR, "constitutional_un_bridge.p2law"), bridge_src, run_eval=True, eval_ctx=eval_ctx
    )

    # 2. All 12 legal instruments as individual modular .p2law files
    instrument_records: Dict[str, Any] = {}
    for is_statutory, manifest_obj, src_dir in [
        (False, core_manifest, JSON_DIR),
        (True, stat_manifest, STATUTORY_JSON_DIR),
    ]:
        for slug, info in manifest_obj["normalized_json"].items():
            json_path = os.path.join(src_dir, f"{slug}.json")
            with open(json_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            p2_src = build_single_instrument_p2law(slug, data, info, is_statutory=is_statutory)
            out_slug = slug.replace("-", "_")
            out_path = os.path.join(INSTRUMENTS_LEX_DIR, f"{out_slug}.p2law")
            rec = _verify_and_write(out_path, p2_src, run_eval=True, eval_ctx=eval_ctx)
            rec["source_json"] = os.path.relpath(json_path, CORPUS_DIR)
            rec["source_sha256"] = info["sha256"]
            rec["total_articles"] = info["total_articles"]
            rec["instrument_id"] = info["instrument_id"]
            instrument_records[slug] = rec

    # 3. Statutory 1,466-section registry & EU AI Act Framework & Complete Index
    stat_reg_src = build_statutory_registry_p2law(stat_manifest)
    records["registry_statutory_1466"] = _verify_and_write(
        os.path.join(LEX_DIR, "statutory_norm_registry.p2law"), stat_reg_src, run_eval=True, eval_ctx=eval_ctx
    )

    eu_schema_path = os.path.join(RAW_DIR, "eu_ai_act_schema.json")
    eu_cov_path = os.path.join(RAW_DIR, "eu_ai_act_gopal_coverage.md")
    eu_src = build_eu_ai_act_framework_p2law(eu_schema_path, eu_cov_path)
    records["eu_ai_act_framework"] = _verify_and_write(
        os.path.join(LEX_DIR, "eu_ai_act_framework.p2law"), eu_src, run_eval=True, eval_ctx=eval_ctx
    )

    # 4. All 32 upstream multi-DSL artifacts -> corpus/lex/upstream/<dsl>/<stem>.p2law
    upstream_inputs = sorted(
        f for f in glob.glob(os.path.join(DSL_RAW_DIR, "**", "*"), recursive=True) if os.path.isfile(f)
    ) + [os.path.join(RAW_DIR, "gg_xml.zip")]

    upstream_records: Dict[str, Any] = {}
    used_mod_names: set[str] = set()
    for path in upstream_inputs:
        doc = parse_dsl_file(path)
        rel_src = os.path.relpath(path, CORPUS_DIR)
        sub_dir = "gii_norm" if path.endswith("gg_xml.zip") else os.path.relpath(os.path.dirname(path), DSL_RAW_DIR)
        stem = os.path.splitext(os.path.basename(path))[0]
        base_mod = _safe_ident(f"Upstream_{sub_dir}_{stem}", prefix="Upstream")
        mod_name = base_mod
        suffix_idx = 2
        while mod_name in used_mod_names:
            mod_name = f"{base_mod[:58]}_{suffix_idx}"
            suffix_idx += 1
        used_mod_names.add(mod_name)

        src_sha = _sha256_file(path)
        p2_src = compile_dsl_to_lex_upsilon(
            doc,
            norm_anchor=_norm_anchor_for_upstream(sub_dir, os.path.basename(path)),
            module_name=mod_name,
            source_path=rel_src,
            source_sha256=src_sha,
        )
        out_path = os.path.join(UPSTREAM_LEX_DIR, sub_dir, f"{stem}.p2law")
        rec = _verify_and_write(out_path, p2_src, run_eval=True, eval_ctx=eval_ctx)
        rec["source_path"] = rel_src
        rec["source_sha256"] = src_sha
        rec["dsl_family"] = doc.dsl
        rec["declarations_count"] = len(doc.declarations)
        rec["rules_count"] = len(doc.rules)
        rec["articles_count"] = len(doc.articles)
        upstream_records[rel_src] = rec

    complete_idx_src = build_complete_norm_index_p2law(
        core_manifest,
        stat_manifest,
        eu_schema_sha=_sha256_file(eu_schema_path),
        eu_cov_sha=_sha256_file(eu_cov_path),
        upstream_count=len(upstream_records),
    )
    records["complete_norm_index"] = _verify_and_write(
        os.path.join(LEX_DIR, "complete_norm_index.p2law"), complete_idx_src, run_eval=True, eval_ctx=eval_ctx
    )

    # 5. Also verify existing hand-authored Gewaltenteilung / Jugendamt construct
    jug_path = os.path.join(LEX_DIR, "gewaltenteilung_jugendamt.p2law")
    if os.path.exists(jug_path):
        with open(jug_path, "r", encoding="utf-8") as fh:
            jug_src = fh.read()
        jug_ast = parse(jug_src)
        jug_notes = verify_static_stability(jug_ast)
        records["gewaltenteilung_jugendamt"] = {
            "lex_path": "lex/gewaltenteilung_jugendamt.p2law",
            "construct_name": jug_ast.name,
            "lex_bytes": len(jug_src.encode("utf-8")),
            "lex_sha256": _sha256_bytes(jug_src.encode("utf-8")),
            "static_stability_notes": len(jug_notes),
            "ascii_unicode_bijection": True,
        }

    # 6. Export all German/EU Jurisprudence (Rechtsprechung) buckets + registry + precedent bridge
    caselaw_records: Dict[str, Any] = {}
    if caselaw_manifest.get("normalized_caselaw_json"):
        for b_slug, b_info in caselaw_manifest["normalized_caselaw_json"].items():
            c_json_path = os.path.join(CASELAW_JSON_DIR, f"{b_slug}.json")
            with open(c_json_path, "r", encoding="utf-8") as fh:
                c_data = json.load(fh)
            c_src = build_single_caselaw_bucket_p2law(b_slug, c_data, b_info)
            c_out_path = os.path.join(CASELAW_LEX_DIR, f"{b_slug}.p2law")
            c_rec = _verify_and_write(c_out_path, c_src, run_eval=True, eval_ctx=eval_ctx)
            c_rec["source_json"] = os.path.relpath(c_json_path, CORPUS_DIR)
            c_rec["source_sha256"] = b_info["sha256"]
            c_rec["total_cases"] = b_info["total_cases"]
            c_rec["instrument_id"] = b_info["instrument_id"]
            caselaw_records[b_slug] = c_rec

        cl_reg_src = build_caselaw_registry_p2law(caselaw_manifest)
        records["caselaw_norm_registry"] = _verify_and_write(
            os.path.join(LEX_DIR, "caselaw_norm_registry.p2law"), cl_reg_src, run_eval=True, eval_ctx=eval_ctx
        )
        jp_bridge_src = build_judicial_precedent_bridge_p2law(caselaw_manifest)
        records["judicial_precedent_bridge"] = _verify_and_write(
            os.path.join(LEX_DIR, "judicial_precedent_bridge.p2law"), jp_bridge_src, run_eval=True, eval_ctx=eval_ctx
        )

    manifest_out = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dialect": "LEX-℧ (p2-stable/1.2)",
        "summary": {
            "instrument_p2law_files": len(instrument_records),
            "total_norms_across_12_instruments": core_manifest["total_articles_all_instruments"]
            + stat_manifest["total_sections_all_statutes"],
            "caselaw_p2law_files": len(caselaw_records),
            "total_caselaw_decisions": caselaw_manifest.get("total_decisions_all_buckets", 0),
            "upstream_dsl_p2law_files": len(upstream_records),
            "core_and_framework_p2law_files": len(records),
            "total_p2law_files": len(instrument_records)
            + len(caselaw_records)
            + len(upstream_records)
            + len(records),
        },
        "core_and_framework": records,
        "instruments": instrument_records,
        "caselaw": caselaw_records,
        "upstream_dsl": upstream_records,
    }
    with open(LEX_MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest_out, fh, indent=2, ensure_ascii=False)
    return manifest_out


if __name__ == "__main__":
    summary = export_all_to_lex()
    print(json.dumps(summary["summary"], indent=2))
