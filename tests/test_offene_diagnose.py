"""Tests fuer `corpus.kollisionsbericht.offene_diagnose`.

Der Anlass ist eine Zahl, die zu gross war: 448 Paare galten als
"unentschieden", und das liest sich wie ein Pruefungsmangel. 324 davon stehen
im **selben Gesetz**. Dort entscheidet `lex posterior` nicht, weil
`statute_epochs.json` ein Datum je Instrument fuehrt — beide Normen bekommen
dasselbe `valid_from`, und "aelter/juenger" ist nicht bestimmbar.

Was hier festgehalten wird:

1. Die Aufteilung summiert sich exakt auf die Zahl der offenen Paare. Kein
   Paar darf in keiner Schublade landen und keines in zweien.
2. Ein Paar im selben Instrument landet in `gleiches_instrument` — auch dann,
   wenn beide ein Datum haetten. Das ist der Kern: der Grund ist die
   Aufloesung der Epochentabelle, nicht ein fehlendes Datum.
3. Ein Paar mit verschiedenen Instrumenten, gleichem Rang und einem fehlenden
   Datum landet in `ohne_datum` — und das ist die schliessbare Luecke.
4. Rangverschieden oder unbekannt ist ein **eigener** Grund. Eine fruehere
   Fassung verglich zwei `canonical_rank`-Namen statt ihrer Zahlen und schob
   damit 73 ranggleiche Paare nach `sonstiges`.
"""

from __future__ import annotations

import unittest

from corpus.kollisionsbericht import _instrument_of, offene_diagnose
from corpus.kollisionsregeln import Kollision, NormRef


def _kollision(a: NormRef, b: NormRef) -> Kollision:
    return Kollision(
        a=a, b=b, regel="unentschieden", gewinner=None,
        begruendung="Testfall.", alternativen=(),
    )


class HilfsfunktionenTest(unittest.TestCase):
    def test_instrument_praefix_artikel(self) -> None:
        self.assertEqual(_instrument_of("GG_Art_6"), "GG")

    def test_instrument_praefix_paragraf(self) -> None:
        self.assertEqual(_instrument_of("BGB_FAM_Sec_1666a"), "BGB_FAM")

    def test_instrument_praefix_ohne_nummer(self) -> None:
        self.assertEqual(_instrument_of("ETWAS_ANDERES"), "ETWAS_ANDERES")


class AufteilungTest(unittest.TestCase):
    def test_alle_schubladen_summe_ist_die_zahl_der_offenen(self) -> None:
        refs = {
            "GG_Art_1": NormRef("GG_Art_1", "constitutional", "1949-05-24"),
            "GG_Art_2": NormRef("GG_Art_2", "constitutional", "1949-05-24"),
            "BGB_FAM_Sec_1666": NormRef("BGB_FAM_Sec_1666", "federal_statute"),
            "FAMFG_Sec_159": NormRef("FAMFG_Sec_159", "federal_statute"),
            "GG_Art_79": NormRef("GG_Art_79", "constitutional", "1949-05-24"),
            "VWVFG_Sec_35": NormRef("VWVFG_Sec_35", ""),
        }
        kollisionen = [
            _kollision(refs["GG_Art_1"], refs["GG_Art_2"]),          # gleiches Instrument
            _kollision(refs["BGB_FAM_Sec_1666"], refs["FAMFG_Sec_159"]),  # ohne Datum
            _kollision(refs["GG_Art_79"], refs["VWVFG_Sec_35"]),      # Rang unbekannt
        ]
        d = offene_diagnose(refs, kollisionen)
        self.assertEqual(d["gesamt"], 3)
        self.assertEqual(
            d["gleiches_instrument"] + d["ohne_datum"] + d["ohne_merkmale"]
            + d["rang_offen"] + d["sonstiges"],
            d["gesamt"],
        )

    def test_gleiches_instrument_trotz_datum(self) -> None:
        """Der Grund ist die Epochentabelle, nicht ein fehlendes Datum.

        Beide Normen tragen dasselbe `valid_from` — genau das macht
        `lex posterior` blind. Wuerde der Fall nach `ohne_datum` rutschen,
        waere die Diagnose falsch: es fehlt nichts, es ist zu grob.
        """
        refs = {
            "GG_Art_1": NormRef("GG_Art_1", "constitutional", "1949-05-24"),
            "GG_Art_2": NormRef("GG_Art_2", "constitutional", "1949-05-24"),
        }
        d = offene_diagnose(refs, [_kollision(refs["GG_Art_1"], refs["GG_Art_2"])])
        self.assertEqual(d["gleiches_instrument"], 1)
        self.assertEqual(d["ohne_datum"], 0)

    def test_fehlt_ein_datum_ist_es_die_schliessbare_luecke(self) -> None:
        refs = {
            "BGB_FAM_Sec_1666": NormRef("BGB_FAM_Sec_1666", "federal_statute"),
            "FAMFG_Sec_159": NormRef("FAMFG_Sec_159", "federal_statute", "2009-09-01"),
        }
        d = offene_diagnose(
            refs, [_kollision(refs["BGB_FAM_Sec_1666"], refs["FAMFG_Sec_159"])]
        )
        self.assertEqual(d["ohne_datum"], 1)
        self.assertEqual(d["ohne_datum_paare"], [(("BGB_FAM", "FAMFG"), 1)])

    def test_rangverschieden_ist_ein_eigener_grund(self) -> None:
        """Nicht `sonstiges`: der Leser soll den Grund sehen."""
        refs = {
            "GG_Art_1": NormRef("GG_Art_1", "constitutional", "1949-05-24"),
            "VWVFG_Sec_35": NormRef("VWVFG_Sec_35", "federal_statute", "1977-01-01"),
        }
        d = offene_diagnose(refs, [_kollision(refs["GG_Art_1"], refs["VWVFG_Sec_35"])])
        self.assertEqual(d["rang_offen"], 1)
        self.assertEqual(d["sonstiges"], 0)

    def test_entschiedene_paare_zaehlen_nicht(self) -> None:
        a = NormRef("GG_Art_1", "constitutional", "1949-05-24")
        b = NormRef("GG_Art_2", "constitutional", "1949-05-24")
        entschieden = Kollision(
            a=a, b=b, regel="lex superior", gewinner=a.norm_id,
            begruendung="Testfall.", alternativen=(),
        )
        d = offene_diagnose({a.norm_id: a, b.norm_id: b}, [entschieden])
        self.assertEqual(d["gesamt"], 0)


class KorpusTest(unittest.TestCase):
    """Gegen den echten Korpus: die Diagnose muss die Berichtszahl treffen."""

    @classmethod
    def setUpClass(cls) -> None:
        from corpus.kollisionsbericht import analyze
        from corpus.loader import build_full_legal_context

        cls.context = build_full_legal_context()
        cls.ergebnis = analyze(cls.context, mit_markern=True)

    def test_summe_trifft_die_berichtszahl(self) -> None:
        d = self.ergebnis["diagnose"]
        self.assertEqual(d["gesamt"], self.ergebnis["nach_regel"]["unentschieden"])

    def test_mehrheit_steht_im_selben_gesetz(self) -> None:
        """Der Befund, nicht die Summe: ueber die Haelfte ist derselbe Traeger.

        Steigt dieser Anteil weiter, heisst das: das Modell sieht immer mehr
        Paare, fuer die es keine Zeitaufloesung hat. Faellt er, wurde die
        Epochentabelle breiter — dann gehoert die Zahl neu berichtet.
        """
        d = self.ergebnis["diagnose"]
        self.assertGreater(d["gleiches_instrument"], d["gesamt"] * 0.5)

    def test_ohne_datum_ist_klein_und_benannt(self) -> None:
        d = self.ergebnis["diagnose"]
        self.assertGreater(d["ohne_datum"], 0)
        self.assertLess(d["ohne_datum"], d["gesamt"] * 0.5)
        self.assertTrue(d["ohne_datum_paare"], "die Paare muessen benannt sein")

    def test_sonstiges_bleibt_leer_oder_klein(self) -> None:
        """`sonstiges` ist die Restmenge. Waechst sie, fehlt eine Kategorie.

        Eine fruehere Fassung schob 73 ranggleiche Paare hierher, weil
        `canonical_rank` Namen und keine Zahlen liefert.
        """
        d = self.ergebnis["diagnose"]
        self.assertLessEqual(d["sonstiges"], 5)


if __name__ == "__main__":
    unittest.main()
