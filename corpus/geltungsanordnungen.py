"""Geltungsanordnungen: was der Gesetzestext selbst ueber sein Inkrafttreten sagt.

Die Frage
---------
`statute_epochs.json` fuehrt fuenf Instrumente. Fuer die uebrigen 54 lautet die
Antwort `BASELINE_UNKNOWN`. Bisher stand daneben die Behauptung, die Daten
seien nicht vorhanden. Das ist zu pauschal: **ein Teil steht im Korpus.**

Art. 99 DSGVO sagt: „Sie gilt ab dem 25. Mai 2018." Art. 93 DSA sagt: „Diese
Verordnung gilt ab dem 17. Februar 2024." § 15 IFG sagt: „Dieses Gesetz tritt
am 1. Januar 2006 in Kraft." Das sind absolute Daten, woertlich im Text.

Zwei Sorten Anordnung, nicht eine
--------------------------------
Der Unterschied ist nicht sprachlich, sondern juristisch:

* **inforce** — „tritt … in Kraft". Das Instrument gilt ab diesem Tag.
* **efficacy** — „gilt ab …". Das Instrument ist in Kraft, wird aber erst ab
  diesem Tag angewandt.

Beim AI Act liegen **beide** Daten vor und sie fallen auseinander: in Kraft seit
dem 20. Tag nach der Veroeffentlichung, anwendbar ab dem 2. August 2026 — und
dann gestaffelt: Kapitel I/II ab 2. Februar 2025, Kapitel VII ab 2. August
2025, Art. 6 Abs. 1 ab 2. August 2027. Ein einzelnes `valid_from` kann das
nicht ausdruecken. Dieses Modul misst, wie oft das vorkommt, statt es zu
verschweigen.

Was hier **nicht** passiert
---------------------------
Es wird kein Datum berechnet. „Tritt am zwanzigsten Tag nach der
Veroeffentlichung in Kraft" ist relativ; das Veroeffentlichungsdatum steht im
selben Text, aber die Rechnung waere eine Ableitung, die ich hier nicht
verantworte. Gemessen wird nur, was **als Ziffer** dasteht.

Relativ heisst nicht unbrauchbar — es heisst: dieses Modul kann es nicht lesen.
Der Unterschied zwischen „der Korpus hat es nicht" und „mein Parser findet es
nicht" ist der Punkt, den die 105 Fehltreffer schon einmal gekostet haben.
"""

from __future__ import annotations

import collections
import os
import re
import sys
from typing import Any, Dict, List, Optional, Sequence

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

MONATE = {
    "januar": 1, "jänner": 1, "februar": 2, "märz": 3, "maerz": 3,
    "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
    "september": 9, "oktober": 10, "november": 11, "dezember": 12,
}

INSTR = (
    r"(?:Verordnung|Gesetz|Richtlinie|Vertrag|Konvention|Charta|Beschluss"
    r"|Rahmenbeschluss|Übereinkommen|Verfassung)"
)

# Satzsegmentierung. Zwei Fallen, beide schon einmal getreten:
#   * `25. Mai` ist eine Ordinalzahl, kein Satzende — `(?<!\d\.)` haelt sie.
#   * `(2) Sie gilt ab` beginnt einen neuen Satz, aber die Nummer gehoert
#     nicht zum Subjekt — `LEAD` entfernt sie.
_SEG = re.compile(r"(?<=[.;:])(?<!\d\.)(?<!\b[a-z]\.)\s+")
_LEAD = re.compile(r"^(?:\(\d+[a-z]?\)|\d+\.\s|[a-z]\)|§\s*\d+[a-z]?\s)?\s*")

# Eine Anordnung fuer das **ganze** Instrument: das Subjekt wird benannt.
_GANZ = re.compile(
    r"\b(?:Diese[rs]?\s+" + INSTR + r"|Dieser\s+Vertrag)\b"
    r"[^.;]{0,140}?\b(?:tritt|treten|gilt|gelten)\b"
    r"[^.;]{0,70}?\b(?P<tag>\d{1,2})\.\s*(?P<monat>[A-ZÄÖÜ][a-zäöüß]+)\s+(?P<jahr>\d{4})"
)

# Dieselbe Anordnung mit Pronomen. Nur zulaessig, wenn der **vorige** Satz das
# Instrument benennt — sonst waere „Sie gilt ab" irgendein Artikelgegenstand.
_PRON = re.compile(
    r"^(?:Sie|Er|Es)\s+(?:tritt|treten|gilt|gelten)\b"
    r"[^.;]{0,70}?\b(?P<tag>\d{1,2})\.\s*(?P<monat>[A-ZÄÖÜ][a-zäöüß]+)\s+(?P<jahr>\d{4})"
)

# Gestaffelte Anwendung: „Die Kapitel I und II gelten ab dem 2. Februar 2025".
_GESTAFFELT = re.compile(
    r"\b(?:Die\s+)?(?P<umfang>(?:Kapitel|Artikel|Titel|Abschnitt|Anhang)\b[^.;]{0,240}?)"
    r"\b(?:gilt|gelten)\s+ab\s+dem\s+(?P<tag>\d{1,2})\.\s*"
    r"(?P<monat>[A-ZÄÖÜ][a-zäöüß]+)\s+(?P<jahr>\d{4})"
)

# Relativ: verweist auf ein Ereignis statt auf ein Datum.
_RELATIV = re.compile(r"\b(?:tritt|treten)\b[^.;]{0,140}?\bin\s+Kraft\b", re.I)

# Verweis auf das Inkrafttreten eines **anderen** Instruments. Tritt im EUV auf:
# Art. 54 nennt 1993 (Maastricht), Art. 55 verweist auf Lissabon. Ein einzelnes
# Datum waere hier eine von zwei Antworten, ausgegeben als die einzige.
_FREMDBEZUG = re.compile(
    r"Inkrafttretens\s+des\s+(?:Vertrags|Abkommens|Übereinkommens)", re.I
)


def _iso(jahr: str, monat: str, tag: str) -> Optional[str]:
    m = MONATE.get(monat.lower())
    if not m:
        return None
    return f"{jahr}-{m:02d}-{int(tag):02d}"


def _art(satz: str) -> str:
    """Art der Anordnung aus dem **ganzen Satz**, nicht aus dem Treffer.

    Der Fehler, den das behebt: `_GANZ` endet mit dem Jahr, also enthielt der
    Treffer „Dieses Gesetz tritt am 1. Januar 2006" das Wort „in Kraft" nicht
    mehr. § 15 IFG wurde dadurch als `efficacy` ausgegeben, obwohl dort
    „tritt … in Kraft" steht. Ein Praefix des Satzes ist kein Satz.
    """
    text = satz.lower()
    if "tritt" in text and "in kraft" in text:
        return "inforce"
    return "efficacy"


def _segmente(text: str) -> List[str]:
    """Saetze, ohne an Ordinalzahlen zu zerreissen.

    Ein Blick hinter den Punkt reicht nicht: „25. Mai" und „2018. Danach"
    sehen fuer einen Lookbehind gleich aus (Ziffer + Punkt), sind aber
    verschieden. Entscheidend ist das **naechste Wort**: steht dort ein
    Monatsname, ist der Punkt eine Ordinalzahl und der Satz geht weiter.

    Diese Unterscheidung ist der Grund, warum die DSGVO anfangs kein Datum
    lieferte: der Satz zerfiel in „Sie gilt ab dem 25." und „Mai 2018."
    """
    teile: List[str] = []
    start = 0
    for m in re.finditer(r"[.;:]\s+", text or ""):
        davor = text[start:m.start()]
        danach = text[m.end():m.end() + 14]
        letztes = re.search(r"(\d+)$", davor.strip())
        naechstes = re.match(r"([A-Za-zÄÖÜäöüß]+)", danach)
        if (
            letztes
            and len(letztes.group(1)) <= 2
            and naechstes
            and naechstes.group(1).lower() in MONATE
        ):
            continue  # Ordinalzahl, kein Satzende
        teile.append(davor)
        start = m.end()
    teile.append((text or "")[start:])
    return [t.strip() for t in teile if t.strip()]


def anordnungen(normtext: str, norm_id: str) -> List[Dict[str, Any]]:
    """Alle Geltungsanordnungen **eines Normtexts**, mit Belegsatz.

    Rueckgabe je Fund: `art` (inforce|efficacy|gestaffelt|relativ|fremdbezug),
    `datum` (ISO oder None), `umfang` ("instrument" oder der gestaffelte Teil),
    `sicher` (Subjekt im selben Satz benannt), `satz` (der Belegsatz).
    """
    treffer: List[Dict[str, Any]] = []
    segmente = [_LEAD.sub("", s) for s in _segmente(normtext)]
    vorher = ""

    for satz in segmente:
        if not satz:
            continue
        if _FREMDBEZUG.search(satz):
            treffer.append({
                "art": "fremdbezug", "datum": None, "umfang": "instrument",
                "sicher": False, "norm": norm_id, "satz": satz[:220],
            })
        for m in _GESTAFFELT.finditer(satz):
            datum = _iso(m.group("jahr"), m.group("monat"), m.group("tag"))
            if not datum:
                continue
            treffer.append({
                "art": "gestaffelt", "datum": datum,
                "umfang": re.sub(r"\s+", " ", m.group("umfang")).strip()[:120],
                "sicher": True, "norm": norm_id, "satz": satz[:220],
            })
        for m in _GANZ.finditer(satz):
            datum = _iso(m.group("jahr"), m.group("monat"), m.group("tag"))
            if not datum:
                continue
            treffer.append({
                "art": _art(satz), "datum": datum, "umfang": "instrument",
                "sicher": True, "norm": norm_id, "satz": satz[:220],
            })
            break
        else:
            m = _PRON.match(satz)
            if m:
                datum = _iso(m.group("jahr"), m.group("monat"), m.group("tag"))
                # Pronomen nur mit Kontext: der vorige Satz muss das Instrument
                # benennen. „Sie gilt ab" allein ist kein Beleg.
                nennt = bool(re.search(INSTR, vorher))
                if datum and nennt:
                    treffer.append({
                        "art": _art(satz), "datum": datum, "umfang": "instrument",
                        "sicher": False, "norm": norm_id, "satz": satz[:220],
                    })
        if _RELATIV.search(satz) and not any(
            t["norm"] == norm_id and t["satz"] == satz[:220] for t in treffer
        ):
            treffer.append({
                "art": "relativ", "datum": None, "umfang": "instrument",
                "sicher": True, "norm": norm_id, "satz": satz[:220],
            })
        vorher = satz
    return treffer


def _instrument(norm_id: str) -> str:
    return norm_id.split("_Art_")[0].split("_Sec_")[0]


def pruefe() -> Dict[str, Any]:
    """Ernte ueber den ganzen Korpus, je Instrument zusammengefasst."""
    from corpus.statute_excerpt import _corpus, _text_of

    korpus = _corpus()
    je_instrument: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for norm_id in sorted(korpus):
        text, _ = _text_of(korpus[norm_id])
        if not text:
            continue
        for fund in anordnungen(text, norm_id):
            je_instrument[_instrument(norm_id)].append(fund)

    from corpus.caselaw_analyzer import STATUTE_EPOCHS
    mit_epoche = {e["instrument_id"] for e in STATUTE_EPOCHS}

    # Ein Ganz-Instrument-Datum ist **eindeutig**, wenn genau ein absolutes
    # Datum vorliegt und kein Fremdbezug daneben steht. Zwei verschiedene
    # Daten waeren zwei Antworten; der Fremdbezug ist der EUV-Fall.
    eindeutig: Dict[str, Dict[str, Any]] = {}
    mehrdeutig: List[Dict[str, Any]] = []
    for instrument, funde in sorted(je_instrument.items()):
        ganz = [f for f in funde if f["umfang"] == "instrument" and f["datum"]]
        fremd = [f for f in funde if f["art"] == "fremdbezug"]
        gestaffelt = [f for f in funde if f["art"] == "gestaffelt"]
        if not ganz:
            continue
        daten = sorted({f["datum"] for f in ganz})
        eintrag = {
            "instrument": instrument,
            "daten": daten,
            "gestaffelt": sorted({f["datum"] for f in gestaffelt}),
            "belege": ganz,
            "fremdbezug": fremd,
            "schon_epoche": instrument in mit_epoche,
        }
        if len(daten) == 1 and not fremd and not gestaffelt:
            eindeutig[instrument] = eintrag
        else:
            mehrdeutig.append(eintrag)

    ohne_beleg = sorted(
        i for i in {_instrument(k) for k in korpus} if i not in je_instrument
    )
    return {
        "instrumente": len({_instrument(k) for k in korpus}),
        "mit_anordnung": len(je_instrument),
        "eindeutig": eindeutig,
        "mehrdeutig": mehrdeutig,
        "ohne_anordnung": ohne_beleg,
        "je_instrument": {k: v for k, v in je_instrument.items()},
    }


def render(e: Dict[str, Any]) -> str:
    zeilen = [
        "# Geltungsanordnungen im Gesetzestext",
        "",
        "Welche Instrumente sagen selbst, wann sie gelten — und mit welchem Datum.",
        "",
        "## Zahlen",
        "",
        f"- Instrumente im Korpus: **{e['instrumente']}**",
        f"- mit einer Geltungsanordnung (auch relativ): **{e['mit_anordnung']}**",
        f"- mit einem **eindeutigen absoluten** Datum: **{len(e['eindeutig'])}**",
        f"- mit mehreren oder fremdbezogenen Daten: **{len(e['mehrdeutig'])}**",
        f"- gar keine Anordnung im Text: **{len(e['ohne_anordnung'])}**",
        "",
        "## Eindeutig, und deshalb uebernehmbar",
        "",
    ]
    if e["eindeutig"]:
        zeilen += ["| Instrument | Datum | Art | Beleg |", "|---|---|---|---|"]
        for instrument, info in sorted(e["eindeutig"].items()):
            f = info["belege"][0]
            zeilen.append(
                f"| `{instrument}` | {info['daten'][0]} | {f['art']} | "
                f"`{f['norm']}` |"
            )
        zeilen.append("")
    else:
        zeilen += ["Keine.", ""]

    zeilen += [
        "## Mehrdeutig — und warum das ein Befund ist",
        "",
    ]
    if e["mehrdeutig"]:
        for info in e["mehrdeutig"]:
            gruende = []
            if len(info["daten"]) > 1:
                gruende.append("mehrere Daten: " + ", ".join(info["daten"]))
            if info["gestaffelt"]:
                gruende.append("gestaffelt: " + ", ".join(info["gestaffelt"]))
            if info["fremdbezug"]:
                gruende.append("verweist auf Inkrafttreten eines anderen Vertrags")
            zeilen.append(f"**`{info['instrument']}`** — " + "; ".join(gruende))
            for f in info["belege"][:2]:
                zeilen.append(f"  - `{f['norm']}`: „{f['satz']}“")
            zeilen.append("")
    else:
        zeilen += ["Keine.", ""]

    zeilen += [
        "## Was das fuer die Zeitmaschine heisst",
        "",
        "Ein Datum je Instrument ist zu grob, und der Grund steht im Text: der",
        "AI Act gilt in Kraft, wird aber in vier Stufen anwendbar. Wer ein",
        "`valid_from` setzt, waehlt eine dieser Stufen und verschweigt die",
        "anderen. Das ist kein Datenmangel — es ist eine Modellgrenze.",
        "",
        "Umgekehrt gilt: die 54 Instrumente ohne Epoche haben nicht alle",
        "„kein Datum“. Sie haben ein **relatives** („am zwanzigsten Tag nach",
        "der Veroeffentlichung“) oder gar keines. Der Unterschied ist der",
        "zwischen „nicht im Text“ und „nicht in Ziffern im Text“ — und dieses",
        "Modul liest nur Ziffern.",
        "",
    ]
    if e["ohne_anordnung"]:
        zeilen += [
            "Ohne jede Anordnung im Korpus (kein Satz nennt Inkrafttreten oder",
            "Geltung): " + ", ".join(f"`{i}`" for i in e["ohne_anordnung"][:20])
            + (" …" if len(e["ohne_anordnung"]) > 20 else ""),
            "",
        ]
    return "\n".join(zeilen)


def main() -> None:
    ergebnis = pruefe()
    print(render(ergebnis))
    out = os.path.join(ROOT_DIR, "GELTUNGSANORDNUNGEN.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(ergebnis) + "\n")
    print(f"geschrieben: {os.path.relpath(out, ROOT_DIR)}", file=sys.stderr)


if __name__ == "__main__":
    main()
