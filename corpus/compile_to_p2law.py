"""
Compile the normalized JSON legal corpus (GG, UN-BRK, UN-KRK, AEMR,
UN-Charta, IPbpR, IPwskR) into verified LEX-℧ (p2-stable) artifacts:
1. corpus/lex/full_norm_registry.p2law (all 530 articles as frozen LEX-℧ records)
2. corpus/lex/constitutional_un_bridge.p2law (executable governance & norm-hierarchy bridge)
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CORPUS_DIR)
sys.path.insert(0, ROOT_DIR)

from corpus.loader import JSON_DIR, MANIFEST_PATH, verify_corpus_integrity
from lex_upsilon import parse, verify_static_stability


LEX_DIR = os.path.join(CORPUS_DIR, "lex")


def p2_str(s: str) -> str:
    """Escape string for LEX-℧ string literal."""
    cleaned = s.replace("\r\n", "\n").replace("\r", "\n").replace("\b", " ").replace("\f", " ")
    escaped = (
        cleaned.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def render_article_record(art: Dict[str, Any], slug: str) -> str:
    art_id = p2_str(art["id"])
    label = p2_str(art["label"])
    if slug == "gg":
        title = p2_str(art.get("title", ""))
        text = p2_str(art.get("text", ""))
        sec = p2_str(art.get("section") or "")
        return f"{{ id: {art_id}, label: {label}, section: {sec}, title: {title}, text: {text} }}"
    if slug == "udhr":
        title_de = p2_str(art.get("title_de", ""))
        title_en = p2_str(art.get("title_en", ""))
        text_de = p2_str(art.get("content_de", ""))
        text_en = p2_str(art.get("content_en", ""))
        return (
            f"{{ id: {art_id}, label: {label}, title_de: {title_de}, "
            f"title_en: {title_en}, text_de: {text_de}, text_en: {text_en} }}"
        )
    title_en = p2_str(art.get("title_en", ""))
    text_en = p2_str(art.get("content_en", ""))
    return f"{{ id: {art_id}, label: {label}, title_en: {title_en}, text_en: {text_en} }}"


def build_full_registry(manifest: Dict[str, Any]) -> str:
    slug_order = [
        ("gg", "gg_articles"),
        ("crpd", "un_brk_articles"),
        ("crc", "un_krk_articles"),
        ("udhr", "aemr_articles"),
        ("un-charter", "un_charter_articles"),
        ("iccpr", "ipbpr_articles"),
        ("icescr", "ipwskr_articles"),
    ]

    lines: List[str] = [
        '℧ FullNormRegistry @ "p2-stable/1.2" epoch 1 {',
        "    strata {",
        "        lex: Lex frozen;",
        "        evidence: Evidence epistemic;",
        "        audit: FallacyVec append_only;",
        "        trace: State trace;",
        "    }",
        "",
        "    ::registry_manifest() : Lex stage 0 ↦ {",
        "        return {",
        f'            total_articles: {manifest["total_articles_all_instruments"]},',
    ]
    for idx, (slug, _) in enumerate(slug_order):
        info = manifest["normalized_json"][slug]
        comma = "," if idx < len(slug_order) - 1 else ""
        lines.append(
            f'            {info["instrument_id"]}: {{ abbr: {p2_str(info["abbreviation"])}, '
            f'articles: {info["total_articles"]}, sha256: {p2_str(info["sha256"])} }}{comma}'
        )
    lines.extend(["        };", "    }", ""])

    mod_names = ["registry_manifest"]
    for slug, mod_name in slug_order:
        mod_names.append(mod_name)
        with open(os.path.join(JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        lines.append(f"    ::{mod_name}() : List<Lex> stage 0 ↦ {{")
        lines.append("        return [")
        arts = data["articles"]
        for i, art in enumerate(arts):
            comma = "," if i < len(arts) - 1 else ""
            lines.append(f"            {render_article_record(art, slug)}{comma}")
        lines.extend(["        ];", "    }", ""])

    lines.append(f"    pipeline {{ {', '.join(mod_names)} }}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_constitutional_un_bridge(manifest: Dict[str, Any]) -> str:
    return f"""℧ ConstitutionalAndUNBridge @ "p2-stable/1.2" epoch 1 {{
    strata {{
        lex: Lex frozen;
        evidence: Evidence epistemic;
        audit: FallacyVec append_only;
        trace: State trace;
    }}

    ::embedded_check() : Bool stage 0 ↦ {{
        // Prüft Selbstbetroffenheit staatlicher / algorithmischer Gewalt (Art. 1 Abs. 3 GG)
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

    ::anchor_norm_corpus() : Bool stage 1 ↦ {{
        // Verankert die 7 ratifizierten/etablierten Normkorpora als unveränderliche Epochenbasis
        ⊢ ℧.lex.dignity_inviolable else ⊥(GROUNDING_ANCHOR_INVALID, "Art. 1 Abs. 1 GG must hold");
        ℧.trace.norm_anchors ⇾ {{
            gg_sha256: {p2_str(manifest["normalized_json"]["gg"]["sha256"])},
            crpd_sha256: {p2_str(manifest["normalized_json"]["crpd"]["sha256"])},
            crc_sha256: {p2_str(manifest["normalized_json"]["crc"]["sha256"])},
            udhr_sha256: {p2_str(manifest["normalized_json"]["udhr"]["sha256"])},
            un_charter_sha256: {p2_str(manifest["normalized_json"]["un-charter"]["sha256"])},
            iccpr_sha256: {p2_str(manifest["normalized_json"]["iccpr"]["sha256"])},
            icescr_sha256: {p2_str(manifest["normalized_json"]["icescr"]["sha256"])},
            key_articles: [
                "GG_Art_1", "GG_Art_2", "GG_Art_3", "GG_Art_20", "GG_Art_25", "GG_Art_59",
                "CRPD_Art_1", "CRPD_Art_3", "CRPD_Art_5", "CRPD_Art_12", "CRPD_Art_19", "CRPD_Art_24",
                "CRC_Art_3", "CRC_Art_12",
                "UDHR_Art_1", "UDHR_Art_2", "UDHR_Art_3",
                "UN_CHARTER_Art_1", "UN_CHARTER_Art_2",
                "ICCPR_Art_2", "ICCPR_Art_14", "ICCPR_Art_26",
                "ICESCR_Art_2", "ICESCR_Art_11", "ICESCR_Art_13"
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
        ⊢ eff_gamma < 4 else ⊥(UNMITIGATED_FALLACY_GATE, "Unmitigierter Fehlschluss >= 4 blockiert Entscheidung");
        return true;
    }}

    ::falsification_engine() : Bool stage 3 ↦ {{
        ⊢ ℧.audit.steelman_present else ⊥(UNMITIGATED_FALLACY_GATE, "Gegenmodell (Steelman) erforderlich");
        ℧.trace.falsification ⇾ {{
            steelman_checked: ℧.audit.steelman_present,
            crucis_defined: ℧.audit.crucis_defined
        }};
        return true;
    }}

    ::evidence_grade() : Float stage 4 ↦ {{
        g ≔ ℧.evidence.claim_grade;
        ⊢ min_grade_ok(g) else ⊥(INSUFFICIENT_EVIDENCE, "Grade::E trägt keinen Grundrechtseingriff");
        cred ≔ grade_credibility(g);
        ℧.trace.credibility ⇾ cred;
        return cred;
    }}

    ::superpose() : Superpose<Verdict> stage 5 ↦ {{
        // Quantum Cognition Prinzipienabwägung: GG Art. 1/3 + UN-BRK Art. 5/12 + UN-KRK Art. 3
        st_type ≔ classify_superpose(℧.evidence.superposition_mode);
        ℧.trace.superposition_type ⇾ st_type;
        p_accommodate ≔ born_prob(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im);
        ℧.trace.psi ⇾ p_accommodate;
        cands ≔ q_amp(℧.evidence.amp_restrict_re, ℧.evidence.amp_restrict_im, "RESTRICT_PROPORTIONAL")
              ⨁ q_amp(℧.evidence.amp_accommodate_re, ℧.evidence.amp_accommodate_im, "OBLIGE_ACCOMMODATION_AND_SAFEGUARD");
        ℧.trace.candidates ⇾ cands;
        return cands;
    }}

    ::metamorphose() : Proposal stage 7 ↦ {{
        // Nicht-Rückwirkung: GG/UN-Konventionen bleiben frozen; Reform nur als Entwurf für Epoche 2
        ℧.trace.next_epoch_proposal ⇾ {{
            target_epoch: 2,
            reason: "Check statutory alignment with CRPD Art. 12 supported decision-making",
            requires_invariance: true
        }};
        return ℧.trace.next_epoch_proposal;
    }}

    ::recursive_judge() : Float stage 8 ↦ {{
        // Wick-gedämpfte Reziprozitäts- und Normenhierarchieprüfung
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
        score_acc ≔ consensus_score(℧.trace.credibility, ℧.trace.psi, ℧.trace.phi, 0.0);
        score_res ≔ consensus_score(℧.trace.credibility, 0.25, ℧.trace.phi, 0.0);
        bal ≔ weighted(score_res, "RESTRICT_PROPORTIONAL")
            ⨁ weighted(score_acc, "OBLIGE_ACCOMMODATION_AND_SAFEGUARD");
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
        anchor_norm_corpus,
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


def main() -> None:
    os.makedirs(LEX_DIR, exist_ok=True)
    verify_corpus_integrity()
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    reg_src = build_full_registry(manifest)
    reg_path = os.path.join(LEX_DIR, "full_norm_registry.p2law")
    with open(reg_path, "w", encoding="utf-8") as fh:
        fh.write(reg_src)

    bridge_src = build_constitutional_un_bridge(manifest)
    bridge_path = os.path.join(LEX_DIR, "constitutional_un_bridge.p2law")
    with open(bridge_path, "w", encoding="utf-8") as fh:
        fh.write(bridge_src)

    # Parse & statically verify both generated .p2law files immediately
    reg_ast = parse(reg_src)
    reg_notes = verify_static_stability(reg_ast)
    bridge_ast = parse(bridge_src)
    bridge_notes = verify_static_stability(bridge_ast)

    print("Compiled & statically verified:")
    print(f"  {reg_path} ({len(reg_src)} chars) -> {reg_notes}")
    print(f"  {bridge_path} ({len(bridge_src)} chars) -> {bridge_notes}")


if __name__ == "__main__":
    main()
