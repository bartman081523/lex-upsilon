"""Determinismus-Test: derselbe Generator, zwei Hash-Seeds, gleiche Bytes.

Ein Bericht, der bei gleichem Input andere Bytes schreibt, ist nicht
reproduzierbar — und dann ist jede Zahl darin nur so gut wie der letzte Lauf.
Der Test laeuft die Generatoren als Subprozess mit PYTHONHASHSEED=1 und
PYTHONHASHSEED=99 und vergleicht die Datei-Hashes.

Die Generatoren werden **nicht** importiert: sie schreiben beim Import nichts,
aber ein Subprozess ist die einzige Art, den Hash-Seed zu setzen.

Warum die Ziele in einem Temp-Verzeichnis liegen
------------------------------------------------
Frueher schrieben die Generatoren ihre Pfade fest ins Repo, und dieser Test
sicherte die Dateien vorher und spielte sie hinterher zurueck. Das war ein
Workaround: ein Testlauf durfte den Arbeitsbaum nicht anfassen, konnte es aber
nur, indem er ihn fuer die Dauer des Laufs anfasste. Mit `LEX_REPORT_DIR` zeigt
nun jeder Lauf in ein Wegwerf-Verzeichnis; das Repo bleibt unberuehrt, auch
wenn ein Generator abstuerzt.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Generator -> Dateien, die er schreibt (relativ zum Report-Verzeichnis).
# `filing_audit` braucht Falldokumente; ohne sie bricht der Lauf ehrlich ab.
GENERATOREN = {
    "examples.filing_audit": ["filing_audit_report.json"],
    "examples.grundrechts_radar": ["grundrechts_radar_report.md"],
    "examples.precedent_gap_finder": [
        "precedent_gap_report.json",
        "precedent_gaps_social_privacy.md",
    ],
}

#: Generatoren, die private Falldokumente brauchen. Ohne sie uebersprungen.
CASE_GENERATOREN = {"examples.filing_audit"}


def _sha(path: pathlib.Path) -> str:
    """Hash des Inhalts **ohne** Zeitstempel-Felder.

    Ein `generated_utc` aendert sich bei jedem Lauf und sagt nichts ueber
    Reproduzierbarkeit des Inhalts. Es auszublenden ist keine Erleichterung:
    die Frage lautet, ob derselbe Input denselben Inhalt ergibt. Ob der Lauf
    eine Uhr hatte, ist eine andere Frage.
    """
    roh = path.read_bytes()
    if path.suffix == ".json":
        import json

        daten = json.loads(roh)
        if isinstance(daten, dict):
            for feld in ("generated_utc", "generated_at_utc", "retrieved_utc"):
                daten.pop(feld, None)
        roh = json.dumps(daten, sort_keys=True, ensure_ascii=False).encode("utf-8")
    else:
        # Markdown-Berichte tragen den Zeitstempel im Fliesstext.
        import re

        text = roh.decode("utf-8", errors="replace")
        text = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00", "<ts>", text)
        roh = text.encode("utf-8")
    return hashlib.sha256(roh).hexdigest()


def _lauf(modul: str, seed: str, ziele, report_dir: pathlib.Path) -> dict:
    """Generator mit festem Seed laufen lassen; Hashes der Zieldateien."""
    env = dict(
        os.environ,
        PYTHONHASHSEED=seed,
        LEX_REPORT_DIR=str(report_dir),
    )
    res = subprocess.run(
        [sys.executable, "-m", modul],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if res.returncode != 0:
        raise AssertionError(
            f"{modul} (seed={seed}) exit {res.returncode}\n{res.stderr[-2000:]}"
        )
    return {z: _sha(report_dir / z) for z in ziele}


class DeterminismusTest(unittest.TestCase):
    """Zwei Seeds, gleiche Bytes. Kein Bericht darf vom Seed abhaengen."""

    def test_generatoren_sind_seed_unabhaengig(self) -> None:
        from examples.case_profile import case_data_present

        hat_fall = case_data_present()
        for modul, ziele in GENERATOREN.items():
            if modul in CASE_GENERATOREN and not hat_fall:
                continue
            with self.subTest(modul=modul):
                with tempfile.TemporaryDirectory(prefix="lex-report-") as tmp:
                    a_dir = pathlib.Path(tmp) / f"a-{modul}"
                    b_dir = pathlib.Path(tmp) / f"b-{modul}"
                    a = _lauf(modul, "1", ziele, a_dir)
                    b = _lauf(modul, "99", ziele, b_dir)
                    self.assertEqual(a, b, f"{modul} haengt vom PYTHONHASHSEED ab")


if __name__ == "__main__":
    unittest.main()
