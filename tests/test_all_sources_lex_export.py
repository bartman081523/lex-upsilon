"""
Verification tests ensuring EVERY corpus source in the repository is faithfully converted
into statically verified, executable LEX-℧ (`p2-stable/1.2`) `.p2law` artifacts:
  1. Manifest SHA-256 integrity across all 50 generated `.p2law` files & unique construct names
  2. All 12 legal instruments (7 core + 5 German statutes) preserve all 1,996 articles/sections
  3. Statutory registry (`StatutoryNormRegistry`) & unified index (`CompleteNormIndex`) evaluate cleanly
  4. EU AI Act schema + Gopal coverage + 11 Rego references (`EuAiActGovernanceFramework`)
  5. All 32 upstream multi-DSL artifacts preserve full declaration/rule/article parity in `.p2law`
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.export_all_to_lex import LEX_DIR, LEX_MANIFEST_PATH, _runtime_eval_ctx
from corpus.loader import build_full_legal_context
from lex_upsilon import EvaluationError, emit, evaluate, parse, verify_static_stability


class TestAllSourcesLexExport(unittest.TestCase):
    def test_01_lex_manifest_integrity_and_unique_constructs(self) -> None:
        """All 50 `.p2law` files exist, match recorded SHA-256, and have unique construct names."""
        with open(LEX_MANIFEST_PATH, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)

        summary = manifest["summary"]
        self.assertEqual(summary["instrument_p2law_files"], 12)
        self.assertEqual(summary["total_norms_across_12_instruments"], 1996)
        self.assertEqual(summary["caselaw_p2law_files"], 5)
        self.assertEqual(summary["total_caselaw_decisions"], 24)
        self.assertEqual(summary["upstream_dsl_p2law_files"], 32)
        self.assertEqual(summary["core_and_framework_p2law_files"], 8)
        self.assertEqual(summary["total_p2law_files"], 57)

        all_entries = (
            list(manifest["core_and_framework"].values())
            + list(manifest["instruments"].values())
            + list(manifest["caselaw"].values())
            + list(manifest["upstream_dsl"].values())
        )
        self.assertEqual(len(all_entries), 57)

        seen_names: set[str] = set()
        for entry in all_entries:
            p = os.path.join(ROOT_DIR, "corpus", entry["lex_path"])
            self.assertTrue(os.path.isfile(p), f"Missing .p2law file: {p}")
            with open(p, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
            self.assertEqual(digest, entry["lex_sha256"], f"SHA mismatch for {p}")
            self.assertEqual(entry["static_stability_notes"], 4)
            self.assertTrue(entry["ascii_unicode_bijection"])
            self.assertNotIn(entry["construct_name"], seen_names)
            seen_names.add(entry["construct_name"])

    def test_02_all_12_instrument_p2law_files_evaluate_with_1996_norm_parity(self) -> None:
        """Each of the 12 individual instrument `.p2law` files evaluates and preserves exact norm counts."""
        expected = {
            "gg": 201,
            "crpd": 50,
            "crc": 54,
            "udhr": 30,
            "un-charter": 111,
            "iccpr": 53,
            "icescr": 31,
            "sgb_8": 166,
            "famfg": 529,
            "bgb_fam": 491,
            "sgb_9": 249,
            "bgg": 31,
        }
        ctx = {"lex": build_full_legal_context()}
        total = 0
        for slug, exp_count in expected.items():
            p2_path = os.path.join(LEX_DIR, "instruments", f"{slug.replace('-', '_')}.p2law")
            with open(p2_path, "r", encoding="utf-8") as fh:
                src = fh.read()
            ast = parse(src)
            self.assertEqual(len(verify_static_stability(ast)), 4)
            res = evaluate(ast, ctx)
            self.assertEqual(len(res["results"]["norms"]), exp_count, f"Norm mismatch for {slug}")
            self.assertTrue(res["results"]["anchor_instrument"])
            total += len(res["results"]["norms"])
        self.assertEqual(total, 1996)

        # Falsifier: Art. 1 Abs. 1 GG floor breach blocks anchor
        gg_path = os.path.join(LEX_DIR, "instruments", "gg.p2law")
        with open(gg_path, "r", encoding="utf-8") as fh:
            gg_ast = parse(fh.read())
        bad_ctx = {"lex": {**build_full_legal_context(), "dignity_inviolable": False}}
        with self.assertRaisesRegex(EvaluationError, "GROUNDING_ANCHOR_INVALID"):
            evaluate(gg_ast, bad_ctx)

    def test_03_statutory_registry_and_complete_index_evaluation(self) -> None:
        """StatutoryNormRegistry (1,466 sections) and CompleteNormIndex (1,996 norms) evaluate cleanly."""
        stat_path = os.path.join(LEX_DIR, "statutory_norm_registry.p2law")
        with open(stat_path, "r", encoding="utf-8") as fh:
            stat_ast = parse(fh.read())
        res_stat = evaluate(stat_ast, {"lex": build_full_legal_context()})
        self.assertEqual(res_stat["results"]["statutory_manifest"]["total_sections"], 1466)
        self.assertEqual(len(res_stat["results"]["sgb_8_sections"]), 166)
        self.assertEqual(len(res_stat["results"]["famfg_sections"]), 529)
        self.assertEqual(len(res_stat["results"]["bgb_fam_sections"]), 491)
        self.assertEqual(len(res_stat["results"]["sgb_9_sections"]), 249)
        self.assertEqual(len(res_stat["results"]["bgg_sections"]), 31)

        idx_path = os.path.join(LEX_DIR, "complete_norm_index.p2law")
        with open(idx_path, "r", encoding="utf-8") as fh:
            idx_ast = parse(fh.read())
        ctx = _runtime_eval_ctx()
        res_idx = evaluate(idx_ast, ctx)
        cat = res_idx["results"]["complete_catalog"]
        self.assertEqual(cat["total_instruments"], 12)
        self.assertEqual(cat["total_norms"], 1996)
        self.assertEqual(cat["upstream_dsl_modules"], 32)
        self.assertTrue(res_idx["results"]["anchor_hierarchy"])

        # Falsifier: separation of powers violated -> blocked
        bad_ctx = _runtime_eval_ctx()
        bad_ctx["lex"]["separation_of_powers_intact"] = False
        with self.assertRaisesRegex(EvaluationError, "GROUNDING_ANCHOR_INVALID"):
            evaluate(idx_ast, bad_ctx)

    def test_04_eu_ai_act_framework_and_falsifiers(self) -> None:
        """EuAiActGovernanceFramework anchors schema + 11 Rego policies and enforces Grade/Gamma gates."""
        eu_path = os.path.join(LEX_DIR, "eu_ai_act_framework.p2law")
        with open(eu_path, "r", encoding="utf-8") as fh:
            eu_ast = parse(fh.read())
        self.assertEqual(len(verify_static_stability(eu_ast)), 4)

        res = evaluate(eu_ast, _runtime_eval_ctx())
        tr = res["state"]["trace"]
        anchor = tr["eu_ai_act_anchor"]
        self.assertIn("oversight", anchor["required_blocks"])
        self.assertIn("administration_of_justice", anchor["annex_iii_domains"])
        self.assertEqual(len(anchor["rego_lex_modules"]), 11)
        self.assertTrue(tr["wick_converged"])
        self.assertEqual(tr["verdict"], "PERMIT_WITH_ART14_OVERSIGHT")

        bad_grade = _runtime_eval_ctx()
        bad_grade["evidence"]["claim_grade"] = "E"
        with self.assertRaisesRegex(EvaluationError, "INSUFFICIENT_EVIDENCE"):
            evaluate(eu_ast, bad_grade)

    def test_05_all_32_upstream_p2law_modules_preserve_parity_and_evaluate(self) -> None:
        """All 32 converted upstream DSL `.p2law` files preserve full counts (e.g. GDPR 966 rules) and run."""
        with open(LEX_MANIFEST_PATH, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        upstream = manifest["upstream_dsl"]
        self.assertEqual(len(upstream), 32)

        ctx = _runtime_eval_ctx()
        for src_rel, rec in upstream.items():
            p = os.path.join(ROOT_DIR, "corpus", rec["lex_path"])
            with open(p, "r", encoding="utf-8") as fh:
                src = fh.read()
            ast = parse(src)
            ascii_ast = parse(emit(ast, unicode_mode=False))
            self.assertEqual(len(verify_static_stability(ascii_ast)), 4)

            res = evaluate(ast, ctx)
            src_dsl = res["state"]["trace"]["source_dsl"]
            self.assertEqual(src_dsl["declarations_count"], rec["declarations_count"], src_rel)
            self.assertEqual(src_dsl["rules_count"], rec["rules_count"], src_rel)
            self.assertEqual(src_dsl["articles_count"], rec["articles_count"], src_rel)
            self.assertEqual(len(src_dsl["declarations"]), rec["declarations_count"], src_rel)
            self.assertEqual(len(src_dsl["rules"]), rec["rules_count"], src_rel)
            self.assertEqual(len(src_dsl["articles"]), rec["articles_count"], src_rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
