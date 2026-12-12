"""Falsifikation: zitiert eine Entscheidung eine Fassung, die es damals nicht gab?

Die Logik in einem Satz
-----------------------
Der Korpus fuehrt jedes Instrument in **einer** Fassung, naemlich der aktuellen
zum Abrufzeitpunkt. Eine Entscheidung von 2016 zitierte aber die Fassung von
2016. Wenn der belegte Fassungsstand des Instruments nach dem Entscheidungsdatum
liegt, ist die Korpusfassung **nicht** die zitierte.

Das ist keine Vermutung, sondern folgt aus zwei belegten Daten:

    Fassungsstand(I)  aus dem amtlichen standkommentar   (belegt)
    Entscheidungsdatum aus dem Aktenzeichen/ECLI          (belegt)
    Fassungsstand(I) > Entscheidungsdatum  =>  Fassung passt nicht

Was daraus folgt — und was nicht
--------------------------------
**Folgt:** die Pruefung auf dieser Fassung ist nicht die Pruefung, die das
Gericht gemacht hat. Fuer ein System, das Voraussetzungen prueft, ist das der
Unterschied zwischen „das Merkmal trug" und „das Merkmal trug in der Fassung,
die der Korpus hat".

**Folgt nicht:** welche Norm sich geaendert hat. Der Fassungsstand gilt fuer das
ganze Instrument. Eine einzelne Norm kann unveraendert sein. Deshalb ist die
Ausgabe eine **Falsifikation der Fassungsgleichheit**, keine Aussage ueber den
Inhalt der Aenderung. Wer mehr behauptet, behauptet mehr, als zwei Daten tragen.

Der `builddate` bleibt aussen vor: er ist das Abrufdatum, kein Geltungsdatum.
"""

from __future__ import annotations

import collections
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.statute_versions import load as load_fassungen  # noqa: E402

# Die Zitate nennen Abkuerzungen ("SGB VIII", "BGB"); der Fassungsstand ist je
# Instrument gefuehrt ("SGB_8", "BGB"). Diese Tabelle ist die Bruecke. Sie ist
# explizit, weil eine Ableitung aus dem Namen nicht zuverlaessig ist: "SGB 8"
# gegen "SGB_VIII" ist dieselbe Sache, "SGB 9" gegen "SGB_9_2018" nicht.
CITATION_TO_INSTRUMENT: Dict[str, str] = {
    "GG": "GG",
    "BGB": "BGB",
    "BGB Buch 4": "BGB",
    "FamFG": "FAMFG",
    "BVerfGG": "BVERFGG",
    "VwVfG": "VWVFG",
    "VwGO": "VWGO",
    "ZPO": "ZPO",
    "StPO": "STPO",
    "SGG": "SGG",
    "AsylbLG": "ASYLBLG",
    "BGG": "BGG",
    "BDSG": "BDSG_2018",
    "IFG": "IFG",
    "RVG": "RVG",
    "GKG": "GKG_2004",
    "TTDSG": "TTDSG",
    "TDDDG": "TTDSG",
    "SGB I": "SGB_1",
    "SGB II": "SGB_2",
    "SGB III": "SGB_3",
    "SGB IV": "SGB_4",
    "SGB V": "SGB_5",
    "SGB VI": "SGB_6",
    "SGB VII": "SGB_7",
    "SGB VIII": "SGB_8",
    "SGB IX": "SGB_9_2018",
    "SGB X": "SGB_10",
    "SGB XI": "SGB_11",
    "SGB XII": "SGB_12",
    # Die EMRK steht als eigenes Instrument im Korpus (appellate_statutory),
    # hat aber keinen `standangabe` — sie kommt aus einem CoE-PDF, nicht aus
    # BMJ-XML. Deshalb ist sie hier zugeordnet und im Lauf als
    # KEIN_FASSUNGSSTAND gezaehlt, nicht stillschweigend uebergangen.
    "EMRK": "EMRK",
    "UN-BRK": "CRPD",
}


def instrument_from_citation(citation: str, court: str = "") -> Optional[str]:
    """`Art. 6 Abs. 3 GG` -> `GG`; `§ 8a SGB VIII` -> `SGB_8`.

    Sonderfall EGMR: der HUDOC-Parser liefert die Artikel **ohne Instrument**,
    weil die Konvention im Kontext steht — `['6', '6-1', '8', '8-1', '13']`.
    Eine nackte Zahl ist nur dann als EMRK-Artikel lesbar, wenn der Spruchkoerper
    der EGMR ist. Ohne diese Bedingung waere „8" irgendetwas.

    None heisst: die Abkuerzung ist nicht in der Tabelle. Das wird gezaehlt.
    """
    import re

    text = re.sub(r"Abs\.?\s*\d+", "", citation or "")
    text = re.sub(r"S\.?\s*\d+", "", text)
    text = re.sub(r"Satz\s*\d+", "", text)
    text = re.sub(r"Alt\.?\s*\d+", "", text)
    text = re.sub(r"Nr\.?\s*\d+", "", text)
    text = re.sub(r"\s+", " ", text).strip()

    # EGMR: nackte Artikelnummer, optional mit Unterabsatz ("8-1", "P1-1").
    # Kombinationen wie "14+P1-1" (Art. 14 i.V.m. Protokoll 1 Art. 1) werden
    # an der Addition getrennt — beide Teile sind EMRK-Recht.
    if court and "EGMR" in court.upper():
        bare = text.strip()
        for teil in re.split(r"\s*\+\s*", bare):
            if re.fullmatch(r"P?\d+(?:-\d+)*", teil.strip()):
                return "EMRK"

    rest = re.sub(r"^(?:Art\.?\s*|Artikel\s*|§+\s*)[\d]+[a-z]?\s*", "", text).strip()
    if not rest:
        return None
    for abbr in sorted(CITATION_TO_INSTRUMENT, key=len, reverse=True):
        if rest == abbr or rest.startswith(abbr + " ") or rest.startswith(abbr + ","):
            return CITATION_TO_INSTRUMENT[abbr]
    return None


def check(context: Dict[str, Any], fassungen: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Alle Entscheidungen gegen den Fassungsstand ihres Zitatapparats pruefen."""
    fassungen = fassungen if fassungen is not None else load_fassungen()
    cases = context.get("all_cases_by_id", {})

    stats = collections.Counter()
    treffer: List[Dict[str, Any]] = []
    offen: List[Dict[str, Any]] = []

    for case in cases.values():
        datum = case.get("decision_date") or ""
        cited = case.get("cited_norms") or []
        if not datum or not cited:
            stats["ohne_datum_oder_zitat"] += 1
            continue
        stats["geprueft"] += 1

        pro_instrument: Dict[str, List[str]] = collections.defaultdict(list)
        court = case.get("court") or ""
        for citation in cited:
            inst = instrument_from_citation(citation, court)
            if inst is None:
                stats["zitat_ohne_instrument"] += 1
                continue
            pro_instrument[inst].append(citation)

        if not pro_instrument:
            stats["ohne_aufloesbares_instrument"] += 1
            continue

        zeile = {
            "case": case.get("id"),
            "file_number": case.get("file_number"),
            "decision_date": datum,
            "instrumente": [],
        }
        for inst, zitate in sorted(pro_instrument.items()):
            fassung = fassungen.get(inst)
            if fassung is None:
                stats["instrument_ohne_fassungsstand"] += 1
                zeile["instrumente"].append({
                    "instrument": inst, "befund": "KEIN_FASSUNGSSTAND",
                    "zitate": zitate,
                })
                continue
            stand = fassung.fassungsstand
            if not stand:
                stats["fassungsstand_ohne_datum"] += 1
                zeile["instrumente"].append({
                    "instrument": inst, "befund": "STAND_OHNE_DATUM",
                    "standkommentar": fassung.standkommentar, "zitate": zitate,
                })
                continue
            if stand > datum:
                stats["falsifiziert"] += 1
                zeile["instrumente"].append({
                    "instrument": inst,
                    "befund": "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG",
                    "fassungsstand": stand,
                    "entscheidung": datum,
                    "abstand_tage": _tage(datum, stand),
                    "fundstelle": fassung.fundstelle,
                    "standkommentar": fassung.standkommentar,
                    "zitate": zitate,
                })
            else:
                stats["fassung_passt"] += 1
                zeile["instrumente"].append({
                    "instrument": inst, "befund": "PASST",
                    "fassungsstand": stand, "entscheidung": datum,
                    "zitate": zitate,
                })
        if any(i["befund"] == "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG" for i in zeile["instrumente"]):
            treffer.append(zeile)
        elif any(i["befund"] != "PASST" for i in zeile["instrumente"]):
            offen.append(zeile)

    return {
        # Alle Zaehler immer vorhanden, auch wenn sie null sind. Ein fehlender
        # Schluessel ist von „nicht geprueft" nicht zu unterscheiden — und genau
        # diese Verwechslung soll der Bericht ausschliessen.
        "statistik": {
            "geprueft": stats.get("geprueft", 0),
            "falsifiziert": stats.get("falsifiziert", 0),
            "fassung_passt": stats.get("fassung_passt", 0),
            "instrument_ohne_fassungsstand": stats.get("instrument_ohne_fassungsstand", 0),
            "fassungsstand_ohne_datum": stats.get("fassungsstand_ohne_datum", 0),
            "zitat_ohne_instrument": stats.get("zitat_ohne_instrument", 0),
            "ohne_datum_oder_zitat": stats.get("ohne_datum_oder_zitat", 0),
            "ohne_aufloesbares_instrument": stats.get("ohne_aufloesbares_instrument", 0),
        },
        "falsifiziert": treffer,
        "offen": offen,
        "entscheidungen": len(cases),
        "instrumente_mit_stand": len(fassungen),
        # Die Zahl oben zaehlt die IDs aus `statute_versions` (SGB_8). Fuer die
        # Arbeit am Korpus zaehlt, wie viele **Korpus**-Instrumente erreichbar
        # sind — das sind weniger, und ohne die Bruecke in
        # `corpus/instrument_ids.py` waren es 12 statt 27. Beide Zahlen stehen
        # hier, damit die Differenz nicht als Luecke im Bestand gelesen wird.
        "instrumente_mit_stand_korpus": _erreichbar_im_korpus(fassungen),
    }


def _erreichbar_im_korpus(fassungen: Dict[str, Any]) -> int:
    """Wie viele Korpus-Instrumente einen Fassungsstand haben."""
    try:
        from corpus.instrument_ids import fassungsstand as _stand
        from corpus.statute_excerpt import _corpus
    except Exception:  # pragma: no cover - Korpus nicht verfuegbar
        return 0
    pref = {n.split("_Art_")[0].split("_Sec_")[0] for n in _corpus()}
    return sum(1 for p in pref if _stand(p, fassungen) is not None)


def _tage(von: str, bis: str) -> Optional[int]:
    import datetime as dt

    try:
        return (dt.date.fromisoformat(bis) - dt.date.fromisoformat(von)).days
    except ValueError:
        return None


def render(ergebnis: Dict[str, Any]) -> str:
    s = ergebnis["statistik"]
    zeilen = [
        "# Fassungspruefung: passt die Korpusfassung zur Entscheidung?",
        "",
        "Der Korpus fuehrt je Instrument **eine** Fassung, naemlich die aktuelle.",
        "Eine Entscheidung zitierte die Fassung ihres eigenen Datums. Liegt der",
        "belegte Fassungsstand danach, ist es nicht dieselbe Fassung.",
        "",
        "Das ist eine **Falsifikation der Fassungsgleichheit**, keine Aussage",
        "darueber, welche Norm sich geaendert hat. Der Fassungsstand gilt fuer das",
        "ganze Instrument.",
        "",
        "## Zahlen",
        "",
        f"- Entscheidungen im Korpus: **{ergebnis['entscheidungen']}**",
        f"- mit Datum und Zitat geprueft: **{s.get('geprueft', 0)}**",
        f"- Instrumente mit belegtem Fassungsstand: **{ergebnis['instrumente_mit_stand']}**",
        f"- davon im Korpus erreichbar: **{ergebnis.get('instrumente_mit_stand_korpus', 0)}**",
        "",
        "Die erste Zahl zaehlt die IDs aus `statute_versions` (`SGB_8`), die",
        "zweite die Korpus-Praefixe (`SGB_VIII`). Ohne die Bruecke in",
        "`corpus/instrument_ids.py` waren 16 Staende unter ihrem Korpus-Namen",
        "nicht auffindbar — der Stand war da, der Verweis fehlte.",
        "",
        "| Befund | Anzahl |",
        "|---|---:|",
        f"| Fassung juenger als Entscheidung (**falsifiziert**) | **{s.get('falsifiziert', 0)}** |",
        f"| Fassung passt | {s.get('fassung_passt', 0)} |",
        f"| Instrument ohne Fassungsstand | {s.get('instrument_ohne_fassungsstand', 0)} |",
        f"| Zitat ohne aufloesbares Instrument | {s.get('zitat_ohne_instrument', 0)} |",
        "",
    ]
    treffer = ergebnis["falsifiziert"]
    if treffer:
        zeilen += ["## Falsifiziert", "",
                   "| Entscheidung | Datum | Instrument | Fassungsstand | Abstand |",
                   "|---|---|---|---|---:|"]
        for t in treffer:
            for i in t["instrumente"]:
                if i["befund"] == "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG":
                    zeilen.append(
                        f"| {t['file_number'] or t['case']} | {t['decision_date']} | "
                        f"{i['instrument']} | {i['fassungsstand']} | "
                        f"{i['abstand_tage']} Tage |"
                    )
        zeilen.append("")
        zeilen.append("Jede dieser Zeilen sagt: die Pruefung lief auf einer Fassung,")
        zeilen.append("die es zum Entscheidungszeitpunkt noch nicht gab.")
        zeilen.append("")
    else:
        zeilen += ["## Kein Treffer", "",
                   "Keine Entscheidung zitiert ein Instrument, dessen belegter",
                   "Fassungsstand nach dem Entscheidungsdatum liegt.", ""]
    return "\n".join(zeilen)


def main() -> None:
    from corpus.loader import build_full_legal_context

    context = build_full_legal_context()
    ergebnis = check(context)
    print(render(ergebnis))
    out = os.path.join(ROOT_DIR, "FASSUNGSPRUEFUNG.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(ergebnis) + "\n")
    print(f"geschrieben: {os.path.relpath(out, ROOT_DIR)}", file=sys.stderr)


if __name__ == "__main__":
    main()
