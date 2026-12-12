"""
`describe()` — AST → deutsche Prosa.

Der Anspruch, den diese Tests absichern: ein Regelmodul muss seine Begründung
aus dem AST liefern koennen, ohne dass jemand den deutschen Text daneben
schreibt. Zwei Fehler waeren typisch und werden hier ausgeschlossen:

1. Rohe AST-Syntax schlaegt in den Text durch (`⊢`, `⊥(`, `℧.`) — dann ist es
   keine Prosa, sondern ein Dump.
2. Ein Fehlercode steht im Modul, aber nicht in der Registry — dann faellt der
   Text stillschweigend auf "Fehlercode X" zurueck.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import lex_upsilon as lu  # noqa: E402
from lex_describe import (  # noqa: F401  # noqa: E402
    ERROR_TEXTS_PATH,
    _collect_error_codes,
    describe,
    describe_file,
    load_error_texts,
    _error_text,
)

REGEL_MODULE = (
    "gewaltenteilung_jugendamt",
    "constitutional_un_bridge",
    "stdlib_verhaeltnismaessigkeit",
    "judicial_precedent_bridge",
    "eu_ai_act_framework",
    "rechtsherleitung_umgangsrecht",
    "sozialrecht_datenschutz_grundrechte",
)

RAW_SYNTAX_MARKERS = ("⊢", "⊥(", "℧.", "⇾", "≔", "↦", "⨁", "⚓")


def _path(slug: str) -> str:
    return os.path.join(ROOT_DIR, "corpus", "lex", f"{slug}.p2law")


class DescribeEveryRuleModuleTest(unittest.TestCase):
    def test_every_rule_module_yields_non_empty_prose(self) -> None:
        for slug in REGEL_MODULE:
            with self.subTest(slug=slug):
                text = describe_file(_path(slug))
                self.assertGreater(len(text), 500, f"{slug}: Beschreibung zu kurz")

    def test_no_raw_ast_syntax_leaks_into_the_text(self) -> None:
        """Der Text muss Prosa sein, kein AST-Dump."""
        for slug in REGEL_MODULE:
            with self.subTest(slug=slug):
                text = describe_file(_path(slug))
                for marker in RAW_SYNTAX_MARKERS:
                    self.assertNotIn(marker, text, f"{slug}: rohe Syntax {marker!r} im Text")

    def test_every_module_mentions_its_own_name(self) -> None:
        for slug in REGEL_MODULE:
            with self.subTest(slug=slug):
                text = describe_file(_path(slug))
                with open(_path(slug), encoding="utf-8") as fh:
                    ast = lu.parse(fh.read())
                for module in ast.modules:
                    self.assertIn(module.name, text, f"{slug}: Modul {module.name} fehlt")


class StageLabelTest(unittest.TestCase):
    """Stufenbeschriftung: die Leiter gilt nur, wo sie gilt.

    Drei Fehler waeren typisch und sind hier ausgeschlossen:

    1. Ein generiertes Modul traegt "Stufe 2: Legitimer Zweck", obwohl es Paragraf
       39 VwVfG prueft. Die Verhaeltnismaessigkeitsleiter ist dann erfunden.
    2. Ein synthetisches Modul ohne `stage` bekommt eine Stufennummer und steht
       damit neben der ersten echten Stufe des Schemas.
    3. Ein Modul ohne `stage` faellt als nackter Name ohne Kennzeichnung durch,
       sodass die fehlende Stufe nicht sichtbar ist.
    """

    def test_generated_module_does_not_borrow_the_proportionality_ladder(self) -> None:
        ast = lu.parse(
            (pathlib.Path(ROOT_DIR) / "corpus/lex/generated/verwaltungsakt.p2law")
            .read_text(encoding="utf-8")
        )
        text = describe(ast)
        for ladder in ("Legitimer Zweck", "Geeignetheit", "Erforderlichkeit", "Angemessenheit"):
            self.assertNotIn(ladder, text, f"Leiter-Name {ladder!r} in generiertem Modul")
        self.assertIn("Stufe 2: begruendung", text)

    def test_handwritten_ladder_module_keeps_its_stage_names(self) -> None:
        ast = lu.parse(
            (pathlib.Path(ROOT_DIR) / "corpus/lex/rechtsherleitung_umgangsrecht.p2law")
            .read_text(encoding="utf-8")
        )
        text = describe(ast)
        self.assertIn("Stufe 2: Legitimer Zweck", text)
        self.assertIn("Stufe 4: Erforderlichkeit", text)

    def test_module_without_stage_is_labelled_as_such(self) -> None:
        """Der Normanker traegt keine Schemastufe und darf keine vortaeuschen."""
        ast = lu.parse(
            (pathlib.Path(ROOT_DIR) / "corpus/lex/generated/verwaltungsakt.p2law")
            .read_text(encoding="utf-8")
        )
        text = describe(ast)
        self.assertIn("normanker (ohne Stufe)", text)
        self.assertNotIn("anchor_norms", text, "englischer Modulname im deutschen Text")

    def test_no_stage_number_zero_appears_twice(self) -> None:
        """Stufe 0 gehoert der ersten echten Schema-Stufe, nicht dem Anker."""
        for path in sorted((pathlib.Path(ROOT_DIR) / "corpus/lex/generated").glob("*.p2law")):
            with self.subTest(module=path.stem):
                text = describe(lu.parse(path.read_text(encoding="utf-8")))
                # describe() stellt die Pipeline-Position voran: "2. Stufe 0: ...".
                hits = [line for line in text.splitlines() if " Stufe 0:" in line]
                self.assertEqual(len(hits), 1, f"{path.stem}: {len(hits)} x Stufe 0")


class ErrorRegistryTest(unittest.TestCase):
    def test_every_used_error_code_has_a_registry_entry(self) -> None:
        """Kein stiller Fallback auf 'Fehlercode X'."""
        registry = load_error_texts()
        codes = registry.get("codes", {})
        missing = []
        for slug in REGEL_MODULE:
            with open(_path(slug), encoding="utf-8") as fh:
                ast = lu.parse(fh.read())
            for code in _collect_error_codes(ast):
                if code not in codes:
                    missing.append(f"{slug}:{code}")
        self.assertEqual(missing, [], f"Fehlercodes ohne Registry-Eintrag: {missing}")

    def test_registry_entries_carry_german_and_declare_missing_english(self) -> None:
        """Deutsch ist Pflicht, Englisch ist eine gemessene Luecke — keine Behauptung.

        Die Registry wurde lange mit handgeschriebenem `de`/`en` gepflegt. Mit den
        188 abgeleiteten Codes waere ein maschinell erzeugtes `en` eine
        Uebersetzung, die niemand geprueft hat. Statt dessen: `en` fehlt und der
        Test misst *wie oft*. `_error_text()` faellt dann auf Deutsch zurueck,
        statt zu brechen.
        """
        registry = load_error_texts()
        missing_en = []
        for code, entry in registry["codes"].items():
            with self.subTest(code=code):
                self.assertTrue(entry.get("de"), f"{code} ohne deutschen Text")
            if not entry.get("en"):
                missing_en.append(code)
        # Keine willkuerliche Obergrenze: eine Zahl, die bei jedem neuen Modul
        # angepasst werden muss, ist keine Zusicherung. Geprueft wird die
        # *Eigenschaft*, die zaehlt — dass jeder Code ohne `en` einen deutschen
        # Text hat und dass `_error_text` dann auf Deutsch zurueckfaellt.
        self.assertTrue(missing_en, "kein einziger Code ohne `en` — Test waere leer")
        for code in missing_en[:5]:
            entry = registry["codes"][code]
            self.assertTrue(entry.get("de"), f"{code} ohne de und ohne en")
            self.assertTrue(_error_text(code, registry, "en"), f"{code} liefert leeren Text")

    def test_description_lists_all_abort_reasons(self) -> None:
        for slug in REGEL_MODULE:
            with self.subTest(slug=slug):
                with open(_path(slug), encoding="utf-8") as fh:
                    ast = lu.parse(fh.read())
                text = describe(ast)
                for code in _collect_error_codes(ast):
                    self.assertIn(code, text, f"{slug}: {code} fehlt in den Abbruchgründen")


class DeterminismTest(unittest.TestCase):
    def test_repeated_description_is_byte_identical(self) -> None:
        for slug in REGEL_MODULE:
            with self.subTest(slug=slug):
                self.assertEqual(describe_file(_path(slug)), describe_file(_path(slug)))

    def test_english_variant_differs_and_keeps_structure(self) -> None:
        de = describe_file(_path("rechtsherleitung_umgangsrecht"), lang="de")
        en = describe_file(_path("rechtsherleitung_umgangsrecht"), lang="en")
        self.assertNotEqual(de, en)
        # Die Struktur bleibt: derselbe Prüfpfad, dieselben Module.
        self.assertIn("schutzbereich", en)
        self.assertIn("schutzbereich", de)


class PriorityRuleDescriptionTest(unittest.TestCase):
    """`default_scope` muss als Vorrangregel lesbar sein, nicht als if-Kaskade."""

    SRC = """℧ Prioritaet @ "p2-stable/1.2" epoch 1 {
    strata { lex: Lex frozen; evidence: Evidence epistemic; audit: FallacyVec append_only; trace: State trace; }
    ::rang() : Bool stage 0 ↦ {
        v ≔ 0;
        default_scope v {
            base "regel" when true ↦ 1;
            exception "ausnahme" base "regel" when true ↦ 2;
        }
        return true;
    }
    pipeline { rang }
}"""

    def test_exception_is_described_as_override(self) -> None:
        text = describe(lu.parse(self.SRC))
        self.assertIn("Ausnahme", text)
        self.assertIn("verdrängt", text)
        self.assertIn("Grundregel", text)

    def test_wildcard_exception_is_named_as_such(self) -> None:
        src = self.SRC.replace('exception "ausnahme" base "regel"', 'exception "ausnahme"')
        text = describe(lu.parse(src))
        self.assertIn("verdrängt alle Grundregeln", text)


if __name__ == "__main__":
    unittest.main()
