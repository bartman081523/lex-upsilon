"""Bruecke zwischen den beiden Instrument-ID-Raeumen.

Das Problem
-----------
Derselbe Gegenstand hat zwei Namen:

    statute_versions / fassungspruefung     Korpus (statute_excerpt)
    --------------------------------        ---------------------------
    SGB_8                                   SGB_VIII
    SGB_9_2018                              SGB_IX
    BGB                                     BGB_FAM
    BDSG_2018                               BDSG
    GKG_2004                                GKG

Folge: **16 von 28** Fassungsstaenden sind unter ihrem eigenen Namen nicht
auffindbar. Wer `fassungsstand("SGB_VIII")` fragt, bekommt `None`, obwohl der
Stand bekannt ist. Das ist kein fehlender Datensatz, sondern ein fehlender
Verweis — und der Unterschied ist wichtig: der eine waere eine Luecke, der
andere ist ein Fehler.

Warum eine Tabelle und keine Normalisierung
-------------------------------------------
Man koennte `SGB_8` automatisch zu `SGB_VIII` umschreiben. Das waere geraten:
`SGB_9_2018` traegt eine Jahresangabe, die keine Nummer ist, und `BGB` heisst
im Korpus `BGB_FAM`, weil dort nur Buch 4 liegt. Eine Regel, die das alles
errataet, errataet beim naechsten Instrument falsch. Deshalb steht jeder
Eintrag einzeln da, mit dem Grund.

Die Tabelle ist **nicht** symmetrisch zu lesen: links steht der Name aus
`statute_versions`, rechts der Korpus-Praefix. Wer in die andere Richtung
abbilden will, nimmt `korpus_id()`.
"""

from __future__ import annotations

import os
import sys
from typing import Dict, Optional

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

# statute_versions-ID -> Korpus-Praefix. Jeder Eintrag mit Begruendung, weil
# eine unbemerkte Zeile hier einen Fassungsstand an die falsche Norm haengt.
VERSIONS_TO_KORPUS: Dict[str, str] = {
    # BGB: der Korpus fuehrt nur Buch 4 (Familienrecht), nicht das ganze BGB.
    "BGB": "BGB_FAM",
    # BDSG: BMJ-XML heisst BDSG_2018 (Neufassung), der Korpus BDSG.
    "BDSG_2018": "BDSG",
    # GKG: Neufassung 2004, Korpus ohne Jahresangabe.
    "GKG_2004": "GKG",
    # SGB: die BMJ-Dateien nummerieren arabisch, der Korpus roemisch.
    "SGB_1": "SGB_I",
    "SGB_2": "SGB_II",
    "SGB_3": "SGB_III",
    "SGB_4": "SGB_IV",
    "SGB_5": "SGB_V",
    "SGB_6": "SGB_VI",
    "SGB_7": "SGB_VII",
    "SGB_8": "SGB_VIII",
    # SGB IX: 2018 neu gefasst; der Korpus fuehrt die Fassung ohne Jahr.
    "SGB_9_2018": "SGB_IX",
    "SGB_10": "SGB_X",
    "SGB_11": "SGB_XI",
    "SGB_12": "SGB_XII",
    # TTDSG: 2024 in TDDDG umbenannt. Der Korpus fuehrt TDDDG (32 Artikel),
    # das BMJ-XML traegt den Stand unter dem alten Namen TTDSG. Derselbe
    # Rechtsakt, neuer Name — ohne diesen Eintrag haette das Gesetz mit dem
    # neueren Namen keinen Fassungsstand, obwohl der Stand bekannt ist.
    "TTDSG": "TDDDG",
}


def korpus_id(versions_id: str) -> str:
    """`SGB_8` -> `SGB_VIII`. Unbekannte IDs bleiben, wie sie sind."""
    return VERSIONS_TO_KORPUS.get(versions_id, versions_id)


def versions_id(korpus: str) -> Optional[str]:
    """`SGB_VIII` -> `SGB_8`; `GG` -> `GG`.

    Die Identitaet wird zuerst geprueft, nicht zuletzt: die meisten
    Instrumente heissen in beiden Raeumen gleich. Eine fruehere Fassung
    suchte nur in der Alias-Tabelle und lieferte deshalb `None` fuer `GG`,
    `FAMFG` und `BVERFGG` — der Fassungsstand war da, die Bruecke fand ihn
    nicht. 29 von 44 vermeintlichen Luecken waren dieser Fehler.
    """
    if korpus in VERSIONS_TO_KORPUS.values():
        for k, v in VERSIONS_TO_KORPUS.items():
            if v == korpus:
                return k
        return None
    # Kein Alias: der Name ist in beiden Raeumen derselbe, wenn er dort steht.
    from corpus.statute_versions import load

    return korpus if korpus in load() else None


def fassungsstand(korpus_id: str, fassungen: Optional[Dict[str, object]] = None):
    """Der Fassungsstand fuer einen **Korpus**-Praefix.

    Das ist die Funktion, die man eigentlich braucht: der Korpus ist die
    Referenz, an der Zitate aufgeloest werden. Ohne diese Bruecke war der
    Fassungsstand fuer 16 von 28 Instrumenten unerreichbar.
    """
    if fassungen is None:
        from corpus.statute_versions import load

        fassungen = load()
    vid = versions_id(korpus_id)
    if vid is None:
        return None
    return fassungen.get(vid)


def render_bruecke() -> str:
    zeilen = [
        "# Bruecke zwischen den Instrument-ID-Raeumen",
        "",
        "| `statute_versions` | Korpus | Fassungsstand |",
        "|---|---|---|",
    ]
    from corpus.statute_versions import load

    fassungen = load()
    for vid in sorted(VERSIONS_TO_KORPUS):
        f = fassungen.get(vid)
        stand = getattr(f, "fassungsstand", None) if f else None
        zeilen.append(f"| `{vid}` | `{VERSIONS_TO_KORPUS[vid]}` | {stand or '?'} |")
    zeilen += [
        "",
        "Jeder Eintrag ist einzeln begruendet — siehe `corpus/instrument_ids.py`.",
        "Eine automatische Normalisierung waere geraten: `SGB_9_2018` traegt eine",
        "Jahresangabe, die keine Nummer ist, und `BGB` heisst im Korpus `BGB_FAM`,",
        "weil dort nur Buch 4 liegt.",
        "",
    ]
    return "\n".join(zeilen)


if __name__ == "__main__":
    print(render_bruecke())
