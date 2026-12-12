"""Regressionstests fuer den Gutachtenstil-Renderer.

Die Tests pruefen vier Dinge, die alle beim Schreiben tatsaechlich gebrochen sind:

1. **Der Obersatz ist positiv und nennt die Norm.** Die erste Fassung druckte den
   Fehlertext als Obersatz — Ergebnis: „Vorausgesetzt ist: Art. 1 Abs. 1 GG
   verletzt". Der Fehlertext beschreibt den Mangel, nicht die Voraussetzung.
2. **Ungepruefte Stufen sind offen, nicht negativ.** Nach einem Abbruch wurden sie
   als „traegt nicht" mit eigenem Ergebnis gedruckt — eine Aussage ueber etwas,
   das nie geprueft wurde.
3. **Keine Verwechslung von Pipeline-Schritt und DSL-Stufe.** „Stufe 2" meinte
   einmal die DSL-Stufe und einmal die Position; im Text stand „Abbruch bei
   Stufe 2 (Stufe 0: ...)".
4. **Determinismus.** Zweimal gerendert, byte-identisch.
"""

from __future__ import annotations

import os
import pathlib
import sys
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import lex_upsilon as lu  # noqa: E402
from lex_gutachten import load_asks, render_gutachten, run_gutachten  # noqa: E402

MODULE = ROOT_DIR / "corpus" / "lex" / "generated" / "verwaltungsakt.p2law"


def _context(**overrides) -> dict:
    evidence = {
        "regelt_einzelfall_mit_aussenwirkung": True,
        "hinreichend_bestimmt": True,
        "begruendet_mit_erwaegungen": True,
        "ermessen_fehlerfrei": True,
        "vertrauensschutz_gewahrt": True,
        "rechtsbehelf_eroeffnet": True,
        "claim_grade": "Grade::A",
    }
    evidence.update(overrides)
    return {
        "lex": {"dignity_inviolable": True},
        "evidence": evidence,
        "audit": {"gamma_max": 0, "flags": [], "steelman_present": True,
                  "crucis_defined": True},
        "trace": {},
    }


class GutachtenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ast = lu.parse(MODULE.read_text(encoding="utf-8"))

    def test_complete_run_has_no_failure(self) -> None:
        report = run_gutachten(self.ast, _context())
        self.assertTrue(report.is_complete)
        self.assertIsNone(report.first_failure)
        self.assertEqual(len(report.stages), len(self.ast.pipeline))

    def test_break_names_the_missing_precondition(self) -> None:
        report = run_gutachten(self.ast, _context(begruendet_mit_erwaegungen=False))
        self.assertFalse(report.is_complete)
        failure = report.first_failure
        assert failure is not None
        self.assertEqual(failure.error_code, "BEGRUENDUNG_FEHLT")
        self.assertEqual(failure.name, "begruendung")

    def test_obersatz_is_positive_and_cites_the_norm(self) -> None:
        """Der Obersatz nennt die Voraussetzung, nicht ihre Verletzung."""
        text = render_gutachten(self.ast, run_gutachten(self.ast, _context()), _context())
        self.assertIn("Der Verwaltungsakt ist begruendet (§ 39 VwVfG).", text)
        self.assertIn("Der Verwaltungsakt ist hinreichend bestimmt (§ 37 VwVfG).", text)
        # Der Fehlertext gehoert ins Ergebnis, nicht in den Obersatz.
        self.assertNotIn("Vorausgesetzt ist: §", text)
        self.assertNotIn("Vorausgesetzt ist: Art.", text)

    def test_ungeprueft_is_open_not_negative(self) -> None:
        """Nach dem Abbruch darf keine Aussage ueber ungepruefte Stufen stehen."""
        context = _context(begruendet_mit_erwaegungen=False)
        text = render_gutachten(self.ast, run_gutachten(self.ast, context), context)
        self.assertIn("Nicht geprüft", text)
        self.assertIn("Ihr Ergebnis ist **offen**, nicht negativ", text)
        # Die ungepruefte Stufe darf nicht als Ergebnis auftauchen.
        self.assertNotIn("Die Prüfung endet: **NICHT_GEPRUEFT**", text)

    def test_step_and_stage_are_not_confused(self) -> None:
        """Pipeline-Position heisst 'Schritt', DSL-Stufe heisst 'Stufe'."""
        context = _context(hinreichend_bestimmt=False)
        text = render_gutachten(self.ast, run_gutachten(self.ast, context), context)
        self.assertIn("endet bei Schritt 3", text)
        self.assertNotIn("endet bei Stufe 3", text)

    def test_render_is_deterministic(self) -> None:
        context = _context()
        first = render_gutachten(self.ast, run_gutachten(self.ast, context), context)
        second = render_gutachten(self.ast, run_gutachten(self.ast, context), context)
        self.assertEqual(first, second)

    def test_every_ask_names_a_norm_that_exists_in_the_schema(self) -> None:
        asks = load_asks()
        for name, entry in asks.items():
            with self.subTest(stage=name):
                self.assertTrue(entry["ask"], f"{name} ohne Obersatz")
                self.assertTrue(entry["norm"], f"{name} ohne Norm")

    def test_missing_ask_yields_no_obersatz_rather_than_a_wrong_one(self) -> None:
        """Ein handgeschriebenes Modul ohne Schema-Eintrag bekommt keinen Obersatz."""
        ast = lu.parse((ROOT_DIR / "corpus" / "lex" /
                        "rechtsherleitung_umgangsrecht.p2law").read_text(encoding="utf-8"))
        context = {"lex": {"dignity_inviolable": True}, "evidence": {},
                   "audit": {"gamma_max": 0, "flags": []}, "trace": {}}
        text = render_gutachten(ast, run_gutachten(ast, context), context)
        self.assertNotIn("Vorausgesetzt ist: ", text)


class AbdeckungTest(unittest.TestCase):
    """Die Abdeckungsmessung muss reproduzierbar und lueckenfrei begruendet sein."""

    @classmethod
    def setUpClass(cls) -> None:
        from corpus.governance_coverage import measure

        cls.report = measure()

    def test_every_gg_article_is_counted_exactly_once(self) -> None:
        seen = [row["norm"] for s in self.report["sections"] for row in s["rows"]]
        self.assertEqual(len(seen), self.report["gg_articles"])
        self.assertEqual(len(set(seen)), len(seen), "Artikel doppelt gezaehlt")

    def test_no_unexplained_gap(self) -> None:
        """Jede Luecke ist entweder Regel, Anker oder begruendet ausgeschlossen."""
        self.assertEqual(
            self.report["unexplained_text_only"], [],
            f"unbegruendete Luecken: {self.report['unexplained_text_only']}",
        )

    def test_exclusions_are_complete_and_motivated(self) -> None:
        import json

        path = ROOT_DIR / "corpus" / "coverage_exclusions.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        # Drei Kategorien, nicht zwei. `fortgeltend` ist noetig, weil Art. 140 GG
        # nicht erledigt ist: er erklaert die WRV-Bestimmungen zum Bestandteil
        # des Grundgesetzes. Ihn als "Uebergangsrecht" zu fuehren waere eine
        # falsche Tatsachenbehauptung im Ausschlussgrund.
        erlaubt = ("uebergangsrecht", "aufgehoben", "fortgeltend")
        for norm, entry in doc["excluded"].items():
            with self.subTest(norm=norm):
                self.assertIn(entry["category"], erlaubt)
                self.assertGreater(len(entry["reason"]), 30, f"{norm}: Begruendung zu kurz")
        self.assertEqual(len(doc["excluded"]), self.report["excluded_articles"])

    def test_art_140_ist_fortgeltend_nicht_uebergangsrecht(self) -> None:
        """Art. 140 GG sagt selbst: die WRV-Bestimmungen sind Bestandteil."""
        import json

        path = ROOT_DIR / "corpus" / "coverage_exclusions.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(doc["excluded"]["GG_Art_140"]["category"], "fortgeltend")

    def test_counts_stimmen_mit_den_eintraegen_ueberein(self) -> None:
        """Ein `counts`-Block, der nicht zu den Eintraegen passt, luegt."""
        import collections
        import json

        path = ROOT_DIR / "corpus" / "coverage_exclusions.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        echt = collections.Counter(e["category"] for e in doc["excluded"].values())
        for kategorie, anzahl in echt.items():
            self.assertEqual(
                doc["counts"].get(kategorie), anzahl,
                f"counts[{kategorie}] passt nicht zu den Eintraegen",
            )
        self.assertEqual(doc["counts"]["total"], len(doc["excluded"]))

    def test_stage_share_matches_counts(self) -> None:
        totals = self.report["totals"]
        expected = round(totals["STUFE"] / self.report["gg_articles"], 4)
        self.assertEqual(self.report["stage_share"], expected)

    def test_measurement_is_reproducible(self) -> None:
        from corpus.governance_coverage import measure

        again = measure()
        self.assertEqual(self.report["totals"], again["totals"])
        self.assertEqual(
            [s["section"] for s in self.report["sections"]],
            [s["section"] for s in again["sections"]],
        )


if __name__ == "__main__":
    unittest.main()
