"""
`lex temporis`: welcher Fassungsstand gilt zu einem Stichtag?

Ausgangsbefund: 6 Epochen-Eintraege fuer 5 von 53 Instrumenten, und ein
Instrument ohne Eintrag antwortete `baseline-unrestricted` — das liest sich wie
"jede Fassung gilt", also das Gegenteil der eigentlichen Aussage.

Jetzt: `BASELINE_UNKNOWN` mit `covered: False`. Eine Luecke benennen ist die
ehrliche Ausgabe; eine Baseline erfinden ist es nicht.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.caselaw_analyzer import (  # noqa: E402
    STATUTE_EPOCHS,
    load_statute_epochs,
    resolve_lex_temporis,
)


class EpochTableTest(unittest.TestCase):
    def test_table_loads_from_json_not_from_code(self) -> None:
        """Die Epochen stehen in einer Datei, nicht als Literal im Modul."""
        self.assertEqual(len(STATUTE_EPOCHS), len(load_statute_epochs()))
        self.assertGreater(len(STATUTE_EPOCHS), 0)

    def test_every_epoch_has_an_iso_valid_from(self) -> None:
        from datetime import date

        for epoch in STATUTE_EPOCHS:
            with self.subTest(instrument=epoch["instrument_id"]):
                date.fromisoformat(epoch["valid_from"])

    def test_no_epoch_has_an_inverted_interval(self) -> None:
        from datetime import date

        for epoch in STATUTE_EPOCHS:
            if not epoch.get("valid_until"):
                continue
            with self.subTest(instrument=epoch["instrument_id"]):
                self.assertLessEqual(
                    date.fromisoformat(epoch["valid_from"]),
                    date.fromisoformat(epoch["valid_until"]),
                )


class ResolutionTest(unittest.TestCase):
    def test_kjsg_boundary_is_respected(self) -> None:
        self.assertEqual(
            resolve_lex_temporis("SGB_VIII", "2021-07-01")["epoch_label"],
            "SGB-VIII-KJSG-2021-Reform",
        )
        self.assertEqual(
            resolve_lex_temporis("SGB_VIII", "2019-01-01")["epoch_label"],
            "SGB-VIII-Pre-KJSG",
        )

    def test_gg_baseline(self) -> None:
        self.assertEqual(resolve_lex_temporis("GG", "1949-06-01")["epoch_label"], "GG-1949-current")

    def test_unknown_instrument_is_named_as_unknown(self) -> None:
        """Nicht 'baseline-unrestricted': das behauptet Geltung statt Luecke."""
        result = resolve_lex_temporis("StPO", "2026-11-20")
        self.assertEqual(result["epoch_label"], "BASELINE_UNKNOWN")
        self.assertFalse(result.get("covered", True))
        self.assertIn("nicht", result["key_notes"])

    def test_every_instrument_answers_without_raising(self) -> None:
        """53 Instrumente, 53 Antworten — auch wenn nur 5 abgedeckt sind."""
        ctx_instruments = [
            "GG", "CRPD", "CRC", "UDHR", "UN_CHARTER", "ICCPR", "ICESCR",
            "BGB_FAM", "BGG", "FAMFG", "SGB_IX", "SGB_VIII", "BVERFGG", "CRPD_DE",
            "EMRK", "SGB_I", "ZPO", "AEUV", "DSA", "DSGVO", "EPRIVACY",
            "EU_AI_ACT", "EU_EUV", "EU_GRCH", "JI_RL_2016_680", "CAT", "CEDAW",
            "GENOCIDE_CONV", "ICCPR_OP1", "ICCPR_OP2", "ICERD", "OP_ICESCR",
            "REFUGEE_CONV", "ROME_STATUTE", "ASYLBLG", "BDSG", "IFG", "SGB_II",
            "SGB_III", "SGB_IV", "SGB_V", "SGB_VI", "SGB_VII", "SGB_X",
            "SGB_XI", "SGB_XII", "SGG", "TDDDG", "VWGO", "VWVFG",
            "STPO", "RVG", "GKG",
        ]
        for instrument in ctx_instruments:
            with self.subTest(instrument=instrument):
                result = resolve_lex_temporis(instrument, "2026-11-20")
                self.assertIn("epoch_label", result)
                self.assertIn("instrument_id", result)


if __name__ == "__main__":
    unittest.main()
