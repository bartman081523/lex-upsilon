"""Tests fuer `corpus.belegnaehe`.

Der Kern: die Zahl misst, wie nah ein Stufensatz am Normtext steht. Zwei
Fehler sind hier leichter zu machen als die Messung selbst — beide sind
passiert und beide sind hier festgehalten:

1. **Flexion statt Inhalt**: ohne Stamm-Normalisierung fiel der Anteil von
   18,4 % auf 6,4 %. Das Wort „eingebracht" steht nicht in „eingebrachten".
2. **Filter statt Befund**: eine Satztrennung, die Saetze unter 20 Zeichen
   verwarf, meldete fuer Art. 31 GG „kein Satz gefunden" — der Auszug hat
   genau einen Satz, und der ist kurz.
"""

from __future__ import annotations

import unittest

from corpus.belegnaehe import (
    SCHWELLE,
    belegnaehe,
    pruefe,
    traegender_satz,
)


class BelegnaeheTest(unittest.TestCase):
    def test_wortgleich_ist_eins(self) -> None:
        self.assertEqual(
            belegnaehe("Bundesrecht bricht Landesrecht", "Bundesrecht bricht Landesrecht."),
            1.0,
        )

    def test_flexion_wird_ueberbrueckt(self) -> None:
        # Der Grund fuer die Stamm-Normalisierung: sonst misst der Vergleich
        # die Endung, nicht das Wort.
        wert = belegnaehe(
            "Der Entwurf ist eingebracht",
            "Gesetzesvorlagen werden eingebrachten Organen zugeleitet.",
        )
        self.assertGreater(wert, 0.0)

    def test_fremder_text_ist_null(self) -> None:
        self.assertEqual(
            belegnaehe("Die Todesstrafe ist abgeschafft", "Der Bundesrat waehlt seinen Praesidenten."),
            0.0,
        )

    def test_leerer_ask_ist_null(self) -> None:
        self.assertEqual(belegnaehe("", "Bundesrecht bricht Landesrecht."), 0.0)

    def test_fuellwoerter_zaehlen_nicht(self) -> None:
        # "durch", "wurde", "nicht" sind in jedem Normtext. Wuerden sie zaehlen,
        # naeherte sich jede Paraphrase der Schwelle, ohne etwas zu belegen.
        self.assertEqual(
            belegnaehe("durch wurde nicht", "durch wurde nicht"), 0.0
        )


class TraegenderSatzTest(unittest.TestCase):
    def test_kurzer_einsaetziger_auszug_wird_gefunden(self) -> None:
        # Art. 31 GG: ein Satz, 40 Zeichen. Eine Filterung auf >20 Zeichen
        # liess ihn durch, eine auf laengere Saetze nicht — der Befund war
        # dann ein Artefakt.
        wert, satz = traegender_satz(
            "Bundesrecht bricht Landesrecht", "[Auszug] Bundesrecht bricht Landesrecht."
        )
        self.assertGreaterEqual(wert, SCHWELLE)
        self.assertIn("Bundesrecht", satz)

    def test_mehrsaetziger_auszug_waehlt_den_besten(self) -> None:
        text = (
            "[Auszug] (1) Der Bundesrat waehlt seinen Praesidenten auf ein Jahr. "
            "(2) Die Todesstrafe ist abgeschafft."
        )
        wert, satz = traegender_satz("Die Todesstrafe ist abgeschafft", text)
        self.assertGreaterEqual(wert, SCHWELLE)
        self.assertIn("Todesstrafe", satz)

    def test_ohne_treffer_ist_null_und_leer(self) -> None:
        wert, satz = traegender_satz("Voellig anderes Thema hier", "Bundesrecht bricht Landesrecht.")
        self.assertEqual(wert, 0.0)
        self.assertEqual(satz, "")


class KorpusTest(unittest.TestCase):
    """Gegen das echte Schema, nicht gegen ein Konstrukt."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ergebnis = pruefe()

    def test_keine_ankerluecke(self) -> None:
        """Jede Stufennorm steht als Anker im Modul.

        Acht Faelle gab es: GG_Art_61, VWVFG_Sec_37, GRCH_Art_51, GG_Art_93,
        GG_Art_45c, GG_Art_87d, GG_Art_89, GG_Art_28. Alle im Korpus
        vorhanden, nur nicht in target_norms.
        """
        self.assertEqual(self.ergebnis["ankerluecken"], [])

    def test_jede_stufennorm_hat_text(self) -> None:
        self.assertEqual(self.ergebnis["ohne_normtext"], [])

    def test_zahlen_sind_konsistent(self) -> None:
        e = self.ergebnis
        self.assertLessEqual(e["verankert"], e["stufen"])
        self.assertLessEqual(e["satz_verankert"], e["stufen"])
        self.assertEqual(
            e["verankert"] + len(e["wortlautluecken"]),
            e["stufen"],
            "verankert + Luecken muss die Stufenzahl ergeben",
        )

    def test_anteil_ist_nicht_erfunden_hoch(self) -> None:
        # Die Zahl ist ein Befund, kein Erfolgsausweis. Wenn sie ueber 60 %
        # steigt, ist entweder das Schema umgeschrieben worden oder die
        # Messung zu grosszuegig — beides gehoert geprueft, nicht gefeiert.
        self.assertLess(self.ergebnis["anteil_verankert"], 0.6)

    def test_volltext_ist_mindestens_so_gut_wie_der_auszug(self) -> None:
        """Der Auszug ist eine Teilmenge des Volltexts — nie mehr Beleg.

        Der Test haelt die Richtung der Korrektur fest: eine fruehere Fassung
        maß gegen den 190-Zeichen-Auszug und meldete 16,7 %; im Volltext sind
        es 32,3 %. Wuerde die Auszugsmessung jemals hoeher liegen, waere der
        Auszug kein Auszug mehr.
        """
        e = self.ergebnis
        self.assertLessEqual(e["auszug_verankert"], e["verankert"])
        self.assertLessEqual(e["auszug_satz_verankert"], e["satz_verankert"])

    def test_differenz_ist_ausgewiesen(self) -> None:
        """Die verlorenen Stufen werden gezaehlt, nicht nur erwaehnt."""
        e = self.ergebnis
        self.assertEqual(
            e["satz_verankert"] - e["auszug_satz_verankert"], e["nur_im_volltext"]
        )
        self.assertGreater(e["nur_im_volltext"], 0, "Testaufbau: kein Auszugsverlust")

    def test_anteile_sind_aus_den_zaehlern_abgeleitet(self) -> None:
        e = self.ergebnis
        self.assertAlmostEqual(e["satz_anteil"], e["satz_verankert"] / e["stufen"], places=3)
        self.assertAlmostEqual(
            e["auszug_satz_anteil"], e["auszug_satz_verankert"] / e["stufen"], places=3
        )


if __name__ == "__main__":
    unittest.main()
