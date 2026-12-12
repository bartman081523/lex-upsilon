"""
Catala-Prioritaetssemantik fuer `default_scope` in LEX-℧.

Warum diese Datei existiert: `default_scope` war im AST, im Parser, im Emitter
und im Transpiler vorhanden — aber ungetestet und an zwei Stellen defekt.

1. Der Parser schrieb das `base`-Label in `label` einer Exception-Branch. Damit
   war jede Exception von dem Zweig, den sie verdrängen sollte, nicht mehr zu
   unterscheiden.
2. Der Evaluator bildete `overridden` nur aus den *aktiven* Branches. Eine
   Exception verdrängte ihr `base` deshalb nur, wenn das `base` selbst aktiv war
   — und das ist genau der Fall, in dem Catala die Exception gewinnen laesst.

Beides zusammen ergab `BOTTOM(DEFAULT_CONFLICT)` fuer einen gueltigen
Prioritaetsfall. Die Tests unten halten die sieben Faelle fest, die Catala
unterscheidet.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import lex_upsilon as lu  # noqa: E402


def _run(scope_body: str, evidence: dict | None = None):
    """Run a one-module construct whose only statement is `scope_body`."""
    src = f"""℧ DefaultProbe @ "p2-stable/1.2" epoch 1 {{
    strata {{
        lex: Lex frozen;
        evidence: Evidence epistemic;
        audit: FallacyVec append_only;
        trace: State trace;
    }}

    ::probe() : Bool stage 0 ↦ {{
        v ≔ 0;
        {scope_body}
        ℧.trace.out ⇾ v;
        return true;
    }}

    pipeline {{
        probe
    }}
}}
"""
    ast = lu.parse(src)
    result = lu.evaluate(ast, {"evidence": evidence or {}})
    return result["state"]["trace"].get("out")


class DefaultScopeSemanticsTest(unittest.TestCase):
    def test_exception_beats_active_base(self) -> None:
        """Der Kernfall: beide Bedingungen wahr, die Exception gewinnt."""
        out = _run('default_scope v { base "b" when true ↦ 1; exception "e" base "b" when true ↦ 2; }')
        self.assertEqual(out, 2)

    def test_inactive_exception_leaves_base(self) -> None:
        out = _run('default_scope v { base "b" when true ↦ 1; exception "e" base "b" when false ↦ 2; }')
        self.assertEqual(out, 1)

    def test_exception_wins_even_when_base_condition_fails(self) -> None:
        """Die Exception haengt nicht davon ab, ob das Base aktiv ist."""
        out = _run('default_scope v { base "b" when false ↦ 1; exception "e" base "b" when true ↦ 2; }')
        self.assertEqual(out, 2)

    def test_wildcard_exception_overrides_every_default(self) -> None:
        out = _run('default_scope v { base "b" when true ↦ 1; exception "e" when true ↦ 2; }')
        self.assertEqual(out, 2)

    def test_single_base_is_taken(self) -> None:
        out = _run('default_scope v { base "b" when true ↦ 7; }')
        self.assertEqual(out, 7)

    def test_no_active_branch_is_a_gap(self) -> None:
        with self.assertRaises(lu.EvaluationError) as ctx:
            _run('default_scope v { base "b" when false ↦ 1; }')
        self.assertIn("DEFAULT_GAP", str(ctx.exception))

    def test_two_bases_without_exception_stay_a_conflict(self) -> None:
        """Nicht jede Mehrdeutigkeit darf geraten werden."""
        with self.assertRaises(lu.EvaluationError) as ctx:
            _run('default_scope v { base "x" when true ↦ 1; base "y" when true ↦ 2; }')
        self.assertIn("DEFAULT_CONFLICT", str(ctx.exception))


class DefaultScopeAstTest(unittest.TestCase):
    def test_exception_label_and_base_are_not_swapped(self) -> None:
        ast = lu.parse(
            """℧ P @ "p2-stable/1.2" epoch 1 {
    strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
    ::probe() : Bool stage 0 ↦ {
        v ≔ 0;
        default_scope v {
            base "regel" when true ↦ 1;
            exception "ausnahme" base "regel" when true ↦ 2;
        }
        return true;
    }
    pipeline { probe }
}"""
        )
        stmt = next(s for s in ast.modules[0].body if isinstance(s, lu.DefaultScopeStmt))
        base, exc = stmt.branches
        self.assertEqual(base.label, "regel")
        self.assertEqual(base.exception_of, "")
        self.assertEqual(exc.label, "regel", "label nennt den verdrängten Zweig")
        self.assertEqual(exc.exception_of, "ausnahme", "exception_of nennt die Exception")

    def test_round_trip_preserves_priority_structure(self) -> None:
        src = """℧ RT @ "p2-stable/1.2" epoch 1 {
    strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
    ::probe() : Bool stage 0 ↦ {
        v ≔ 0;
        default_scope v {
            base "regel" when true ↦ 1;
            exception "ausnahme" base "regel" when true ↦ 2;
        }
        return true;
    }
    pipeline { probe }
}"""
        first = lu.parse(src)
        second = lu.parse(lu.emit(first))
        a = next(s for s in first.modules[0].body if isinstance(s, lu.DefaultScopeStmt))
        b = next(s for s in second.modules[0].body if isinstance(s, lu.DefaultScopeStmt))
        self.assertEqual(
            [(br.label, br.exception_of) for br in a.branches],
            [(br.label, br.exception_of) for br in b.branches],
        )


if __name__ == "__main__":
    unittest.main()
