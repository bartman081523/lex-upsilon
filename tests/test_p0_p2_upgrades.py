"""Comprehensive unit & integration tests for P0, P1, and P2 upgrades."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

import lex_transpiler as lt
import lex_upsilon as lu
from corpus.caselaw_analyzer import build_caselaw_analysis, resolve_lex_temporis
from dsl_adapters.blawx_parser import parse_blawx
from dsl_adapters.scasp_solver import enumerate_stable_answer_sets, solve_scasp_query
from examples.benchmark_vs_catala_lexpedite import run_post_p0_p2_benchmark
from examples.scenario_explorer import render_html_report, run_explorer

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
STDLIB_PATH = ROOT_DIR / "corpus" / "lex" / "stdlib_verhaeltnismaessigkeit.p2law"


class TestP0ExactTypesAndDefaults(unittest.TestCase):
    def test_money_exact_cents_and_currency_mismatch_guard(self) -> None:
        src = """
        construct MoneyCheck @ "p2-stable/1.2" epoch 1 {
            strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
            ::check_eur() : Bool stage 0 => {
                s := money("0.10", "EUR") + money("0.20", "EUR");
                ℧.trace.sum := s;
                return s == money("0.30", "EUR");
            }
            pipeline { check_eur }
        }
        """
        src = src.replace("℧.trace.sum := s;", "℧.trace.sum ~> s;")
        ast = lu.parse(src)
        lu.verify_static_stability(ast)
        res = lu.evaluate(ast, {})
        self.assertTrue(res["results"]["check_eur"])
        self.assertEqual(res["state"]["trace"]["sum"].cents, 30)

        mismatch_src = """
        construct BadCurrency @ "p2-stable/1.2" epoch 1 {
            strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
            ::mix() : Money stage 0 => {
                return money("10.00", "EUR") + money("5.00", "USD");
            }
            pipeline { mix }
        }
        """
        with self.assertRaises(lu.EvaluationError):
            lu.evaluate(lu.parse(mismatch_src), {})

    def test_calendar_date_duration_and_bgb_187_48h_deadlines(self) -> None:
        src = """
        construct DateBgbCheck @ "p2-stable/1.2" epoch 1 {
            strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
            ::dates() : Bool stage 0 => {
                leap_plus_1y := date("2024-02-29") + years(1);
                deadline := bgb_187_deadline(date("2026-05-01"), 14, true);
                timely := within_hours("2026-05-01T08:00:00", "2026-05-03T07:59:00", 48);
                late := within_hours("2026-05-01T08:00:00", "2026-05-03T09:00:00", 48);
                ℧.trace.leap ~> leap_plus_1y;
                ℧.trace.deadline ~> deadline;
                return (leap_plus_1y == date("2025-02-28")) && timely && !late;
            }
            pipeline { dates }
        }
        """
        ast = lu.parse(src)
        res = lu.evaluate(ast, {})
        self.assertTrue(res["results"]["dates"])
        self.assertEqual(str(res["state"]["trace"]["deadline"]), "2026-05-15")

    def test_native_law_anchors_default_scope_and_bijection(self) -> None:
        src = """
        construct DefaultProbe @ "p2-stable/1.2" epoch 1 {
            law "Art. 6 Abs. 3 GG" : "Trennung nur bei strenger Verhältnismäßigkeit.";
            strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
            ::choose() : String stage 0 => {
                default_scope outcome {
                    base "b1" when ℧.evidence.base1 => "BASE_A";
                    base "b2" when ℧.evidence.base2 => "BASE_B";
                    exception "b1" base "e1" when ℧.evidence.exc => "EXC_OVERRIDE";
                }
                return outcome;
            }
            pipeline { choose }
        }
        """
        ast = lu.parse(src)
        lu.verify_static_stability(ast)
        # Verify lossless ASCII/Unicode round-trip with law + default_scope
        self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=True)), ast)
        self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=False)), ast)

        r_base = lu.evaluate(ast, {"evidence": {"base1": True, "base2": False, "exc": False}})
        self.assertEqual(r_base["results"]["choose"], "BASE_A")

        r_exc = lu.evaluate(ast, {"evidence": {"base1": True, "base2": False, "exc": True}})
        self.assertEqual(r_exc["results"]["choose"], "EXC_OVERRIDE")

        with self.assertRaises(lu.EvaluationError) as ctx_gap:
            lu.evaluate(ast, {"evidence": {"base1": False, "base2": False, "exc": False}})
        self.assertIn("DEFAULT_GAP", str(ctx_gap.exception))

        with self.assertRaises(lu.EvaluationError) as ctx_conf:
            lu.evaluate(ast, {"evidence": {"base1": True, "base2": True, "exc": False}})
        self.assertIn("DEFAULT_CONFLICT", str(ctx_conf.exception))


class TestP0ScaspTopDownSolver(unittest.TestCase):
    def test_even_naf_cycle_order_independence_abduction_and_nlg(self) -> None:
        doc_pq = parse_blawx(
            """
#pred resident(X) :: "%(X) has verified residence".
#pred hearing_ok(X) :: "@(X) obtained judicial hearing".
p(a) :- not q(a).
q(a) :- not p(a).
relief(X) :- resident(X), hearing_ok(X), not barred(X).
""",
            title="SCASP_PQ",
        )
        doc_qp = parse_blawx("q(a) :- not p(a).\np(a) :- not q(a).\n", title="SCASP_QP")

        sets_pq = sorted(sorted(m) for m in enumerate_stable_answer_sets(doc_pq))
        sets_qp = sorted(sorted(m) for m in enumerate_stable_answer_sets(doc_qp))
        self.assertEqual(sets_pq, [["p(a)"], ["q(a)"]])
        self.assertEqual(sets_pq, sets_qp)

        abd = solve_scasp_query(
            doc_pq,
            "relief(alice)",
            ground_facts=[("resident", ("alice",))],
            allow_open_abduction=True,
        )
        self.assertTrue(abd["satisfiable"])
        self.assertEqual(abd["models"][0]["abduced_facts"], ["hearing_ok(alice)"])
        lines_joined = "\n".join(abd["models"][0]["explanation_lines"])
        self.assertIn("alice has verified residence", lines_joined)
        self.assertIn("alice obtained judicial hearing", lines_joined)


class TestP1CaselawAndStdlib(unittest.TestCase):
    def test_caselaw_analyzer_and_precedent_builtins(self) -> None:
        rep = build_caselaw_analysis()
        self.assertEqual(rep["total_decisions_analyzed"], 24)
        self.assertGreaterEqual(rep["decisions_with_ratio_extracted"], 20)
        self.assertGreater(rep["total_citation_edges"], 100)

        lt_sgb8 = resolve_lex_temporis("SGB_VIII", "2021-07-01")
        self.assertEqual(lt_sgb8["epoch_label"], "SGB-VIII-KJSG-2021-Reform")

        prec_src = """
        construct PrecedentOps @ "p2-stable/1.2" epoch 1 {
            strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
            ::check_prec() : Bool stage 0 => {
                d := distinguish_precedent(["danger", "unreviewed"], ["danger", "family_aid_available"]);
                b := distinguish_precedent(["danger"], ["danger", "extra_fact"]);
                o := overrule_proposal("XII ZB 99/18", "constitutional correction", 2);
                ℧.trace.d ~> d;
                ℧.trace.b ~> b;
                ℧.trace.o ~> o;
                return (!d.direct_binding) && b.direct_binding && o.prospective_only;
            }
            pipeline { check_prec }
        }
        """
        res = lu.evaluate(lu.parse(prec_src), {})
        self.assertTrue(res["results"]["check_prec"])
        self.assertEqual(res["state"]["trace"]["d"]["distinguishing_missing"], ["unreviewed"])

        retro_src = """
        construct RetroOverrule @ "p2-stable/1.2" epoch 1 {
            strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
            ::retro() : Bool stage 0 => {
                o := overrule_proposal("XII ZB 99/18", "retroactive", 1);
                return o.prospective_only;
            }
            pipeline { retro }
        }
        """
        with self.assertRaises(lu.EvaluationError) as ctx_retro:
            lu.evaluate(lu.parse(retro_src), {})
        self.assertIn("EPOCH_FREEZE_VIOLATION", str(ctx_retro.exception))

    def test_stdlib_verhaeltnismaessigkeit_executes_cleanly(self) -> None:
        ast = lu.parse(STDLIB_PATH.read_text(encoding="utf-8"))
        notes = lu.verify_static_stability(ast)
        self.assertEqual(len(notes), 4)
        self.assertEqual(len(ast.laws), 3)

        ctx = {
            "lex": {"dignity_inviolable": True, "reciprocity_axiom": True, "equilibrium_anchor": 0.5},
            "evidence": {
                "state_or_system_is_party": True,
                "custody_start_iso": "2026-05-01T10:00:00",
                "court_submission_iso": "2026-05-02T14:00:00",
                "mild_support_available": True,
                "imminent_grave_danger": False,
                "mild_support_sufficient": True,
                "claim_grade": "A",
                "superposition_mode": "Type_A",
                "amp_accommodate_re": 0.8,
                "amp_accommodate_im": 0.2,
                "non_discrimination_invariant": True,
            },
            "audit": {
                "flags": [],
                "steelman_present": True,
                "self_falsifiable": True,
                "burden_met": True,
                "epsilon_probes": {k: 0.05 for k in lu.EPSILON_KEYS},
            },
            "trace": {},
        }
        res = lu.evaluate(ast, ctx)
        self.assertEqual(res["state"]["trace"]["chosen_measure"], "AMBULANTE_HILFE_SGB8")
        self.assertEqual(res["state"]["trace"]["verdict"], "PRIORITIZE_FAMILY_SUPPORT")
        self.assertTrue(res["state"]["trace"]["aid_within_budget"])


class TestP2TranspilerAndExplorer(unittest.TestCase):
    def test_python_typescript_and_lean4_transpilation(self) -> None:
        ast = lu.parse(STDLIB_PATH.read_text(encoding="utf-8"))
        ctx = {
            "lex": {"dignity_inviolable": True, "reciprocity_axiom": True, "equilibrium_anchor": 0.5},
            "evidence": {
                "state_or_system_is_party": True,
                "custody_start_iso": "2026-05-01T10:00:00",
                "court_submission_iso": "2026-05-02T14:00:00",
                "mild_support_available": True,
                "imminent_grave_danger": False,
                "mild_support_sufficient": True,
                "claim_grade": "A",
                "superposition_mode": "Type_A",
                "amp_accommodate_re": 0.8,
                "amp_accommodate_im": 0.2,
                "non_discrimination_invariant": True,
            },
            "audit": {
                "flags": [],
                "steelman_present": True,
                "self_falsifiable": True,
                "burden_met": True,
                "epsilon_probes": {k: 0.05 for k in lu.EPSILON_KEYS},
            },
            "trace": {},
        }
        eval_res = lu.evaluate(ast, ctx)

        py_code = lt.transpile_to_python(ast)
        ts_code = lt.transpile_to_typescript(ast)
        lean_code = lt.transpile_to_lean4(ast)

        ns: dict = {}
        exec(compile(py_code, "<transpiled_py>", "exec"), ns)
        comp_res = ns["evaluate_compiled"](ctx)
        self.assertEqual(comp_res["results"], eval_res["results"])

        with tempfile.TemporaryDirectory() as tmpdir:
            tpath = pathlib.Path(tmpdir)
            node_bin = shutil.which("node")
            if node_bin:
                ts_file = tpath / "contract.ts"
                ts_file.write_text(ts_code, encoding="utf-8")
                ts_proc = subprocess.run([node_bin, str(ts_file)], capture_output=True, text=True)
                self.assertEqual(ts_proc.returncode, 0, msg=ts_proc.stderr)

            lean_bin = shutil.which("lean") or "/home/julian/.elan/bin/lean"
            if pathlib.Path(lean_bin).exists():
                lean_file = tpath / "Contract.lean"
                lean_file.write_text(lean_code, encoding="utf-8")
                lean_proc = subprocess.run([lean_bin, str(lean_file)], capture_output=True, text=True)
                self.assertEqual(lean_proc.returncode, 0, msg=lean_proc.stderr)

    def test_scenario_explorer_and_post_p0_p2_benchmark(self) -> None:
        trace = run_explorer(check_remote_sync=False)
        # 12 Kern-Instrumente + AO (Abgabenordnung) als allgemeine Steuerrechtsquelle.
        self.assertEqual(trace["corpus"]["statutory_count"], 13)
        # StPO/RVG/GKG kamen als eigene Population hinzu, damit die Kern-KPI
        # „Normtexte" vergleichbar bleibt statt stillschweigend zu wachsen.
        self.assertEqual(trace["corpus"]["statutory_supplemental_count"], 3)
        self.assertEqual(
            sorted(trace["corpus"]["statutory_supplemental_instruments"]),
            ["GKG", "RVG", "STPO"],
        )
        self.assertEqual(trace["corpus"]["caselaw_analyzed"], 24)
        self.assertTrue(trace["transpiler"]["python_runtime_parity"])
        self.assertEqual(len(trace["scasp_reasoning"]["deadlock_answer_sets"]), 2)
        html_out = render_html_report(trace)
        self.assertIn("<!DOCTYPE html>", html_out)
        self.assertIn("PRIORITIZE_FAMILY_SUPPORT", html_out)

        score = run_post_p0_p2_benchmark()
        self.assertEqual(score["post_p0_p2_tally"]["worse_or_missing"], 0)
        # 4 original parity rows + B11 (expression typing) + B12 (directive separation).
        self.assertEqual(score["post_p0_p2_tally"]["parity"], 6)
        self.assertEqual(score["post_p0_p2_tally"]["better"], 6)


if __name__ == "__main__":
    unittest.main()
