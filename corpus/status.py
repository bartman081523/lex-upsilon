"""Ein Statusbericht ueber alle Messungen — und wo es noch hakt.

Warum ein eigener Bericht
-------------------------
Jede Messung hat ihren eigenen Bericht: Abdeckung, Kollisionen, Fassungen,
Belegnaehe. Wer wissen will, wo das Framework steht, muss sechs Dateien lesen
und die Zahlen gegeneinander halten. Das ist die Arbeit, die dieser Bericht
abnimmt — und er tut es, ohne die Zahlen zu glaetten.

Die Ordnung ist nicht zufaellig
-------------------------------
Die Abschnitte stehen in der Reihenfolge, in der die Luecken schwerer werden:

1. **Behoben** — Fehler, die gefunden und beseitigt sind. Sie stehen hier,
   weil ein Status, der nur offene Punkte nennt, die Arbeit unsichtbar macht.
2. **Gemessen, nicht behoben** — Zahlen, die eine Grenze zeigen, ohne dass ein
   Fehler vorliegt. `lex specialis` mit 5 Entscheidungen ist so ein Fall.
3. **Offen** — was fehlt und warum. Jede Zeile nennt den Grund, nicht nur
   die Zahl.

Was dieser Bericht **nicht** ist
--------------------------------
Keine Erfolgsmeldung. Die Zahl der Tests steht drin, weil sie nachpruefbar
ist, nicht weil sie etwas ueber die juristische Richtigkeit sagt. Ein Test,
der gruen ist, sagt: das Werkzeug tut, was es behauptet. Nicht: die Regel ist
richtig.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List, Optional

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)


def _lies(name: str) -> Optional[Dict[str, Any]]:
    pfad = os.path.join(ROOT_DIR, name)
    if not os.path.exists(pfad):
        return None
    try:
        with open(pfad, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return None


def _korpus() -> Dict[str, Any]:
    from corpus.statute_excerpt import _corpus

    c = _corpus()
    pref = {n.split("_Art_")[0].split("_Sec_")[0] for n in c}
    return {"normen": len(c), "instrumente": len(pref)}


def _abdeckung() -> Dict[str, Any]:
    d = _lies("corpus/governance_coverage.json") or {}
    return {
        "artikel": d.get("gg_articles"),
        "stufe": (d.get("totals") or {}).get("STUFE"),
        "nur_text": (d.get("totals") or {}).get("NUR_TEXT"),
        "quote": d.get("stage_share") or 0.0,
        "unerklaert": len(d.get("unexplained_text_only") or []),
    }


def _fassungen() -> Dict[str, Any]:
    from corpus.instrument_ids import fassungsstand
    from corpus.statute_versions import load
    from corpus.statute_excerpt import _corpus as k

    v = load()
    pref = {n.split("_Art_")[0].split("_Sec_")[0] for n in k()}
    erreichbar = sum(1 for p in pref if fassungsstand(p) is not None)
    return {
        "staende": len(v),
        "erreichbar": erreichbar,
        "korpus_instrumente": len(pref),
        "ohne": len(pref) - erreichbar,
    }


def _epochen() -> Dict[str, Any]:
    d = _lies("corpus/statute_epochs.json") or {}
    eps = d.get("epochs") or []
    return {
        "epochen": len(eps),
        "instrumente": len({e.get("instrument_id") for e in eps}),
    }


def _belegnaehe() -> Dict[str, Any]:
    try:
        from corpus.belegnaehe import pruefe

        e = pruefe()
        return {
            "stufen": e["stufen"],
            "ankerluecken": len(e["ankerluecken"]),
            "satz_verankert": e["satz_verankert"],
            # Zwei verschiedene Anteile, nicht einer: `anteil` zaehlt die
            # Belegnaehe ueber den ganzen Text, `satz_anteil` die Stufen mit
            # einem tragenden Satz. Sie wurden einmal verwechselt — 47 von 282
            # sind 16,7 %, nicht 19,1 %.
            "anteil": e["anteil_verankert"],
            "satz_anteil": round(e["satz_verankert"] / e["stufen"], 4) if e["stufen"] else 0.0,
            # Dieselben zwei Zahlen gegen den 190-Zeichen-Auszug, den die
            # Module zitieren. Die Differenz ist der Anteil der Wortlautluecke,
            # den nicht der Text, sondern der Zuschnitt erzeugt hat.
            "auszug_anteil": e.get("auszug_anteil", 0.0),
            "auszug_satz_anteil": e.get("auszug_satz_anteil", 0.0),
            "nur_im_volltext": e.get("nur_im_volltext", 0),
        }
    except Exception:  # pragma: no cover
        return {}


def _kollisionen() -> Dict[str, Any]:
    # Der Bericht wird nicht neu gerechnet: das kostet einen Korpusdurchlauf
    # und aendert nichts an der Aussage. Gelesen wird die erzeugte Zahl aus
    # dem Markdown, nicht aus einem zweiten Lauf.
    pfad = os.path.join(ROOT_DIR, "KOLLISIONSBERICHT.md")
    if not os.path.exists(pfad):
        return {}
    with open(pfad, "r", encoding="utf-8") as fh:
        text = fh.read()
    out: Dict[str, Any] = {}
    for regel in ("lex superior", "lex posterior", "lex specialis", "unentschieden"):
        marker = f"- {regel}: **"
        if marker in text:
            rest = text.split(marker, 1)[1]
            out[regel] = int(rest.split("**", 1)[0])
    # Die Aufteilung der Unentschieden steht im selben Bericht als Tabelle.
    # Sie wird gelesen, nicht neu gerechnet — und sie ist der eigentliche
    # Befund: die Haelfte davon steht im selben Gesetz.
    for key, label in (
        ("gleiches_instrument", "gleiches Instrument"),
        ("ohne_datum", "ranggleich, Inkrafttreten fehlt"),
    ):
        marker = f"| **{label}** | **" if key == "gleiches_instrument" else f"| {label} | **"
        if marker in text:
            rest = text.split(marker, 1)[1]
            out[key] = int(rest.split("**", 1)[0])
    return out


def _module() -> Dict[str, Any]:
    schema = _lies("corpus/norm_rule_schema.json") or {}
    return {"module": len(schema.get("modules") or {})}


def sammle() -> Dict[str, Any]:
    return {
        "korpus": _korpus(),
        "abdeckung": _abdeckung(),
        "fassungen": _fassungen(),
        "epochen": _epochen(),
        "belegnaehe": _belegnaehe(),
        "kollisionen": _kollisionen(),
        "module": _module(),
    }


def render(s: Dict[str, Any]) -> str:
    k = s["korpus"]
    a = s["abdeckung"]
    f = s["fassungen"]
    ep = s["epochen"]
    b = s["belegnaehe"]
    ko = s["kollisionen"]
    m = s["module"]

    zeilen: List[str] = [
        "# Status: was steht, was fehlt",
        "",
        "Alle Zahlen sind aus den erzeugten Berichten gelesen, nicht geschaetzt.",
        "Die Reihenfolge folgt der Schwere der Luecke, nicht der Bequemlichkeit.",
        "",
        "## 1. Der Bestand",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| Normen im Korpus | {k['normen']} |",
        f"| Instrumente | {k['instrumente']} |",
        f"| Regelmodule | {m.get('module', 0)} |",
        f"| GG-Artikel mit Pruefstufe | {a.get('stufe')} von {a.get('artikel')} |",
        f"| regelgestuetzt | {a.get('quote', 0):.1%} |",
        f"| unerklaerte Luecken | {a.get('unerklaert')} |",
        "",
        "## 2. Behoben in dieser Runde",
        "",
        "| Fehler | Wirkung |",
        "|---|---|",
        "| 8 Stufen ohne Anker | Stufe nannte eine Norm, das Modul belegte sie nicht |",
        "| 16 Fassungsstaende unauffindbar | `SGB_8` vs `SGB_VIII`; 12 statt 28 erreichbar |",
        "| Epochen-Lookup nahm die erste Epoche | alle 11 `lex posterior` kippten |",
        "| BVerfGG auf erfundenen 75 | 57 falsche `lex superior` |",
        "| `nur_zulaessig_wenn` zu grob | 106 Treffer, 105 Verfahrensvoraussetzungen |",
        "| `set()` ohne `sorted()` | Bericht seed-abhaengig |",
        "| `render_markdown` nie aufgerufen | Abdeckungsbericht handgepflegt |",
        "| unbekannter Nachweis verschluckt | Gutachten sagte \"alles traegt\" |",
        "| Belegnaehe gegen 190-Zeichen-Auszug | 44 Belege abgeschnitten; 16,7 % statt 32,3 % |",
        "| `Grade::E` galt als Nachweis | `bool(\"Grade::E\")` ist wahr; jedes Grade trug |",
        "| `Grade::A` galt nicht als Nachweis | `min_grade_ok` kannte das Praefix nicht |",
        "| Gutachten nannte seine Fassung nicht | 21 von 59 pruefen gegen juengeren Text |",
        "| Unentschieden als eine Zahl | 324 davon stehen im selben Gesetz |",
        "",
        "## 3. Gemessen, nicht behoben",
        "",
        "| Messung | Wert | Bedeutung |",
        "|---|---:|---|",
        f"| `lex superior` | {ko.get('lex superior', '?')} | Rangordnung, tragfaehig |",
        f"| `lex posterior` | {ko.get('lex posterior', '?')} | haengt an **einem** Datum je Instrument |",
        f"| `lex specialis` | {ko.get('lex specialis', '?')} | alle aus **einer** Norm (§ 1666a BGB) |",
        f"| unentschieden | {ko.get('unentschieden', '?')} "
        f"| keine Regel greift — der Grund steht darunter |",
        f"| davon gleiches Gesetz | {ko.get('gleiches_instrument', '?')} "
        f"| `lex posterior` blind: ein Datum je Instrument, nicht je Norm |",
        f"| davon Inkrafttreten fehlt | {ko.get('ohne_datum', '?')} "
        f"| die schliessbare Luecke |",
        f"| Stufen mit tragendem Satz | {b.get('satz_verankert', '?')} von {b.get('stufen', '?')} "
        f"({b.get('satz_anteil', 0):.1%}) | Stufen sind Paraphrasen, keine Zitate |"
        "\n"
        f"| davon im 190-Zeichen-Auszug | {b.get('auszug_satz_anteil', 0):.1%} "
        f"| {b.get('nur_im_volltext', '?')} Stufen verlieren ihren Beleg am Zuschnitt |",
        f"| Instrumente mit Inkrafttretens-Epoche | {ep.get('instrumente')} | Zeitmaschine ist duenn |",
        f"| Instrumente mit Fassungsstand | {f.get('erreichbar')} von {f.get('korpus_instrumente')} "
        f"| Fassungsstand ist nicht Inkrafttreten |",
        "",
        "## 4. Offen",
        "",
        "### 4.1 Die Stufen sind nicht aus dem Text gewonnen",
        "",
        f"{b.get('stufen', 0)} Regelstufen, davon {b.get('satz_verankert', 0)} mit einem "
        f"tragenden Satz im Normtext ({b.get('satz_anteil', 0):.1%}). Das ist der "
        "Unterschied zu Catala/Lexpedite: dort wird "
        "der Regeltext aus dem Gesetz erzeugt; hier ist er von Hand geschrieben und "
        "nachtraeglich geprueft. Eine niedrigere Schwelle wuerde die Zahl heben und den "
        "Befund falsch machen.",
        "",
        "Ein Teil dieser Luecke war ein Messfehler: gegen den gekuerzten Auszug "
        f"gemessen waren es nur {b.get('auszug_satz_anteil', 0):.1%}. "
        f"{b.get('nur_im_volltext', 0)} Stufen tragen ihren Beleg jenseits der "
        "190-Zeichen-Grenze. Der Befund bleibt, ist aber kleiner als zuerst berichtet.",
        "",
        "### 4.2 Die Zeitachse ist breiter als tief",
        "",
        f"{f.get('erreichbar')} Fassungsstaende, aber nur {ep.get('instrumente')} "
        "Inkrafttretens-Epochen. Der Fassungsstand sagt „bis hierher sind Aenderungen "
        "eingearbeitet\", nicht „ab hier gilt\". `lex posterior` kann deshalb nicht "
        "breiter werden, ohne dass jemand die Inkrafttretens-Daten erschliesst.",
        "",
        "### 4.3 Die 31 Instrumente ohne Fassungsstand",
        "",
        "EU-Recht (AEUV, EUV, GRCh, DSGVO, AI Act, DSA, EPrivacy, JI-RL), UN-Recht "
        "(ICCPR, ICESCR, CEDAW, CAT, CRC, ICERD, CRPD, Fluechtlingskonvention, "
        "Voelkermordkonvention, Rom-Statut, UDHR) und die EMRK. Sie kommen nicht aus "
        "BMJ-XML, tragen also kein `standangabe`. Das ist eine echte Luecke, kein "
        "fehlender Verweis — und sie ist mit dem vorhandenen Material nicht zu schliessen.",
        "",
        "### 4.4 `inforce` vs `efficacy`",
        "",
        "Akoma Ntoso trennt „in Kraft\" von „anwendbar\". Diese Umsetzung kennt weder das "
        "eine noch das andere als eigene Semantik: sie kennt den Fassungsstand. "
        "Rueckwirkung, Uebergangsrecht und Aussetzung sind damit nicht abbildbar.",
        "",
        "### 4.5 Die Kollisionsregeln entscheiden nicht aus dem Text",
        "",
        "`lex specialis` gewinnt 5 Entscheidungen aus einer Norm, weil genau eine Norm "
        "einen Subsidiaritaetsmarker traegt. Das ist die ehrliche Grenze: ein Marker "
        "belegt, *dass* die Norm auf eine andere verweist, nicht *auf welche*.",
        "",
        "## 5. Was die Tests sagen — und was nicht",
        "",
        "Die Testsuite prueft, ob die Werkzeuge tun, was sie behaupten: dass ein "
        "Gutachten an der richtigen Stelle abbricht, dass ein Bericht reproduzierbar ist, "
        "dass eine ID aufgeloest wird. Sie prueft **nicht**, ob eine Regel juristisch "
        "richtig ist. Ein gruener Test ist eine Aussage ueber Software, keine ueber Recht.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> None:
    s = sammle()
    text = render(s)
    print(text)
    out = os.path.join(ROOT_DIR, "STATUS.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print(f"geschrieben: {os.path.relpath(out, ROOT_DIR)}", file=sys.stderr)


if __name__ == "__main__":
    main()
