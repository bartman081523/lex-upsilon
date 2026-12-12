"""Fassungsstand je Instrument, aus den amtlichen `standangabe`-Feldern.

Was hier entsteht — und was ausdruecklich nicht
-----------------------------------------------
Das BMJ-XML traegt pro Instrument drei Datumsangaben:

    ausfertigung-datum   Stammfassung, z. B. BGB 1896-08-18
    standkommentar       "Zuletzt geaendert durch Art. 1 G v. 22.3.2025 I Nr. 94"
                         oder "Neugefasst durch Bek. v. 2.1.2002 I 42, 2909"
    builddate            Abrufdatum des XML, z. B. 20260506174650

Daraus wird **kein** `valid_from` einer Norm. Ein `standkommentar` sagt: „diese
Fassung enthaelt Aenderungen bis zum genannten Datum". Er sagt nicht, seit wann
eine einzelne Norm gilt, und er sagt nichts ueber Aufhebungen. Wer daraus eine
Epoche macht, erfindet eine Tatsache — genau der Fehler, den
`statute_epochs.json` vermeidet.

Was es **erlaubt**, ist die praezisere und wichtigere Frage:

    Ist die Korpusfassung aelter oder juenger als die Entscheidung, die sie zitiert?

Wenn eine Entscheidung von 2016 eine Norm zitiert und der Korpus fuehrt das
Instrument in einer Fassung mit Aenderungen bis 2025, dann ist die zitierte
Fassung **nicht** die von 2016. Das ist eine Falsifikation, keine Vermutung: sie
folgt aus zwei belegten Daten. Fuer ein System, das Voraussetzungen prueft, ist
das die Frage, die zaehlt — eine Pruefung auf der falschen Fassung ist keine
Pruefung.

Der `builddate` wird bewusst **nicht** als Geltungsdatum verwendet. Er ist das
Abrufdatum; daraus eine Epoche abzuleiten waere derselbe Fehler wie vorher.
"""

from __future__ import annotations

import glob
import json
import os
import re
import zipfile
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
from xml.etree import ElementTree as ET

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_GLOB = os.path.join(ROOT_DIR, "corpus", "raw", "**", "*.zip")
OUT_PATH = os.path.join(ROOT_DIR, "corpus", "statute_versions.json")

# "22.3.2025" -> "2025-03-22". Tag und Monat sind ein- oder zweistellig.
_DATE_RE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
# "BGBl. 2025 I Nr. 94" / "BGBl. I 2021 S. 1444" / "BGBl. 1949 S. 1"
_FUNDSTELLE_RE = re.compile(
    r"(?:BGBl\.?|Bundesgesetzblatt)\s*(?:Teil\s*)?(?P<teil>I{1,3}|II|III)?\s*"
    r"(?:(?P<jahr>\d{4})\s*)?(?:S\.|Nr\.)?\s*(?P<seite>[\d]+)"
)
# Der `standkommentar` nennt die Fundstelle OHNE "BGBl." davor:
#   "… v. 22.3.2025 I Nr. 94"      (Teil I, Nummer 94)
#   "… v. 2.1.2002 I 42, 2909"     (Teil I, Seite 42)
# Diese Form wird getrennt erfasst, sonst bleibt die Fundstelle leer.
_STAND_FUNDSTELLE_RE = re.compile(
    r"\bv\.\s*\d{1,2}\.\d{1,2}\.\d{4}\s+(?P<teil>I{1,3}|II|III)\s+"
    r"(?:(?P<jahr>\d{4})\s+)?(?:Nr\.\s*|S\.\s*)?(?P<stelle>\d+)"
)
# "Art. 1 G v. 22.3.2025" / "Art. 2c G v. 24.7.2026" / "Art. 44 V v. 19.6.2020"
_AENDERUNG_RE = re.compile(
    r"(?:Art\.?|Artikel)\s*(?P<art>[\d]+[a-z]?)\s*(?P<typ>[GV])\s*v\.\s*"
    r"(?P<tag>\d{1,2})\.(?P<monat>\d{1,2})\.(?P<jahr>\d{4})"
)


def _iso(day: str, month: str, year: str) -> Optional[str]:
    """Dreiteilig zu ISO, oder None bei unmoeglichem Datum.

    `1 <= d <= 31` genuegt nicht: der 31. Februar besteht die Pruefung und
    ergibt `2025-02-31`, ein Datum, das es nicht gibt. `date()` kennt die
    Monatslaengen und Schaltjahre — deshalb wird es gefragt, statt gerechnet.
    """
    import datetime as _dt

    try:
        d, m, y = int(day), int(month), int(year)
    except (TypeError, ValueError):
        return None
    if not (1800 <= y <= 2200):
        return None
    try:
        return _dt.date(y, m, d).isoformat()
    except ValueError:
        return None


def parse_standangabe(text: str) -> Dict[str, Any]:
    """`standkommentar` -> {art, datum, fundstelle, art_der_aenderung}.

    Zwei Formen kommen vor:

        "Zuletzt geaendert durch Art. 1 G v. 22.3.2025 I Nr. 94"
        "Neugefasst durch Bek. v. 2.1.2002 I 42, 2909; 2003, 738"

    Die erste ist eine Aenderung (G = Gesetz, V = Verordnung), die zweite eine
    Neubekanntmachung. Beides wird unterschieden, weil es juristisch
    Verschiedenes ist: eine Neufassung aendert den Text nicht, sie stellt ihn
    neu zusammen.
    """
    out: Dict[str, Any] = {
        "art": "unbekannt",
        "datum": None,
        "fundstelle": None,
        "aenderndes_organ": None,
    }
    if not text or not text.strip():
        return out
    raw = text.strip()

    if raw.lower().startswith("neugefasst"):
        out["art"] = "neufassung"
        m = _DATE_RE.search(raw)
        if m:
            out["datum"] = _iso(m.group(1), m.group(2), m.group(3))
    elif raw.lower().startswith("zuletzt ge\u00e4ndert"):
        out["art"] = "aenderung"
        m = _AENDERUNG_RE.search(raw)
        if m:
            out["datum"] = _iso(m.group("tag"), m.group("monat"), m.group("jahr"))
            out["aenderndes_organ"] = f"Art. {m.group('art')} {m.group('typ')}"
        else:
            m = _DATE_RE.search(raw)
            if m:
                out["datum"] = _iso(m.group(1), m.group(2), m.group(3))
    else:
        # "Textnachweis Geltung ab: 14.12.1976" und aehnliche Hinweise.
        m = _DATE_RE.search(raw)
        if m:
            out["art"] = "sonstiges"
            out["datum"] = _iso(m.group(1), m.group(2), m.group(3))

    fm = _FUNDSTELLE_RE.search(raw)
    if fm:
        teile = ["BGBl."]
        if fm.group("teil"):
            teile.append(fm.group("teil"))
        if fm.group("jahr"):
            teile.append(fm.group("jahr"))
        teile.append(f"Nr. {fm.group('seite')}")
        out["fundstelle"] = " ".join(teile)
    else:
        sm = _STAND_FUNDSTELLE_RE.search(raw)
        if sm:
            teile = ["BGBl.", sm.group("teil")]
            if sm.group("jahr"):
                teile.append(sm.group("jahr"))
            teile.append(f"Nr. {sm.group('stelle')}")
            out["fundstelle"] = " ".join(teile)
    return out


@dataclass(frozen=True)
class Fassung:
    """Fassungsstand eines Instruments, mit Herkunft jedes Datums."""

    instrument_id: str
    abbreviation: str
    stammfassung: Optional[str]          # ausfertigung-datum
    neufassung: Optional[str]            # aus "Neugefasst durch Bek. v. …"
    letzte_aenderung: Optional[str]      # aus "Zuletzt geaendert durch …"
    fundstelle: Optional[str]
    standkommentar: str
    builddate: Optional[str]             # Abrufdatum — NICHT Geltungsdatum
    source_zip: str

    @property
    def fassungsstand(self) -> Optional[str]:
        """Das juengste belegte Datum dieses Fassungsstands.

        Nicht `valid_from`: es ist der Punkt, bis zu dem Aenderungen enthalten
        sind. Aelter kann die Fassung nicht sein, juenger auch nicht.
        """
        kandidaten = [d for d in (self.neufassung, self.letzte_aenderung) if d]
        return max(kandidaten) if kandidaten else None

    def as_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["fassungsstand"] = self.fassungsstand
        return d


def _text(node: Optional[ET.Element]) -> str:
    if node is None or node.text is None:
        return ""
    return " ".join(node.text.split())


def read_fassung(zip_path: str) -> Optional[Fassung]:
    """Liest ein gii-norm-ZIP und gibt den Fassungsstand zurueck."""
    try:
        with zipfile.ZipFile(zip_path) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
            if not names:
                return None
            root = ET.fromstring(zf.read(names[0]))
    except (zipfile.BadZipFile, ET.ParseError):
        return None

    abk = _text(root.find(".//jurabk"))
    if not abk:
        return None
    stand = _text(root.find(".//standangabe/standkommentar"))
    ausfertigung = _text(root.find(".//ausfertigung-datum"))
    builddate = root.attrib.get("builddate") or ""

    parsed = parse_standangabe(stand)
    neufassung = parsed["datum"] if parsed["art"] == "neufassung" else None
    letzte = parsed["datum"] if parsed["art"] == "aenderung" else None

    return Fassung(
        instrument_id=abk.upper().replace(" ", "_"),
        abbreviation=abk,
        stammfassung=ausfertigung or None,
        neufassung=neufassung,
        letzte_aenderung=letzte,
        fundstelle=parsed["fundstelle"],
        standkommentar=stand,
        builddate=builddate or None,
        source_zip=os.path.basename(zip_path),
    )


def collect() -> List[Fassung]:
    """Alle Fassungen aus den Rohdaten, deterministisch sortiert."""
    out: List[Fassung] = []
    for path in sorted(glob.glob(RAW_GLOB, recursive=True)):
        f = read_fassung(path)
        if f is not None:
            out.append(f)
    out.sort(key=lambda f: (f.instrument_id, f.source_zip))
    return out


def build(out_path: str = OUT_PATH) -> Dict[str, Any]:
    fassungen = collect()
    payload = {
        "version": "1.0.0",
        "note": (
            "Fassungsstand je Instrument aus dem amtlichen standkommentar. "
            "Kein valid_from: der Stand nennt den Punkt, bis zu dem Aenderungen "
            "enthalten sind, nicht den Beginn der Geltung einer Norm. "
            "builddate ist das Abrufdatum und wird nicht als Geltungsdatum gelesen."
        ),
        "total": len(fassungen),
        "ohne_stand": [f.instrument_id for f in fassungen if not f.standkommentar],
        "fassungen": [f.as_dict() for f in fassungen],
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return payload


def load(path: str = OUT_PATH) -> Dict[str, Fassung]:
    """instrument_id -> Fassung. Fehlt die Datei, gibt es keine — keine erfundene."""
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    out: Dict[str, Fassung] = {}
    for row in data.get("fassungen", []):
        out[row["instrument_id"]] = Fassung(
            instrument_id=row["instrument_id"],
            abbreviation=row["abbreviation"],
            stammfassung=row.get("stammfassung"),
            neufassung=row.get("neufassung"),
            letzte_aenderung=row.get("letzte_aenderung"),
            fundstelle=row.get("fundstelle"),
            standkommentar=row.get("standkommentar", ""),
            builddate=row.get("builddate"),
            source_zip=row.get("source_zip", ""),
        )
    return out


def main() -> None:
    payload = build()
    print(f"Instrumente mit Fassungsstand: {payload['total']}")
    for f in payload["fassungen"]:
        stand = f.get("fassungsstand") or "-"
        print(f"  {f['abbreviation']:12s} {f['instrument_id']:18s} {stand}  {f.get('fundstelle') or '-'}")


if __name__ == "__main__":
    main()
