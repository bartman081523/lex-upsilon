"""Fassungsstand aus den amtlichen `standangabe`-Feldern.

Der Punkt dieser Tests ist die **Grenze** der Aussage. Der Fassungsstand ist
kein `valid_from`: er nennt den Punkt, bis zu dem Aenderungen enthalten sind.
Wer daraus eine Epoche macht, erfindet eine Tatsache — genau der Fehler, den
`statute_epochs.json` vermeidet.

Zwei Fehler in meiner ersten Fassung, beide hier festgehalten:

1. Das Praefix „Zuletzt geändert" wurde mit „geaendert" verglichen und nie
   erkannt. Alle Aenderungsstaende fielen auf `sonstiges`.
2. Die Fundstellen-Regex verlangte „BGBl." — das im `standkommentar` gar nicht
   steht. Jede Fundstelle blieb leer.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.statute_versions import (  # noqa: E402
    Fassung,
    collect,
    parse_standangabe,
)


class StandangabeTest(unittest.TestCase):
    def test_aenderung_wird_erkannt(self) -> None:
        p = parse_standangabe("Zuletzt geändert durch Art. 1 G v. 22.3.2025 I Nr. 94")
        self.assertEqual(p["art"], "aenderung")
        self.assertEqual(p["datum"], "2025-03-22")
        self.assertEqual(p["aenderndes_organ"], "Art. 1 G")

    def test_neufassung_wird_erkannt_und_unterschieden(self) -> None:
        """Neufassung ist juristisch etwas anderes als Aenderung."""
        p = parse_standangabe("Neugefasst durch Bek. v. 2.1.2002 I 42, 2909; 2003, 738")
        self.assertEqual(p["art"], "neufassung")
        self.assertEqual(p["datum"], "2002-01-02")

    def test_buchstabenartikel_in_der_aenderung(self) -> None:
        p = parse_standangabe("Zuletzt geändert durch Art. 2c G v. 24.7.2026 I Nr. 228")
        self.assertEqual(p["datum"], "2026-07-24")
        self.assertEqual(p["aenderndes_organ"], "Art. 2c G")

    def test_verordnung_als_aenderndes_organ(self) -> None:
        p = parse_standangabe("Zuletzt geändert durch Art. 44 V v. 19.6.2020 I 1328")
        self.assertEqual(p["aenderndes_organ"], "Art. 44 V")

    def test_fundstelle_ohne_bgbl_praefix(self) -> None:
        """Der `standkommentar` nennt "I Nr. 94", nicht "BGBl. 2025 I Nr. 94"."""
        p = parse_standangabe("Zuletzt geändert durch Art. 1 G v. 22.3.2025 I Nr. 94")
        self.assertEqual(p["fundstelle"], "BGBl. I Nr. 94")

    def test_einstelliger_tag_und_monat(self) -> None:
        p = parse_standangabe("Neugefasst durch Bek. v. 2.1.2002 I 42")
        self.assertEqual(p["datum"], "2002-01-02")

    def test_leerer_stand_ergibt_unbekannt(self) -> None:
        p = parse_standangabe("")
        self.assertEqual(p["art"], "unbekannt")
        self.assertIsNone(p["datum"])

    def test_unmoegliches_datum_wird_verworfen(self) -> None:
        """31.2. gibt es nicht — lieber None als ein erfundenes Datum."""
        p = parse_standangabe("Zuletzt geändert durch Art. 1 G v. 31.2.2025 I Nr. 1")
        self.assertIsNone(p["datum"])

    def test_monat_13_wird_verworfen(self) -> None:
        p = parse_standangabe("Neugefasst durch Bek. v. 1.13.2002 I 42")
        self.assertIsNone(p["datum"])


class FassungTest(unittest.TestCase):
    def test_fassungsstand_ist_das_juengste_belegte_datum(self) -> None:
        f = Fassung(
            instrument_id="X", abbreviation="X",
            stammfassung="1990-01-01", neufassung="2002-01-02",
            letzte_aenderung="2025-03-22", fundstelle=None,
            standkommentar="", builddate="20260506174650", source_zip="x.zip",
        )
        self.assertEqual(f.fassungsstand, "2025-03-22")

    def test_nur_neufassung_zaehlt_wenn_keine_aenderung(self) -> None:
        f = Fassung(
            instrument_id="X", abbreviation="X",
            stammfassung="1990-01-01", neufassung="2014-02-27",
            letzte_aenderung=None, fundstelle=None,
            standkommentar="", builddate=None, source_zip="x.zip",
        )
        self.assertEqual(f.fassungsstand, "2014-02-27")

    def test_ohne_belegten_stand_gibt_es_keinen(self) -> None:
        """`stammfassung` ist NICHT der Fassungsstand — sie ist der Anfang."""
        f = Fassung(
            instrument_id="X", abbreviation="X",
            stammfassung="1896-08-18", neufassung=None,
            letzte_aenderung=None, fundstelle=None,
            standkommentar="", builddate="20260506174650", source_zip="x.zip",
        )
        self.assertIsNone(f.fassungsstand)

    def test_builddate_ist_kein_fassungsstand(self) -> None:
        """Das Abrufdatum darf nie als Geltungsdatum gelesen werden."""
        f = Fassung(
            instrument_id="X", abbreviation="X",
            stammfassung=None, neufassung=None, letzte_aenderung=None,
            fundstelle=None, standkommentar="",
            builddate="20260506174650", source_zip="x.zip",
        )
        self.assertIsNone(f.fassungsstand)
        self.assertNotEqual(f.fassungsstand, "2026-05-06")


class RohdatenTest(unittest.TestCase):
    """Gegen die echten Rohdaten, nicht gegen erfundene Beispiele."""

    def test_mehrere_instrumente_haben_einen_stand(self) -> None:
        fassungen = collect()
        self.assertGreater(len(fassungen), 20, "Testaufbau: zu wenige Rohdaten")
        mit_stand = [f for f in fassungen if f.fassungsstand]
        self.assertGreater(len(mit_stand), 20,
                           f"nur {len(mit_stand)} von {len(fassungen)} mit Fassungsstand")

    def test_gg_traegt_einen_belegten_stand(self) -> None:
        gg = [f for f in collect() if f.abbreviation == "GG"]
        self.assertEqual(len(gg), 1)
        self.assertIsNotNone(gg[0].fassungsstand)
        self.assertTrue(gg[0].standkommentar.startswith("Zuletzt geändert"))

    def test_jede_fundstelle_beginnt_mit_bgbl(self) -> None:
        for f in collect():
            if f.fundstelle:
                with self.subTest(instrument=f.abbreviation):
                    self.assertTrue(f.fundstelle.startswith("BGBl."), f.fundstelle)


if __name__ == "__main__":
    unittest.main()
