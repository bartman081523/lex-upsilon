"""Fassungspruefung: falsifiziert die Korpusfassung die zitierte Fassung?

Der Test haelt die Grenze der Aussage fest. Ein Fassungsstand, der nach dem
Entscheidungsdatum liegt, belegt **nicht**, welche Norm sich geaendert hat — nur,
dass es nicht dieselbe Fassung ist. Wer mehr behauptet, behauptet mehr, als
zwei Daten tragen.

Drei Fehler in meiner ersten Fassung, alle hier festgehalten:

1. EMRK fehlte in der Zuordnungstabelle — 14 Entscheidungen galten als
   „Instrument ohne Fassungsstand", obwohl das Instrument im Korpus ist.
2. Nackte EGMR-Artikelnummern (`8`, `6-1`, `P1-1`) wurden nicht als EMRK
   gelesen. Sie sind nur im Kontext des Spruchkoerpers lesbar.
3. Kombinationen wie `14+P1-1` (Art. 14 i.V.m. Protokoll 1) fielen durch.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.fassungspruefung import (  # noqa: E402
    check,
    instrument_from_citation,
    render,
)
from corpus.statute_versions import Fassung  # noqa: E402


def _fassung(inst: str, stand: str) -> Fassung:
    return Fassung(
        instrument_id=inst, abbreviation=inst,
        stammfassung=None, neufassung=None, letzte_aenderung=stand,
        fundstelle="BGBl. I Nr. 1", standkommentar="",
        builddate="20260506174650", source_zip="x.zip",
    )


def _context(cases, articles=None):
    return {
        "all_cases_by_id": {c["id"]: c for c in cases},
        "articles_by_id": articles or {},
    }


class ZuordnungTest(unittest.TestCase):
    def test_verfassungsrecht(self) -> None:
        self.assertEqual(instrument_from_citation("Art. 6 Abs. 3 GG"), "GG")

    def test_paragraph_mit_mehrteiliger_abkuerzung(self) -> None:
        self.assertEqual(instrument_from_citation("§ 8a SGB VIII"), "SGB_8")
        self.assertEqual(instrument_from_citation("§ 42 SGB IX"), "SGB_9_2018")

    def test_emrk_mit_instrument(self) -> None:
        self.assertEqual(instrument_from_citation("Art. 8 EMRK", "EGMR"), "EMRK")

    def test_nackte_nummer_nur_im_egmr_kontext(self) -> None:
        """Ohne Spruchkoerper waere „8" irgendetwas."""
        self.assertEqual(instrument_from_citation("8", "EGMR"), "EMRK")
        self.assertEqual(instrument_from_citation("8-1", "EGMR"), "EMRK")
        self.assertIsNone(instrument_from_citation("8", "BGH"))

    def test_egmr_kombination_mit_protokoll(self) -> None:
        self.assertEqual(instrument_from_citation("14+P1-1", "EGMR"), "EMRK")

    def test_unbrk_wird_zu_crpd(self) -> None:
        self.assertEqual(instrument_from_citation("Art 25 UN-BRK", "BGH"), "CRPD")

    def test_unbekannt_ist_none(self) -> None:
        self.assertIsNone(instrument_from_citation("irgendwas"))
        self.assertIsNone(instrument_from_citation(""))


class FalsifikationTest(unittest.TestCase):
    def test_juengere_fassung_falsifiziert(self) -> None:
        ctx = _context([{
            "id": "C1", "court": "BVerfG", "file_number": "1 BvR 1/20",
            "decision_date": "2020-01-01", "cited_norms": ["Art. 6 Abs. 3 GG"],
        }])
        r = check(ctx, {"GG": _fassung("GG", "2025-03-22")})
        self.assertEqual(r["statistik"]["falsifiziert"], 1)
        self.assertEqual(len(r["falsifiziert"]), 1)
        befund = r["falsifiziert"][0]["instrumente"][0]
        self.assertEqual(befund["befund"], "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG")
        self.assertGreater(befund["abstand_tage"], 0)

    def test_aeltere_fassung_passt(self) -> None:
        ctx = _context([{
            "id": "C1", "court": "BVerfG", "file_number": "1 BvR 1/26",
            "decision_date": "2026-01-01", "cited_norms": ["Art. 6 Abs. 3 GG"],
        }])
        r = check(ctx, {"GG": _fassung("GG", "2025-03-22")})
        self.assertEqual(r["statistik"]["fassung_passt"], 1)
        self.assertEqual(r["statistik"]["falsifiziert"], 0)

    def test_gleiches_datum_passt(self) -> None:
        ctx = _context([{
            "id": "C1", "court": "BVerfG", "file_number": "x",
            "decision_date": "2025-03-22", "cited_norms": ["Art. 1 GG"],
        }])
        r = check(ctx, {"GG": _fassung("GG", "2025-03-22")})
        self.assertEqual(r["statistik"]["fassung_passt"], 1)

    def test_instrument_ohne_stand_wird_gezaehlt_nicht_uebergangen(self) -> None:
        ctx = _context([{
            "id": "C1", "court": "BVerfG", "file_number": "x",
            "decision_date": "2020-01-01", "cited_norms": ["Art. 6 Abs. 3 GG"],
        }])
        r = check(ctx, {})
        self.assertEqual(r["statistik"]["instrument_ohne_fassungsstand"], 1)
        self.assertEqual(r["statistik"]["falsifiziert"], 0)

    def test_ohne_datum_wird_nicht_geprueft(self) -> None:
        ctx = _context([{
            "id": "C1", "court": "BVerfG", "file_number": "x",
            "decision_date": "", "cited_norms": ["Art. 6 Abs. 3 GG"],
        }])
        r = check(ctx, {"GG": _fassung("GG", "2025-03-22")})
        self.assertEqual(r["statistik"]["ohne_datum_oder_zitat"], 1)

    def test_unaufloesbares_zitat_wird_gezaehlt(self) -> None:
        ctx = _context([{
            "id": "C1", "court": "BVerfG", "file_number": "x",
            "decision_date": "2020-01-01", "cited_norms": ["irgendwas"],
        }])
        r = check(ctx, {})
        self.assertEqual(r["statistik"]["zitat_ohne_instrument"], 1)


class AusgabeTest(unittest.TestCase):
    def _ergebnis(self, falsifiziert=0, passt=0):
        return {
            "statistik": {"geprueft": 1, "falsifiziert": falsifiziert,
                          "fassung_passt": passt,
                          "instrument_ohne_fassungsstand": 0,
                          "zitat_ohne_instrument": 0},
            "falsifiziert": [], "offen": [],
            "entscheidungen": 1, "instrumente_mit_stand": 1,
        }

    def test_ausgabe_nennt_die_grenze(self) -> None:
        """Die Ausgabe darf nicht behaupten, welche Norm sich geaendert hat."""
        text = render(self._ergebnis())
        self.assertIn("Falsifikation der Fassungsgleichheit", text)
        self.assertIn("keine Aussage", text)

    def test_ausgabe_zaehlt_beide_seiten(self) -> None:
        text = render(self._ergebnis(falsifiziert=2, passt=5))
        self.assertIn("**2**", text)
        self.assertIn("5", text)


if __name__ == "__main__":
    unittest.main()
