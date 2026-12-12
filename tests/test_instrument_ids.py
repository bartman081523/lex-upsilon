"""Tests fuer `corpus.instrument_ids`.

Der Fehler, den diese Tests festhalten, ist ein reiner Zuordnungsfehler:
derselbe Gegenstand hat zwei Namen, und 16 von 28 Fassungsstaenden waren
unter ihrem Korpus-Namen nicht auffindbar. Das ist keine Luecke im Bestand,
sondern ein fehlender Verweis — und der Unterschied zaehlt.
"""

from __future__ import annotations

import unittest

from corpus.instrument_ids import (
    VERSIONS_TO_KORPUS,
    fassungsstand,
    korpus_id,
    versions_id,
)
from corpus.statute_excerpt import _corpus


class AliasTest(unittest.TestCase):
    def test_sgb_arabisch_auf_roemisch(self) -> None:
        self.assertEqual(korpus_id("SGB_8"), "SGB_VIII")
        self.assertEqual(korpus_id("SGB_12"), "SGB_XII")

    def test_bgb_ist_im_korpus_nur_buch_4(self) -> None:
        # Der Korpus fuehrt Familienrecht, nicht das ganze BGB. Der Alias
        # sagt das; eine automatische Normalisierung wuerde es verschweigen.
        self.assertEqual(korpus_id("BGB"), "BGB_FAM")

    def test_jahresangabe_ist_keine_nummer(self) -> None:
        self.assertEqual(korpus_id("SGB_9_2018"), "SGB_IX")
        self.assertEqual(korpus_id("GKG_2004"), "GKG")

    def test_umbenanntes_gesetz_findet_seinen_stand(self) -> None:
        # TTDSG heisst seit 2024 TDDDG. Der Korpus fuehrt den neuen Namen,
        # das BMJ-XML den alten.
        self.assertEqual(korpus_id("TTDSG"), "TDDDG")

    def test_unbekannte_id_bleibt_unveraendert(self) -> None:
        self.assertEqual(korpus_id("VOELLIG_NEU"), "VOELLIG_NEU")

    def test_rueckrichtung(self) -> None:
        self.assertEqual(versions_id("SGB_VIII"), "SGB_8")
        self.assertEqual(versions_id("BGB_FAM"), "BGB")

    def test_identische_namen_werden_erkannt(self) -> None:
        # Die meisten Instrumente heissen in beiden Raeumen gleich. Eine
        # fruehere Fassung suchte nur in der Alias-Tabelle und lieferte
        # deshalb None fuer GG und FAMFG — der Stand war da, die Bruecke
        # fand ihn nicht.
        self.assertEqual(versions_id("GG"), "GG")
        self.assertEqual(versions_id("FAMFG"), "FAMFG")

    def test_echt_unbekannt_ist_none(self) -> None:
        self.assertIsNone(versions_id("GIBT_ES_NICHT"))


class FassungsstandTest(unittest.TestCase):
    def test_sgb_viii_hat_einen_stand(self) -> None:
        f = fassungsstand("SGB_VIII")
        self.assertIsNotNone(f)
        self.assertEqual(f.fassungsstand, "2012-09-11")

    def test_bgb_fam_hat_einen_stand(self) -> None:
        f = fassungsstand("BGB_FAM")
        self.assertIsNotNone(f)
        self.assertEqual(f.fassungsstand, "2002-01-02")

    def test_emrk_hat_keinen_stand_und_sagt_das(self) -> None:
        # Die EMRK kommt aus einem CoE-PDF, nicht aus BMJ-XML. Kein Stand
        # ist hier die Wahrheit, kein Fehler.
        self.assertIsNone(fassungsstand("EMRK"))

    def test_unbekanntes_instrument_ist_none(self) -> None:
        self.assertIsNone(fassungsstand("GIBT_ES_NICHT"))

    def test_mehr_instrumente_erreichbar_als_vor_der_bruecke(self) -> None:
        """Die Gegenprobe: die Bruecke muss mehr finden als der Rohbestand.

        Vorher waren 12 von 59 Korpus-Instrumenten erreichbar, weil die IDs
        nicht uebereinstimmten. Jetzt muessen es deutlich mehr sein.
        """
        pref = sorted({n.split("_Art_")[0].split("_Sec_")[0] for n in _corpus()})
        mit = [p for p in pref if fassungsstand(p)]
        self.assertGreaterEqual(len(mit), 27, f"nur {len(mit)} erreichbar")

    def test_kein_alias_zeigt_ins_leere(self) -> None:
        """Jedes Alias-Ziel muss ein Korpus-Praefix sein.

        Ein Tippfehler in der Tabelle wuerde einen Fassungsstand an eine
        Norm haengen, die es nicht gibt — und niemand merkte es, weil
        `fassungsstand()` fuer beide Faelle None liefert.
        """
        pref = {n.split("_Art_")[0].split("_Sec_")[0] for n in _corpus()}
        for quelle, ziel in VERSIONS_TO_KORPUS.items():
            with self.subTest(quelle=quelle):
                self.assertIn(ziel, pref, f"{quelle} -> {ziel} ist kein Korpus-Praefix")


if __name__ == "__main__":
    unittest.main()
