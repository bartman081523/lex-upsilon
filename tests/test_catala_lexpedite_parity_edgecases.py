"""Grenzfall-Regressionstests für Catala- und Lexpedite/s(CASP)-Parität.

Deckt die in `GAP_PLAN_CATALA_LEXPEDITE.md` (B01, B02, B04) verzeichneten Lücken ab:
exaktes Geld, Kalenderfristen nach §§ 187/188/193 BGB, Listen-Aggregate,
priorisierte Defaults, Headless-Integritätsconstraints und numerische CLP-Vergleiche.
"""

from __future__ import annotations

import datetime as dt
import os
import pathlib
import sys
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import lex_transpiler as lt
import lex_upsilon as lu
from dsl_adapters.blawx_parser import parse_blawx
from dsl_adapters.catala_parser import _eval_simple_cond, evaluate_catala_default_logic, parse_catala
from dsl_adapters.scasp_solver import enumerate_stable_answer_sets, solve_scasp_query

_STRATA = "strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }"


def _construct(body: str, name: str = "Probe") -> str:
    return f'''
construct {name} @ "p2-stable/1.2" epoch 1 {{
    {_STRATA}
    ::run() : Bool stage 0 => {{
{body}
    }}
    pipeline {{ run }}
}}
'''


class TestExactMoneyArithmetic(unittest.TestCase):
    def test_float_drift_is_eliminated(self) -> None:
        res = lu.evaluate(lu.parse(_construct('return money("0.10", "EUR") + money("0.20", "EUR") == money("0.30", "EUR");')), {})
        self.assertTrue(res["results"]["run"])

    def test_scalar_division_rounds_half_up(self) -> None:
        res = lu.evaluate(lu.parse(_construct('return money("10.00", "EUR") / 4 == money("2.50", "EUR");')), {})
        self.assertTrue(res["results"]["run"])

    def test_money_ratio_between_amounts(self) -> None:
        res = lu.evaluate(lu.parse(_construct('return money("10.00", "EUR") / money("4.00", "EUR") == 2.5;')), {})
        self.assertTrue(res["results"]["run"])

    def test_division_by_zero_is_bottom_for_scalar_and_money(self) -> None:
        for expr in ('money("1.00", "EUR") / 0', 'money("1.00", "EUR") / money("0.00", "EUR")'):
            with self.assertRaises(lu.EvaluationError) as ctx:
                lu.evaluate(lu.parse(_construct(f"return {expr} == 0;")), {})
            self.assertIn("DIVISION_BY_ZERO", str(ctx.exception))

    def test_unary_minus_on_money_and_number(self) -> None:
        res = lu.evaluate(lu.parse(_construct(
            'a := -5; b := -money("10.00", "EUR"); return a == -5 && b == money("-10.00", "EUR");'
        )), {})
        self.assertTrue(res["results"]["run"])

    def test_currency_mismatch_is_bottom(self) -> None:
        with self.assertRaises(lu.EvaluationError) as ctx:
            lu.evaluate(lu.parse(_construct('return money("10.00", "EUR") + money("5.00", "USD") == money("15.00", "EUR");')), {})
        self.assertIn("CURRENCY_MISMATCH", str(ctx.exception))


class TestListAggregates(unittest.TestCase):
    def test_sum_len_any_all_contains_get_or(self) -> None:
        res = lu.evaluate(lu.parse(_construct(
            'tot := sum_money([money("1.10", "EUR"), money("2.20", "EUR")]);'
            ' n := len([1, 2, 3]);'
            ' a := any_true([false, true]);'
            ' b := all_true([true, true]);'
            ' c := contains([1, 2, 3], 2);'
            ' d := get_or({x: 1}, "x", 42);'
            ' e := get_or({x: 1}, "y", 42);'
            ' return tot == money("3.30", "EUR") && n == 3 && a && b && c && d == 1 && e == 42;'
        )), {})
        self.assertTrue(res["results"]["run"])

    def test_all_true_rejects_false_member(self) -> None:
        res = lu.evaluate(lu.parse(_construct('return all_true([true, false]);')), {})
        self.assertFalse(res["results"]["run"])

    def test_sum_money_rejects_non_money(self) -> None:
        with self.assertRaises(lu.EvaluationError) as ctx:
            lu.evaluate(lu.parse(_construct('return sum_money([1, 2]) == money("3.00", "EUR");')), {})
        self.assertIn("TYPE_MISMATCH", str(ctx.exception))


class TestStatutoryDeadlines(unittest.TestCase):
    def test_easter_sunday_is_correct(self) -> None:
        self.assertEqual(lu.easter_sunday(2026), dt.date(2026, 4, 5))
        self.assertEqual(lu.easter_sunday(2024), dt.date(2024, 3, 31))
        self.assertEqual(lu.easter_sunday(2025), dt.date(2025, 4, 20))

    def test_nationwide_holidays_include_movable_feasts(self) -> None:
        holidays = lu.german_nationwide_holidays(2026)
        self.assertIn(dt.date(2026, 1, 1), holidays)
        self.assertIn(dt.date(2026, 4, 3), holidays)    # Karfreitag
        self.assertIn(dt.date(2026, 4, 6), holidays)    # Ostermontag
        self.assertIn(dt.date(2026, 5, 14), holidays)   # Christi Himmelfahrt
        self.assertIn(dt.date(2026, 5, 25), holidays)   # Pfingstmontag
        self.assertIn(dt.date(2026, 10, 3), holidays)
        self.assertIn(dt.date(2026, 12, 26), holidays)

    def test_event_period_extends_over_holiday(self) -> None:
        # 01.05.2026 + 14 Tage = 15.05.2026 (Freitag), aber Christi Himmelfahrt
        # verschiebt den 14.05.; § 193 BGB führt auf den 15.05.2026.
        res = lu.evaluate(lu.parse(_construct(
            'd := statutory_deadline(date("2026-05-01"), days(14), false, true);'
            ' ℧.trace.deadline ~> d;'
            ' return d == date("2026-05-15");'
        )), {})
        self.assertTrue(res["results"]["run"])
        self.assertEqual(str(res["state"]["trace"]["deadline"]), "2026-05-15")

    def test_begin_period_shortens_by_one_day(self) -> None:
        res = lu.evaluate(lu.parse(_construct(
            'd := statutory_deadline(date("2026-06-01"), days(14), true, false);'
            ' return d == date("2026-06-14");'
        )), {})
        self.assertTrue(res["results"]["run"])

    def test_month_period_clamps_to_month_end(self) -> None:
        res = lu.evaluate(lu.parse(_construct(
            'd := statutory_deadline(date("2026-01-31"), months(1), false, false);'
            ' return d == date("2026-02-28");'
        )), {})
        self.assertTrue(res["results"]["run"])

    def test_saturday_deadline_moves_to_monday(self) -> None:
        # 28.02.2026 ist Samstag -> § 193 BGB: 02.03.2026 (Montag)
        res = lu.evaluate(lu.parse(_construct(
            'd := statutory_deadline(date("2026-01-31"), months(1), false, true);'
            ' return d == date("2026-03-02");'
        )), {})
        self.assertTrue(res["results"]["run"])

    def test_is_workday_excludes_holiday_and_weekend(self) -> None:
        res = lu.evaluate(lu.parse(_construct(
            'wk := is_workday(date("2026-12-25"));'
            ' sa := is_workday(date("2026-12-26"));'
            ' mo := is_workday(date("2026-12-28"));'
            ' return !wk && !sa && mo;'
        )), {})
        self.assertTrue(res["results"]["run"])

    def test_legacy_bgb_187_deadline_still_supported(self) -> None:
        res = lu.evaluate(lu.parse(_construct(
            'd := bgb_187_deadline(date("2026-05-01"), 14, true);'
            ' return d == date("2026-05-15");'
        )), {})
        self.assertTrue(res["results"]["run"])


class TestPrioritizedDefaults(unittest.TestCase):
    def test_base_exception_chain_and_gap_and_conflict(self) -> None:
        src = f'''
construct Defaults @ "p2-stable/1.2" epoch 1 {{
    {_STRATA}
    ::choose() : String stage 0 => {{
        default_scope outcome {{
            base "main" when ℧.evidence.base => "BASE";
            exception "main" base "special" when ℧.evidence.exc => "EXC";
        }}
        return outcome;
    }}
    pipeline {{ choose }}
}}
'''
        ast = lu.parse(src)
        self.assertEqual(lu.evaluate(ast, {"evidence": {"base": True, "exc": False}})["results"]["choose"], "BASE")
        self.assertEqual(lu.evaluate(ast, {"evidence": {"base": True, "exc": True}})["results"]["choose"], "EXC")

        with self.assertRaises(lu.EvaluationError) as gap:
            lu.evaluate(ast, {"evidence": {"base": False, "exc": False}})
        self.assertIn("DEFAULT_GAP", str(gap.exception))

        conflict_src = f'''
construct Conflict @ "p2-stable/1.2" epoch 1 {{
    {_STRATA}
    ::choose() : String stage 0 => {{
        default_scope outcome {{
            base "one" when ℧.evidence.a => "ONE";
            base "two" when ℧.evidence.b => "TWO";
        }}
        return outcome;
    }}
    pipeline {{ choose }}
}}
'''
        with self.assertRaises(lu.EvaluationError) as conf:
            lu.evaluate(lu.parse(conflict_src), {"evidence": {"a": True, "b": True}})
        self.assertIn("DEFAULT_CONFLICT", str(conf.exception))

    def test_default_scope_roundtrips_in_ascii_and_unicode(self) -> None:
        src = f'''
construct Rt @ "p2-stable/1.2" epoch 1 {{
    {_STRATA}
    ::choose() : String stage 0 => {{
        default_scope outcome {{
            base "main" when ℧.evidence.base => "BASE";
            exception "main" base "special" when ℧.evidence.exc => "EXC";
        }}
        return outcome;
    }}
    pipeline {{ choose }}
}}
'''
        ast = lu.parse(src)
        self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=True)), ast)
        self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=False)), ast)


class TestScaspParityEdgeCases(unittest.TestCase):
    def test_headless_constraint_forbids_model(self) -> None:
        doc = parse_blawx(
            """
p(a) :- not q(a).
q(a) :- not p(a).
:- p(a).
""",
            title="HeadlessConstraint",
        )
        self.assertEqual([sorted(s) for s in enumerate_stable_answer_sets(doc)], [["q(a)"]])
        self.assertFalse(solve_scasp_query(doc, "p(a)")["satisfiable"])
        self.assertTrue(solve_scasp_query(doc, "q(a)")["satisfiable"])

    def test_headless_constraint_reports_count(self) -> None:
        doc = parse_blawx("p(a).\n:- p(a).\n", title="ConstraintCount")
        res = solve_scasp_query(doc, "p(a)")
        self.assertEqual(res["constraint_count"], 1)
        self.assertFalse(res["satisfiable"])

    def test_numeric_age_threshold_blocks_minor(self) -> None:
        doc = parse_blawx(
            """
eligible(X, A) :- person(X, A), A >= 18.
person(adult, 20).
person(minor, 16).
""",
            title="AgeThreshold",
        )
        self.assertTrue(solve_scasp_query(doc, "eligible(adult, 20)")["satisfiable"])
        self.assertFalse(solve_scasp_query(doc, "eligible(minor, 16)")["satisfiable"])

    def test_clp_hash_operators(self) -> None:
        doc = parse_blawx(
            """
within_limit(X, V) :- claim(X, V), V #=< 500.
exceeds(X, V) :- claim(X, V), V #> 500.
claim(c1, 400).
claim(c2, 900).
""",
            title="ClpHash",
        )
        self.assertTrue(solve_scasp_query(doc, "within_limit(c1, 400)")["satisfiable"])
        self.assertFalse(solve_scasp_query(doc, "within_limit(c2, 900)")["satisfiable"])
        self.assertTrue(solve_scasp_query(doc, "exceeds(c2, 900)")["satisfiable"])

    def test_even_naf_cycle_is_clause_order_independent(self) -> None:
        doc_pq = parse_blawx("p(a) :- not q(a).\nq(a) :- not p(a).\n", title="PQ")
        doc_qp = parse_blawx("q(a) :- not p(a).\np(a) :- not q(a).\n", title="QP")
        sets_pq = sorted(sorted(m) for m in enumerate_stable_answer_sets(doc_pq))
        sets_qp = sorted(sorted(m) for m in enumerate_stable_answer_sets(doc_qp))
        self.assertEqual(sets_pq, [["p(a)"], ["q(a)"]])
        self.assertEqual(sets_pq, sets_qp)


class TestCatalaConditionEdgeCases(unittest.TestCase):
    def test_comparison_and_negation(self) -> None:
        self.assertTrue(_eval_simple_cond("age >= 18 and not excluded", {"age": 20, "excluded": False}))
        self.assertFalse(_eval_simple_cond("age >= 18 and not excluded", {"age": 16, "excluded": False}))

    def test_german_decimal_and_thousands_notation(self) -> None:
        self.assertTrue(_eval_simple_cond("income <= 1.500,00", {"income": 900}))
        self.assertFalse(_eval_simple_cond("income <= 1.500,00", {"income": 2000}))
        self.assertTrue(_eval_simple_cond("assets >= 10.000,00", {"assets": 12000}))
        self.assertTrue(_eval_simple_cond("price == 1.234,56", {"price": 1234.56}))

    def test_list_membership_and_length(self) -> None:
        self.assertTrue(_eval_simple_cond("contains(household, adult)", {"household": ["adult", "child"], "adult": "adult"}))
        self.assertTrue(_eval_simple_cond("children.length >= 2", {"children": [1, 2]}))
        self.assertFalse(_eval_simple_cond("children.length >= 2", {"children": [1]}))

    def test_unary_minus_in_condition(self) -> None:
        self.assertTrue(_eval_simple_cond("-balance < 0", {"balance": 5}))

    def test_default_logic_override_and_gap(self) -> None:
        src = """
```catala
declaration scope Aid:
  input income content money
  output granted content boolean

scope Aid:
  label threshold
  definition granted under condition income <= 1.500,00 consequence equals true
  exception threshold
  definition granted under condition false consequence equals false
```
"""
        doc = parse_catala(src, title="Aid")
        low = evaluate_catala_default_logic(doc, "Aid", "granted", {"income": 900})
        high = evaluate_catala_default_logic(doc, "Aid", "granted", {"income": 2000})
        self.assertEqual(low["status"], "OK")
        self.assertTrue(low["value"])
        self.assertEqual(high["status"], "CATALA_NO_APPLICABLE_DEFAULT")


class TestTranspilerParityForNewBuiltins(unittest.TestCase):
    def test_interpreter_and_aot_python_agree(self) -> None:
        src = _construct(
            'tot := sum_money([money("1.10", "EUR"), money("2.20", "EUR")]);'
            ' split := tot / 3;'
            ' neg := -split;'
            ' d := statutory_deadline(date("2026-05-01"), days(14), false, true);'
            ' return tot == money("3.30", "EUR") && neg == money("-1.10", "EUR") && d == date("2026-05-15");'
        )
        ast = lu.parse(src)
        interpreted = lu.evaluate(ast, {})
        self.assertTrue(interpreted["results"]["run"])

        namespace: dict = {}
        exec(compile(lt.transpile_to_python(ast), "<transpiled_parity>", "exec"), namespace)
        compiled = namespace["evaluate_compiled"]({})
        self.assertEqual(compiled["results"], interpreted["results"])

    def test_typescript_and_lean_emit_new_money_helpers(self) -> None:
        ast = lu.parse(_construct('return -money("1.00", "EUR") == money("-1.00", "EUR");'))
        ts_code = lt.transpile_to_typescript(ast)
        self.assertIn("divideMoneyByScalar", ts_code)
        self.assertIn("negateMoney", ts_code)
        self.assertIn("theorem epoch_freeze_invariant", lt.transpile_to_lean4(ast))


if __name__ == "__main__":
    unittest.main()
