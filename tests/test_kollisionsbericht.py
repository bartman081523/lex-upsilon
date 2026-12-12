"""Kollisionsbericht: Zitieraufloesung und Korpuslauf.

Der Anspruch: aus einem Zitatapparat eine belastbare Aussage machen — und
nicht mehr. Ein gemeinsames Zitat ist kein Beweis fuer eine Kollision; es ist
ein Beleg dafuer, dass beide Normen im selben Verfahren relevant waren.

Zwei Fehler, die hier ausgeschlossen werden:

1. Eine Zitierweise, die nicht aufloesbar ist, stillschweigend verwerfen.
   Sie wird gezaehlt (`unresolvable`), damit die Luecke sichtbar bleibt.
2. Aus "keine Regel greift" auf "keine Kollision" schliessen. Offen heisst
   offen — die Begruendung nennt, welche Regel warum nicht griff.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.kollisionsbericht import (  # noqa: E402
    instrument_ranks,
    norm_id_from_citation,
    render_report,
)
from corpus.kollisionsregeln import REGEL_UNRESOLVED, NormRef, resolve  # noqa: E402


class ZitieraufloesungTest(unittest.TestCase):
    def test_artikelform(self) -> None:
        self.assertEqual(norm_id_from_citation("Art. 6 Abs. 3 GG"), "GG_Art_6")
        self.assertEqual(norm_id_from_citation("Artikel 8 EMRK"), "EMRK_Art_8")

    def test_paragraphenform(self) -> None:
        self.assertEqual(norm_id_from_citation("§ 1666 BGB"), "BGB_FAM_Sec_1666")
        self.assertEqual(norm_id_from_citation("§ 35 VwVfG"), "VWVFG_Sec_35")
        self.assertEqual(norm_id_from_citation("§ 80 VwGO"), "VWGO_Sec_80")

    def test_buchstabenparagraph(self) -> None:
        self.assertEqual(norm_id_from_citation("§ 8a SGB VIII"), "SGB_VIII_Sec_8a")

    def test_mehrteilige_abkuerzung_gewinnt_gegen_kurze(self) -> None:
        """"SGB VIII" darf nicht als "SGB" gelesen werden."""
        self.assertEqual(norm_id_from_citation("§ 42 SGB VIII"), "SGB_VIII_Sec_42")

    def test_unbekannte_zitierweise_ist_none(self) -> None:
        self.assertIsNone(norm_id_from_citation("irgendwas anderes"))
        self.assertIsNone(norm_id_from_citation("Art. 5"))
        self.assertIsNone(norm_id_from_citation(""))


class RangzuordnungTest(unittest.TestCase):
    def test_bgb_ist_bundesgesetz_nicht_unbekannt(self) -> None:
        """Der Fehler, der 396 Paare unnoetig offen liess.

        Ein frueherer Versuch verglich den Praefix `BGB_FAM` mit der
        Abkuerzung `BGB Buch 4` und fand nichts. Jedes BGB-Zitat galt dann als
        ranglos — und `lex superior` konnte nicht entscheiden, obwohl die
        Antwort eindeutig ist.
        """
        context = {"instruments": {
            "BGB_FAM": {"abbreviation": "BGB Buch 4", "norm_rank": "federal_statute"},
            "GG": {"abbreviation": "GG", "norm_rank": "constitutional"},
        }}
        ranks = instrument_ranks(context)
        self.assertEqual(ranks.get("BGB_FAM"), "federal_statute")
        self.assertEqual(ranks.get("GG"), "constitutional")

    def test_unbekanntes_instrument_bekommt_keinen_geratenen_rang(self) -> None:
        ranks = instrument_ranks({"instruments": {
            "IRGENDWAS": {"abbreviation": "Irgendwas", "norm_rank": ""},
        }})
        self.assertNotIn("IRGENDWAS", ranks)


class BerichtTest(unittest.TestCase):
    def test_offene_paare_werden_mit_grund_ausgegeben(self) -> None:
        k = resolve(NormRef("a", "federal_statute"), NormRef("b", "federal_statute"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        ergebnis = {
            "kaesten": {"cases": 0, "citations": 0, "unresolvable": 0, "unknown_in_corpus": 0},
            "paare": 1,
            "nach_regel": {REGEL_UNRESOLVED: 1},
            "kollisionen": [k],
        }
        text = render_report(ergebnis)
        self.assertIn("unentschieden", text)
        self.assertIn("Beispiele offener Paare", text)

    def test_bericht_nennt_die_gemessene_luecke(self) -> None:
        ergebnis = {
            "kaesten": {"cases": 3, "citations": 10, "unresolvable": 4, "unknown_in_corpus": 2},
            "paare": 0,
            "nach_regel": {},
            "kollisionen": [],
        }
        text = render_report(ergebnis)
        self.assertIn("nicht aufloesbare Zitierweise: **4**", text)
        self.assertIn("nicht im Korpus: **2**", text)

    def test_bericht_behauptet_keinen_beweis(self) -> None:
        """Ein gemeinsames Zitat ist kein Kollisionsbeweis — der Text sagt das."""
        ergebnis = {
            "kaesten": {"cases": 0, "citations": 0, "unresolvable": 0, "unknown_in_corpus": 0},
            "paare": 0, "nach_regel": {}, "kollisionen": [],
        }
        text = render_report(ergebnis)
        self.assertIn("kein Beweis fuer eine Kollision", text)


if __name__ == "__main__":
    unittest.main()
