"""Tests fuer die Grade-Semantik: `⊢` und `min_grade_ok`.

Zwei Fehler, beide durch einen echten Lauf gefunden — nicht durch eine Messung
ueber den Korpus:

1. **`Grade::E` trug.** `bool("Grade::E")` ist `True`, weil der String nicht
   leer ist. Damit galt jeder Nachweis-String als gefuehrt:
   `--nachweis regelungswirkung=Grade::E` liess § 35 VwVfG „tragen", obwohl
   `Grade::E` gerade „keine ausreichende Grundlage" heisst. Dieselbe Falle
   haette jeden Tippfehler in einen erfuellten Nachweis verwandelt.

2. **`Grade::A` trug nicht.** `min_grade_ok` verglich den rohen Wert gegen
   `("A","B","C","D")`. Ueber die CLI kam `"Grade::A"` an, fand sich nicht in
   der Liste und galt als unzureichend. Ein Aufrufer konnte damit **keinen**
   Grade setzen ausser dem unbrauchbarsten — die Ausgabe sah richtig aus.

Der zweite Fehler ist der gefaehrlichere, weil er nicht auffaellt: das
Gutachten bricht korrekt aussehend an der falschen Stelle ab.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lex_upsilon import GRADE_CREDIBILITY, _grade_of, _wahr  # noqa: E402

MODUL = ROOT / "corpus" / "lex" / "generated" / "verwaltungsakt.p2law"
GOVERNANCE = ROOT / "examples" / "ai_governance.p2law"


def _lauf(modul: pathlib.Path, *args: str) -> str:
    res = subprocess.run(
        [sys.executable, "-m", "examples.gutachten", str(modul), *args],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )
    return res.stdout


class WahrheitswertTest(unittest.TestCase):
    def test_true_und_false(self) -> None:
        self.assertTrue(_wahr(True))
        self.assertFalse(_wahr(False))

    def test_grade_a_bis_d_tragen(self) -> None:
        for g in ("A", "B", "C", "D"):
            with self.subTest(grade=g):
                self.assertTrue(_wahr(g))
                self.assertTrue(_wahr(f"Grade::{g}"))

    def test_grade_e_traegt_nicht(self) -> None:
        """Der Kern des ersten Fehlers."""
        self.assertFalse(_wahr("E"))
        self.assertFalse(_wahr("Grade::E"))

    def test_leerer_string_traegt_nicht(self) -> None:
        self.assertFalse(_wahr(""))

    def test_none_traegt_nicht(self) -> None:
        self.assertFalse(_wahr(None))

    def test_unbekannter_string_traegt_nicht(self) -> None:
        """Ein Tippfehler darf kein erfuellter Nachweis sein.

        Vor dem Fix galt jeder nicht-leere String als wahr — „regelungswirkung"
        statt „regelt_einzelfall_mit_aussenwirkung" haette getragen.
        """
        self.assertFalse(_wahr("regelungswirkung"))
        self.assertFalse(_wahr("Grade::X"))


class GradeOfTest(unittest.TestCase):
    def test_praefix_wird_abgeschnitten(self) -> None:
        self.assertEqual(_grade_of("Grade::B"), "B")

    def test_roher_buchstabe_bleibt(self) -> None:
        self.assertEqual(_grade_of("B"), "B")

    def test_nicht_grade_bleibt_unveraendert(self) -> None:
        self.assertEqual(_grade_of(True), True)
        self.assertEqual(_grade_of("irgendwas"), "irgendwas")

    def test_alle_grade_sind_bekannt(self) -> None:
        for g in "ABCDE":
            self.assertIn(g, GRADE_CREDIBILITY)


class CliTest(unittest.TestCase):
    """Ende zu Ende: die beiden Schreibweisen muessen dasselbe bewirken."""

    def test_grade_a_und_a_entscheiden_gleich(self) -> None:
        """Beide Schreibweisen muessen zur selben Entscheidung fuehren.

        Verglichen wird die **Entscheidung**, nicht der Volltext: das
        Gutachten gibt den uebergebenen Nachweis woertlich wieder („Grade::A"
        gegen „A"), und dieser Unterschied ist richtig so. Massgeblich ist, an
        welcher Stelle die Pruefung endet und mit welchem Code.
        """
        def entscheidung(text: str) -> str:
            for marker in ("Die Prüfung endet: **", "Abbruch bei Schritt "):
                if marker in text:
                    return text.split(marker, 1)[1].split("**", 1)[0][:80]
            return "vollstaendig"

        a = _lauf(MODUL, "--nachweis", "regelt_einzelfall_mit_aussenwirkung=Grade::A")
        b = _lauf(MODUL, "--nachweis", "regelt_einzelfall_mit_aussenwirkung=A")
        self.assertEqual(entscheidung(a), entscheidung(b))

    def test_grade_e_bricht_an_der_ersten_stufe_ab(self) -> None:
        out = _lauf(MODUL, "--nachweis", "regelt_einzelfall_mit_aussenwirkung=Grade::E")
        self.assertIn("KEIN_VERWALTUNGSAKT", out)
        self.assertNotIn("Alle geprüften Voraussetzungen liegen vor", out)

    def test_grade_a_kommt_weiter_als_grade_e(self) -> None:
        """Die Abstufung muss sichtbar sein — sonst ist die Semantik kaputt."""
        a = _lauf(MODUL, "--nachweis", "regelt_einzelfall_mit_aussenwirkung=Grade::A")
        e = _lauf(MODUL, "--nachweis", "regelt_einzelfall_mit_aussenwirkung=Grade::E")
        self.assertNotEqual(a, e)
        self.assertIn("Schritt 2", a)
        self.assertIn("Schritt 3", a)

    def test_min_grade_ok_erkennt_beide_schreibweisen(self) -> None:
        """`ai_governance` prueft `min_grade_ok(claim_grade)`.

        Mit `Grade::A` muss der Lauf weiterkommen als mit `Grade::E`; vor dem
        Fix waren beide gleich (beide brachen bei Schritt 5 ab).
        """
        a = _lauf(GOVERNANCE, "--nachweis", "claim_grade=Grade::A")
        e = _lauf(GOVERNANCE, "--nachweis", "claim_grade=Grade::E")
        self.assertNotEqual(a, e)
        self.assertIn("INSUFFICIENT_EVIDENCE", e)
        self.assertNotIn("INSUFFICIENT_EVIDENCE", a)


if __name__ == "__main__":
    unittest.main()
