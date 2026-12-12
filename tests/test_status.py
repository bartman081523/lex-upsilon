"""Tests fuer `corpus.status`.

Der Statusbericht fuehrt Zahlen aus sechs Berichten zusammen. Der Fehler, den
diese Tests verhindern, ist der gefaehrlichste in einem Aggregat: eine Zahl
wird der falschen Groesse zugeordnet. Genau das passierte — 47 von 282 wurden
als 19,1 % ausgegeben statt als 16,7 %, weil der Anteil der Belegnaehe
ueber den ganzen Auszug mit dem Anteil der Stufen mit tragendem Satz
verwechselt wurde.
"""

from __future__ import annotations

import unittest

from corpus.status import render, sammle


class SammlungTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = sammle()

    def test_korpus_ist_gefuellt(self) -> None:
        self.assertGreater(self.s["korpus"]["normen"], 8000)
        self.assertGreater(self.s["korpus"]["instrumente"], 40)

    def test_jede_messung_hat_einen_wert(self) -> None:
        for teil in ("korpus", "abdeckung", "fassungen", "epochen", "belegnaehe", "module"):
            with self.subTest(teil=teil):
                self.assertTrue(self.s[teil], f"{teil} ist leer")

    def test_kollisionen_werden_gelesen_nicht_gerechnet(self) -> None:
        # Der Bericht wird aus dem Markdown gelesen. Fehlt die Datei, ist das
        # Ergebnis leer — und der Status sagt "?", statt eine Zahl zu erfinden.
        ko = self.s["kollisionen"]
        if ko:
            self.assertIn("lex superior", ko)
            self.assertIsInstance(ko["lex superior"], int)


class ZahlenTest(unittest.TestCase):
    """Die Zuordnung der Zahlen. Hier sass der Fehler."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.s = sammle()
        cls.text = render(cls.s)

    def test_satz_anteil_passt_zu_satz_verankert(self) -> None:
        b = self.s["belegnaehe"]
        erwartet = b["satz_verankert"] / b["stufen"]
        self.assertAlmostEqual(b["satz_anteil"], erwartet, places=3)

    def test_satz_anteil_und_beleganteil_sind_getrennt(self) -> None:
        # Zwei verschiedene Groessen. Sie duerfen nicht derselbe Wert sein,
        # ausser die Messung ist kaputt.
        b = self.s["belegnaehe"]
        self.assertNotEqual(b["anteil"], b["satz_anteil"])

    def test_ausgabe_nennt_den_satz_anteil(self) -> None:
        b = self.s["belegnaehe"]
        erwartet = f"{b['satz_anteil']:.1%}"
        self.assertIn(erwartet, self.text)

    def test_fassungen_erreichbar_nicht_groesser_als_bestand(self) -> None:
        f = self.s["fassungen"]
        self.assertLessEqual(f["erreichbar"], f["korpus_instrumente"])
        self.assertEqual(f["ohne"], f["korpus_instrumente"] - f["erreichbar"])


class AusgabeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = render(sammle())

    def test_nennt_die_offenen_punkte(self) -> None:
        for punkt in ("4.1", "4.2", "4.3", "4.4", "4.5"):
            with self.subTest(punkt=punkt):
                self.assertIn(punkt, self.text)

    def test_nennt_die_grenze_der_tests(self) -> None:
        # Der Bericht darf nicht suggerieren, gruene Tests seien ein
        # juristisches Urteil.
        self.assertIn("keine ueber Recht", self.text)

    def test_ist_deterministisch(self) -> None:
        self.assertEqual(render(sammle()), render(sammle()))


if __name__ == "__main__":
    unittest.main()
