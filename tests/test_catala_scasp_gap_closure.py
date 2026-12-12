"""Regression tests for the gaps closed in the Catala/s(CASP) adapters.

Each test names the construct that used to be *silently* mis-handled, so a future
refactor that reintroduces the old behaviour fails here instead of in a report.
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dsl_adapters.blawx_parser import parse_blawx
from dsl_adapters.catala_expr import (
    CatalaEvaluationError,
    Duration,
    Money,
    evaluate_expression,
)
from dsl_adapters.catala_parser import evaluate_catala_default_logic, parse_catala
from dsl_adapters.scasp_solver import (
    classify_directive,
    enumerate_stable_answer_sets,
    parse_abducible_directives,
    parse_const_directives,
    solve_scasp_query,
)


class TestDirectivesAreMetaSyntax(unittest.TestCase):
    """A directive configures the solver; it is never an atom of the program."""

    def test_classify_directive_recognises_known_sigils(self) -> None:
        for raw, kind in [
            ("#show grant/1", "show"),
            ("#abducible missing_doc(X)", "abducible"),
            ("#const limit = 500", "const"),
            ("#minimize { X : cost(X) }", "minimize"),
            ("#pred eligible(X) :: 'X is eligible'", "pred_template"),
        ]:
            self.assertEqual(classify_directive(raw), kind, raw)

    def test_aggregate_and_comparison_are_not_directives(self) -> None:
        # `#` is an infix operator here, not a leading directive sigil.
        self.assertIsNone(classify_directive("S #sum { A, X : amount(X, A) }"))
        self.assertIsNone(classify_directive("A #< limit"))
        self.assertIsNone(classify_directive("V #=< 500"))

    def test_directive_does_not_become_a_fact(self) -> None:
        doc = parse_blawx(
            """
#const limit = 500.
#show grant/1.
#abducible missing_doc(X).
grant(X) :- applicant(X), not missing_doc(X).
applicant(anna).
""",
            title="NoLeak",
        )
        heads = [c["head"] for c in doc.metadata["scasp_clauses"]]
        self.assertNotIn("#const limit = 500", heads)
        self.assertNotIn("#show grant/1", heads)
        self.assertNotIn("#abducible missing_doc(X)", heads)

        models = enumerate_stable_answer_sets(doc)
        flat = {atom for m in models for atom in m}
        self.assertFalse([a for a in flat if a.startswith("#")], flat)

    def test_directives_are_parsed_not_dropped(self) -> None:
        doc = parse_blawx(
            """
#const limit = 500.
#abducible missing_doc(X).
grant(X) :- applicant(X), not missing_doc(X).
applicant(anna).
""",
            title="Kept",
        )
        self.assertEqual(doc.metadata["consts"], {"limit": "500"})
        self.assertEqual(doc.metadata["abducibles"], ["missing_doc"])
        self.assertIn("abducible", doc.metadata["directives"])

    def test_const_and_abducible_parsers(self) -> None:
        self.assertEqual(parse_const_directives(["#const a = 1", "#const b = x"]), {"a": "1", "b": "x"})
        self.assertEqual(
            parse_abducible_directives(["#abducible missing_doc(X)", "#abducible flag."]),
            {"missing_doc", "flag"},
        )

    def test_declared_abducible_is_abduced(self) -> None:
        doc = parse_blawx(
            """
#abducible missing_doc(X).
grant(X) :- applicant(X), not missing_doc(X).
applicant(anna).
""",
            title="Abduce",
        )
        res = solve_scasp_query(doc, "grant(anna)")
        self.assertTrue(res["satisfiable"])


class TestStableModelEnumeration(unittest.TestCase):
    """Facts are not choice points, variables are grounded, models are distinct."""

    def test_facts_do_not_multiply_models(self) -> None:
        doc = parse_blawx(
            "p(a) :- not q(a).\nq(a) :- not p(a).\nr(b).\n",
            title="Facts",
        )
        models = enumerate_stable_answer_sets(doc)
        self.assertEqual(len(models), 2, models)
        for m in models:
            self.assertIn("r(b)", m)

    def test_no_duplicate_answer_sets(self) -> None:
        doc = parse_blawx("p(a) :- not q(a).\nq(a) :- not p(a).\n", title="Cycle")
        models = enumerate_stable_answer_sets(doc)
        as_sets = [frozenset(m) for m in models]
        self.assertEqual(len(as_sets), len(set(as_sets)), models)

    def test_variable_head_is_grounded(self) -> None:
        # Before grounding, `municipal_lead(F)` never became `municipal_lead(fall_42)`
        # and the deadlock collapsed into a single empty model.
        doc = parse_blawx(
            """
municipal_lead(F) :- conflict(F), not judicial_stay(F).
judicial_stay(F) :- conflict(F), not municipal_lead(F).
conflict(fall_42).
""",
            title="Grounding",
        )
        models = enumerate_stable_answer_sets(doc)
        self.assertEqual(len(models), 2, models)
        names = {frozenset(m) for m in models}
        self.assertIn(frozenset({"conflict(fall_42)", "municipal_lead(fall_42)"}), names)
        self.assertIn(frozenset({"conflict(fall_42)", "judicial_stay(fall_42)"}), names)


class TestCatalaExpressionTyping(unittest.TestCase):
    """A body must evaluate to a value, never pass through as source text."""

    def test_money_is_exact_and_german_formatted(self) -> None:
        val = evaluate_expression("1.234,56 €", {})
        self.assertIsInstance(val, Money)
        self.assertEqual(val.cents, 123456)
        self.assertEqual(str(val), "1234.56 EUR")

    def test_zero_euro_with_space(self) -> None:
        self.assertEqual(evaluate_expression("0 €", {}).cents, 0)

    def test_dollar_amount(self) -> None:
        self.assertEqual(evaluate_expression("$30,000", {}).cents, 3_000_000)

    def test_percent_is_a_fraction(self) -> None:
        self.assertEqual(float(evaluate_expression("30%", {})), 0.3)
        self.assertEqual(float(evaluate_expression("gross * 30%", {"gross": 100})), 30.0)

    def test_date_arithmetic_clamps_end_of_month(self) -> None:
        import datetime as dt

        val = evaluate_expression("2026-01-31 + 1 month", {})
        self.assertEqual(val, dt.date(2026, 2, 28))

    def test_conditional(self) -> None:
        self.assertEqual(evaluate_expression("if x > 0 then 1 else 2", {"x": 5}), 1)
        self.assertEqual(evaluate_expression("if x > 0 then 1 else 2", {"x": -1}), 2)

    def test_match_with_pattern_arms(self) -> None:
        src = "match s with pattern -- A : 1 -- B : 2"
        self.assertEqual(evaluate_expression(src, {"s": "B"}), 2)

    def test_match_payload_binding(self) -> None:
        src = "match s with pattern -- A content v : v -- B : 2"
        self.assertEqual(evaluate_expression(src, {"s": "A"}), "A")

    def test_variant_test_infix(self) -> None:
        self.assertTrue(evaluate_expression("x with pattern T.A", {"x": "A"}))
        self.assertFalse(evaluate_expression("x with pattern T.A", {"x": "B"}))
        self.assertTrue(evaluate_expression("x sous forme PasÉligible", {"x": "PasÉligible"}))

    def test_quantifier(self) -> None:
        self.assertTrue(evaluate_expression("for all x among [1; 2] such that x > 0", {}))
        self.assertFalse(evaluate_expression("for all x among [1; -2] such that x > 0", {}))

    def test_list_aggregates(self) -> None:
        self.assertEqual(evaluate_expression("number of [1; 2; 3]", {}), 3)
        self.assertEqual(evaluate_expression("sum of [1; 2; 3]", {}), 6)

    def test_let_binding_french(self) -> None:
        self.assertEqual(evaluate_expression("soit x égal à 5 dans x + 1", {}), 6)

    def test_boolean_words(self) -> None:
        self.assertTrue(evaluate_expression("1 < 2 and 2 < 3", {}))
        self.assertFalse(evaluate_expression("not true", {}))

    def test_scope_call_resolves_through_resolver(self) -> None:
        doc = parse_catala(
            """
```catala
declaration scope Base:
  input x content integer
  output y content integer

scope Base:
  definition y equals x + 1

declaration scope Main:
  input a content integer
  output b content integer

scope Main:
  definition b equals (Base with x = a).y * 2
```
""",
            title="ScopeCall",
        )
        res = evaluate_catala_default_logic(doc, "Main", "b", {"a": 5})
        self.assertEqual(res["status"], "OK")
        self.assertEqual(res["value"], 12)

    def test_unevaluable_body_is_a_gap_not_a_value(self) -> None:
        # The old evaluator returned status OK with the raw source string as value.
        doc = parse_catala(
            """
```catala
declaration scope S:
  output x content integer

scope S:
  definition x equals some_unknown_function(1, 2)
```
""",
            title="Gap",
        )
        res = evaluate_catala_default_logic(doc, "S", "x", {})
        self.assertEqual(res["status"], "CATALA_UNEVALUATED_EXPRESSION")
        self.assertIsNone(res["value"])
        self.assertEqual(res["expression"], "some_unknown_function(1, 2)")

    def test_unknown_expression_raises(self) -> None:
        with self.assertRaises(CatalaEvaluationError):
            evaluate_expression("mystery(1)", {})


class TestCatalaFrenchConsequence(unittest.TestCase):
    """`conséquence rempli` is a body, not an empty one."""

    def test_consequence_rempli_yields_true(self) -> None:
        doc = parse_catala(
            """
```catala
declaration scope Prestations:
  input ok content boolean
  output droit content boolean

champ d'application Prestations:
  règle droit
  sous condition ok
  conséquence rempli
```
""",
            title="FR",
        )
        rule = [r for r in doc.rules if r.target == "droit"][0]
        self.assertEqual(rule.body, "true")
        self.assertEqual(
            evaluate_catala_default_logic(doc, "Prestations", "droit", {"ok": True})["value"], True
        )


class TestDurationType(unittest.TestCase):
    def test_duration_parses_units(self) -> None:
        val = evaluate_expression("3 months", {})
        self.assertIsInstance(val, Duration)
        self.assertEqual(val.months, 3)

    def test_duration_adds(self) -> None:
        val = evaluate_expression("1 year + 2 months", {})
        self.assertEqual((val.years, val.months), (1, 2))


if __name__ == "__main__":
    unittest.main()
