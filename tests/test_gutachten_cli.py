"""Tests fuer die Gutachten-CLI (`examples.gutachten`).

Der Kern: ein Nachweisname, den das Modul nicht kennt, darf nicht
stillschweigend verschwinden. Sonst schreibt jemand
`--nachweis wirksame_beschwerde=false`, das Modul fragt aber
`wirksame_beschwerde_offen`, der Wert landet nirgends — und das Gutachten
sagt "alle Voraussetzungen liegen vor". Das ist die gefaehrlichste Form
eines Fehlers: eine Ausgabe, die richtig aussieht.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODUL = ROOT / "corpus" / "lex" / "generated" / "emrk_garantien.p2law"


def _lauf(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "examples.gutachten", str(MODUL), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )


class NachweisNamenTest(unittest.TestCase):
    def test_unbekannter_nachweis_wird_gemeldet(self) -> None:
        res = _lauf("--alle-wahr", "--nachweis", "wirksame_beschwerde=false")
        self.assertEqual(res.returncode, 0)
        self.assertIn("nicht im Modul", res.stderr)
        self.assertIn("wirksame_beschwerde", res.stderr)

    def test_meldung_nennt_die_gemeinten_namen(self) -> None:
        res = _lauf("--alle-wahr", "--nachweis", "wirksame_beschwerde=false")
        # Der Tippfehler soll ohne Blick in die Datei auffindbar sein.
        self.assertIn("wirksame_beschwerde_offen", res.stderr)

    def test_bekannter_nachweis_wird_nicht_gemeldet(self) -> None:
        res = _lauf("--alle-wahr", "--nachweis", "wirksame_beschwerde_offen=false")
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("nicht im Modul", res.stderr)

    def test_bekannter_nachweis_bricht_die_pruefung_ab(self) -> None:
        res = _lauf("--alle-wahr", "--nachweis", "wirksame_beschwerde_offen=false")
        self.assertIn("Abbruch", res.stdout)
        self.assertNotIn("Alle geprüften Voraussetzungen liegen vor", res.stdout)

    def test_alle_wahr_traegt_den_vollen_pfad(self) -> None:
        res = _lauf("--alle-wahr")
        self.assertEqual(res.returncode, 0)
        self.assertIn("Alle geprüften Voraussetzungen liegen vor", res.stdout)


class ParseTest(unittest.TestCase):
    def test_paar_ohne_gleichheitszeichen_bricht_ab(self) -> None:
        res = _lauf("--nachweis", "kaputt")
        self.assertNotEqual(res.returncode, 0)

    def test_wahrheitswerte_werden_erkannt(self) -> None:
        # ja/nein und true/false muessen gleich wirken.
        a = _lauf("--alle-wahr", "--nachweis", "wirksame_beschwerde_offen=nein")
        b = _lauf("--alle-wahr", "--nachweis", "wirksame_beschwerde_offen=false")
        self.assertEqual(a.stdout, b.stdout)


if __name__ == "__main__":
    unittest.main()
