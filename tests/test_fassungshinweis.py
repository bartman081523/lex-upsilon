"""Tests fuer den Fassungshinweis im Gutachten.

Der Anlass ist ein Befund aus `corpus/fassungspruefung.py`: 21 von 59
Entscheidungen zitieren ein Instrument, dessen belegter Fassungsstand
**nach** dem Entscheidungsdatum liegt. Der Korpus fuehrt je Instrument nur die
aktuelle Fassung; wer eine Entscheidung von 2022 nachprueft, prueft gegen den
Text von heute.

Bis hierher stand das in keinem Gutachten. Die Ausgabe sagte „Fassung
`p2-stable/1.2`, Epoche 1" — das ist die Fassung des *Moduls*, nicht des
Gesetzes. Zwei verschiedene Dinge mit demselben Wort, wie schon bei `epoch`.

Was hier festgehalten wird:

1. Ohne Entscheidungsdatum entsteht kein Hinweis. Kein erfundener Stand.
2. Ist der Stand juenger als die Entscheidung, steht die Warnung im Kopf —
   dort, wo sie gelesen wird, nicht im Anhang.
3. Ist der Stand aelter, entsteht keine Warnung. „Passt" ist kein Befund.
4. Jedes Instrument steht einmal, nicht achtmal (der Obersatz nennt mehrere
   Normen desselben Instruments).
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lex_gutachten import _fassungshinweis  # noqa: E402

MODUL = ROOT / "corpus" / "lex" / "generated" / "gr_ehe_familie_schule.p2law"


def _lauf(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "examples.gutachten", str(MODUL), *args],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120,
    )


class HinweisTest(unittest.TestCase):
    def test_ohne_kontext_kein_hinweis(self) -> None:
        self.assertEqual(_fassungshinweis({}), [])

    def test_ohne_abweichung_kein_hinweis(self) -> None:
        ctx = {"fassung": {"instrumente": [
            {"instrument": "GG", "fassungsstand": "1949-05-24",
             "entscheidung": "2022-11-15", "befund": "PASST"},
        ]}}
        self.assertEqual(_fassungshinweis(ctx), [])

    def test_abweichung_ergibt_warnung(self) -> None:
        ctx = {"fassung": {"instrumente": [
            {"instrument": "GG", "fassungsstand": "2025-03-22",
             "entscheidung": "2022-11-15",
             "befund": "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG", "abstand_tage": 858},
        ]}}
        zeilen = _fassungshinweis(ctx)
        text = "\n".join(zeilen)
        self.assertIn("WARNING", text)
        self.assertIn("GG", text)
        self.assertIn("2025-03-22", text)
        self.assertIn("858", text)

    def test_die_grenze_steht_dabei(self) -> None:
        """Der Fassungsstand gilt fuer das Instrument, nicht fuer die Norm."""
        ctx = {"fassung": {"instrumente": [
            {"instrument": "GG", "fassungsstand": "2025-03-22",
             "entscheidung": "2022-11-15",
             "befund": "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG", "abstand_tage": 858},
        ]}}
        text = "\n".join(_fassungshinweis(ctx))
        self.assertIn("ganze Instrument", text)


class CliTest(unittest.TestCase):
    def test_ohne_datum_keine_warnung(self) -> None:
        res = _lauf("--alle-wahr")
        self.assertNotIn("Geprueft wird gegen die aktuelle Fassung", res.stdout)
        self.assertEqual(res.returncode, 0)

    def test_juengerer_stand_warnt(self) -> None:
        """1 BvR 1667/22 (2022-11-15) gegen GG-Stand 2025-03-22.

        Ein echter Fall aus dem Korpus, kein konstruierter.
        """
        res = _lauf("--alle-wahr", "--entscheidungsdatum", "2022-11-15")
        self.assertIn("Geprueft wird gegen die aktuelle Fassung", res.stdout)
        self.assertIn("858", res.stdout)

    def test_aelterer_stand_warnt_nicht(self) -> None:
        """Ein Fassungsstand **vor** dem Entscheidungsdatum ist kein Befund.

        Das GG traegt im Korpus den Stand 2025-03-22. Eine Entscheidung von
        2023 prueft also gegen einen juengeren Text und warnt; eine von 2026
        nicht. Der Unterschied ist die Richtung, nicht die Naehe.
        """
        res = _lauf("--alle-wahr", "--entscheidungsdatum", "2026-06-01")
        self.assertNotIn("Geprueft wird gegen die aktuelle Fassung", res.stdout)

    def test_instrument_steht_einmal(self) -> None:
        """Der Obersatz nennt Art. 6 GG mehrfach; der Hinweis nennt GG einmal."""
        res = _lauf("--alle-wahr", "--entscheidungsdatum", "2022-11-15")
        hinweise = res.stderr.count("GG Stand")
        self.assertEqual(hinweise, 1, res.stderr)


if __name__ == "__main__":
    unittest.main()
