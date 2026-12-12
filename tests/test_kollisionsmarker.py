"""Tests fuer `corpus.kollisionsmarker`.

Der Kern dieser Tests ist die **Fehltreffer-Grenze**. Ein Marker, der
Verfahrensvoraussetzungen als Subsidiaritaet liest, produziert 105 falsche
Normen aus 106 Treffern — und eine Zahl, die 105-mal falsch ist, ist kein
Beleg, sondern ein Rauschgenerator. Diese Tests halten den Unterschied fest.
"""

from __future__ import annotations

import unittest

from corpus.kollisionsmarker import (
    ALLGEMEINE_MERKMALE,
    MARKER,
    SUBSIDIAERE_MERKMALE,
    by_norm,
    finde_marker,
    ist_subsidiaer,
    merkmale,
    staerkster,
)


def _index(text: str) -> dict:
    return by_norm(finde_marker("TEST_Norm", text))


class MaterialieSubsidiaritaetTest(unittest.TestCase):
    def test_milderes_mittel_wird_als_subsidiar_erkannt(self) -> None:
        text = (
            "Massnahmen, mit denen eine Trennung des Kindes von der elterlichen "
            "Familie verbunden ist, sind nur zulaessig, wenn der Gefahr nicht auf "
            "andere Weise, auch nicht durch oeffentliche Hilfen, begegnet werden kann."
        )
        self.assertTrue(ist_subsidiaer("TEST_Norm", _index(text)))

    def test_klage_zulaessigkeit_ist_keine_subsidiaritaet(self) -> None:
        # Der klassische Fehltreffer: eine Verfahrensvoraussetzung sagt nichts
        # ueber eine andere Norm, sondern ueber die Zulaessigkeit des Antrags.
        text = "Die Klage ist nur zulaessig, wenn ein Rechtsschutzbeduerfnis besteht."
        self.assertFalse(ist_subsidiaer("TEST_Norm", _index(text)))

    def test_nur_zulaessig_wenn_ohne_mildes_mittel_zaehlt_nicht(self) -> None:
        text = (
            "Die Beschwerde ist nur zulaessig, wenn sie innerhalb eines Monats "
            "eingelegt wird."
        )
        funde = finde_marker("TEST_Norm", text)
        self.assertFalse([f for f in funde if f.marker == "nur_zulaessig_wenn"])

    def test_anderweitig_abgeholfen_ist_mildes_mittel(self) -> None:
        text = (
            "Eine Unterbringung ist nur zulaessig, wenn der Gefahr nicht "
            "anderweitig abgeholfen werden kann."
        )
        self.assertTrue(ist_subsidiaer("TEST_Norm", _index(text)))


class RichtungsTest(unittest.TestCase):
    def test_geht_vor_traegt_keine_richtung(self) -> None:
        # Alle 13 Treffer im Korpus sind Pflichten-, Taetigkeits- oder
        # Versicherungsrang oder eine Verfahrensbeschreibung. Wer hier
        # `vorrang` setzt, behauptet einen Normrang, den der Satz nicht nennt.
        text = "Die Verpflichtung des Vaters geht der Verpflichtung der Verwandten vor."
        funde = finde_marker("TEST_Norm", text)
        vor = [f for f in funde if f.marker == "geht_vor"]
        self.assertEqual(len(vor), 1)
        self.assertIsNone(vor[0].richtung)

    def test_geht_vor_ist_kein_subsidiaritaetsmarker(self) -> None:
        text = "Die Taetigkeit als Richter geht der Taetigkeit als Hochschullehrer vor."
        self.assertFalse(ist_subsidiaer("TEST_Norm", _index(text)))

    def test_tritt_zurueck_traegt_richtung(self) -> None:
        text = "Diese Vorschrift tritt zurueck, soweit das Bundesrecht abschliessend regelt."
        funde = finde_marker("TEST_Norm", text)
        zurueck = [f for f in funde if f.marker == "tritt_zurueck"]
        self.assertEqual(len(zurueck), 1)
        self.assertEqual(zurueck[0].richtung, "subsidiar")

    def test_geht_vor_hat_geringeren_rang_als_subsidiaritaet(self) -> None:
        subsidiar = next(m for m in MARKER if m.name == "nur_zulaessig_wenn")
        vor = next(m for m in MARKER if m.name == "geht_vor")
        self.assertGreater(subsidiar.rang, vor.rang)


class MerkmalsTest(unittest.TestCase):
    def test_subsidiaere_merkmale_sind_echte_obermenge(self) -> None:
        # Eine fruehere Fassung setzte ("subsidiaer",) gegen die leere Menge.
        # Das ist keine Obermenge, sondern ein einseitiges Merkmal.
        self.assertTrue(set(SUBSIDIAERE_MERKMALE) > set(ALLGEMEINE_MERKMALE))

    def test_allgemeine_norm_bekommt_tatbestand(self) -> None:
        index = _index("Jeder hat das Recht auf freie Entfaltung.")
        self.assertEqual(merkmale("TEST_Norm", index), ALLGEMEINE_MERKMALE)

    def test_unbekannte_norm_bekommt_nicht_die_leere_menge(self) -> None:
        # Die leere Menge waere mit nichts vergleichbar; sie wuerde jede
        # Spezialitaetspruefung stillschweigend scheitern lassen.
        self.assertEqual(merkmale("GIBT_ES_NICHT", {}), ALLGEMEINE_MERKMALE)

    def test_subsidiaere_norm_bekommt_beide_merkmale(self) -> None:
        text = (
            "Die Unterbringung ist nur zulaessig, wenn der Gefahr nicht auf "
            "andere Weise begegnet werden kann."
        )
        self.assertEqual(merkmale("TEST_Norm", _index(text)), SUBSIDIAERE_MERKMALE)


class StaerksterTest(unittest.TestCase):
    def test_staerkster_waehlt_hoechsten_rang(self) -> None:
        text = (
            "Die Klage ist nur zulaessig, wenn der Gefahr nicht auf andere Weise "
            "begegnet werden kann. Im uebrigen gilt die allgemeine Regel."
        )
        f = staerkster(finde_marker("TEST_Norm", text))
        self.assertIsNotNone(f)
        self.assertEqual(f.marker, "nur_zulaessig_wenn")

    def test_staerkster_ohne_funde_ist_none(self) -> None:
        self.assertIsNone(staerkster([]))

    def test_staerkster_ist_deterministisch(self) -> None:
        text = "Unbeschadet des § 2 gilt nichts. Im uebrigen bleibt es dabei."
        funde = finde_marker("TEST_Norm", text)
        self.assertEqual(staerkster(funde), staerkster(list(reversed(funde))))


class SatztrennungTest(unittest.TestCase):
    def test_marker_wird_pro_satz_gefunden(self) -> None:
        text = "Satz eins. Die Norm gilt nicht, soweit nichts anderes bestimmt ist."
        funde = finde_marker("TEST_Norm", text)
        self.assertTrue(any(f.marker == "gilt_nicht" for f in funde))

    def test_leerer_text_liefert_keine_funde(self) -> None:
        self.assertEqual(finde_marker("TEST_Norm", ""), [])

    def test_textstelle_ist_begrenzt(self) -> None:
        text = "Die Norm gilt nicht " + "x" * 500 + "."
        for f in finde_marker("TEST_Norm", text):
            self.assertLessEqual(len(f.textstelle), 220)


if __name__ == "__main__":
    unittest.main()
