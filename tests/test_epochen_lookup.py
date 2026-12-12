"""Tests fuer den Epochen-Lookup in `corpus.kollisionsbericht`.

Der Kern: der Korpus fuehrt je Instrument **eine** Fassung, naemlich die
aktuelle. Bei mehreren Epochen ist das die juengste. Wer die erste nimmt,
vergleicht gegen eine Fassung, die der Korpus gar nicht enthaelt.

Der gefundene Fehler war genau das: SGB VIII hat zwei Epochen (1991 bis
2021-06-09 und ab 2021-06-10). `for ep in ...: break` nahm 1991, der Korpus
fuehrt aber 2021. Folge: alle 11 `lex posterior`-Entscheidungen zwischen FamFG
und SGB VIII kippten in die falsche Richtung — SGB VIII erschien aelter,
obwohl es juenger ist.
"""

from __future__ import annotations

import unittest

from corpus.kollisionsbericht import _valid_from


class EpochenLookupTest(unittest.TestCase):
    def test_juengste_epoche_gewinnt(self) -> None:
        epochs = [
            {"valid_from": "1991-01-01", "valid_until": "2021-06-09"},
            {"valid_from": "2021-06-10"},
        ]
        self.assertEqual(_valid_from(epochs), "2021-06-10")

    def test_reihenfolge_in_der_datei_ist_egal(self) -> None:
        # Die Epochenliste ist nicht garantiert sortiert; das Ergebnis darf
        # nicht davon abhaengen, welche Epoche zuerst dasteht.
        a = [{"valid_from": "1991-01-01"}, {"valid_from": "2021-06-10"}]
        b = list(reversed(a))
        self.assertEqual(_valid_from(a), _valid_from(b))

    def test_eine_epoche_wird_genommen(self) -> None:
        self.assertEqual(_valid_from([{"valid_from": "2009-09-01"}]), "2009-09-01")

    def test_leere_liste_ist_none(self) -> None:
        # Kein Datum statt eines erfundenen.
        self.assertIsNone(_valid_from([]))

    def test_epoche_ohne_datum_wird_uebersprungen(self) -> None:
        epochs = [{"valid_from": "2009-09-01"}, {"valid_from": None}, {}]
        self.assertEqual(_valid_from(epochs), "2009-09-01")

    def test_valid_until_wird_nicht_als_geltungsende_gelesen(self) -> None:
        # `valid_until` beendet eine Epoche der Epochenliste, nicht das
        # Instrument. Eine abgelaufene Epoche darf die juengere nicht verdraengen.
        epochs = [
            {"valid_from": "1991-01-01", "valid_until": "2021-06-09"},
            {"valid_from": "2021-06-10"},
        ]
        self.assertEqual(_valid_from(epochs), "2021-06-10")


class KorpusEpochenTest(unittest.TestCase):
    """Gegen die echte Epochendatei, nicht gegen ein Konstrukt."""

    def test_sgb_viii_hat_zwei_epochen_und_liefert_die_juengere(self) -> None:
        from corpus.kollisionsbericht import _load_epochs

        epochs = _load_epochs().get("SGB_VIII", [])
        self.assertEqual(len(epochs), 2)
        self.assertEqual(_valid_from(epochs), "2021-06-10")

    def test_famfg_ist_aelter_als_sgb_viii(self) -> None:
        # Die Richtung, die vor dem Fix falsch war.
        from corpus.kollisionsbericht import _load_epochs

        e = _load_epochs()
        famfg = _valid_from(e.get("FAMFG", []))
        sgb8 = _valid_from(e.get("SGB_VIII", []))
        self.assertIsNotNone(famfg)
        self.assertIsNotNone(sgb8)
        self.assertLess(famfg, sgb8)


if __name__ == "__main__":
    unittest.main()
