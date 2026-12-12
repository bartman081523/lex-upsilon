"""Prueft, ob jede Regelstufe ihren Gesetzestext im Modul belegt hat.

Die Frage
---------
Eine Stufe sagt: „Der Verwaltungsakt ist begruendet" und nennt `VWVFG_Sec_39`.
Das erzeugte Modul schreibt den Gesetzestext-Auszug als `law`-Anker — aber nur
fuer Normen, die in `target_norms` stehen. Fehlt die Norm dort, prueft die
Stufe gegen einen Text, den das Modul **nicht zitiert**.

Das ist derselbe Fehlertyp wie ein Zitat ohne Quelle: die Aussage steht da, der
Beleg fehlt. Acht solcher Faelle gab es im Korpus (z. B. `GG_Art_61` in
`bundesregierung`), alle im Korpus vorhanden, keiner erfunden.

Zwei getrennte Befunde
----------------------
1. **Ankerluecke**: Stufennorm fehlt in `target_norms`. Behebbar durch
   Ergaenzen — der Text ist da.
2. **Wortlautluecke**: der `ask`-Satz ist eine Paraphrase, kein Zitat. Nicht
   behebbar ohne den Text umzuschreiben; messbar ist nur, wie weit die
   Paraphrase vom Wortlaut entfernt ist.

Der zweite Befund ist der wichtigere, weil er die Grenze des Ansatzes zeigt:
von 282 Stufen sind nur 47 mit dem Normtext nahezu wortgleich verankert
(>= 0.6). Die Stufen sind juristische Abstraktionen, keine Ableitungen aus dem
Wortlaut. Bei >= 0.8 sind es 8, bei >= 0.9 sind es 3 — das ist die
eigentliche Wortlautgrenze.

Wogegen gemessen wird
---------------------
Gegen den **Volltext** aus dem Korpus, nicht gegen den 190-Zeichen-Auszug, den
die Module zitieren. Eine fruehere Fassung maß gegen den Auszug und meldete
16,7 %; im Volltext sind es 32,3 %. Der Unterschied war kein Textbefund,
sondern der Zuschnitt des Zitats. Beide Zahlen stehen im Bericht, die
Differenz (`nur_im_volltext`) ebenfalls — sonst saehe die Korrektur wie eine
nachtraegliche Schoenung aus.

Was dieses Modul **nicht** tut
------------------------------
Es entscheidet nicht, ob eine Paraphrase richtig ist. Eine Stufe kann den
Normtext korrekt zusammenfassen und trotzdem die falsche Voraussetzung
pruefen. Wortueberlappung ist ein Indikator fuer Belegnaehe, kein Beweis.
"""

from __future__ import annotations

import collections
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

SCHEMA_PATH = os.path.join(ROOT_DIR, "corpus", "norm_rule_schema.json")

# Ab dieser Wortueberlappung gilt ein `ask` als am Wortlaut verankert. Die
# Schwelle ist eine Konvention, keine Messung: 0.5 heisst „die Haelfte der
# laengeren Woerter steht im Normtext". Sie ist bewusst niedrig, damit der
# Befund nicht durch eine strenge Schwelle geschoent wird.
SCHWELLE = 0.5

# Woerter, die in juristischen Paraphrasen haeufig sind und im Normtext
# zwangslaeufig vorkommen. Sie zaehlen nicht als Belegnaehe, sonst misst die
# Zahl die Verwandtschaft der Rechtssprache mit sich selbst.
STOPP = frozenset({
    "einer", "eines", "einem", "einen", "diese", "dieser", "dieses", "diesem",
    "durch", "wurde", "wurden", "worden", "sowie", "soweit", "sofern", "damit",
    "dabei", "hierbei", "keine", "keinen", "keiner", "muss", "müssen", "kann",
    "koennen", "koennen", "sind", "ist", "hat", "haben", "wird", "werden",
    "auch", "nicht", "oder", "aber", "nach", "ueber", "über", "unter", "zwischen",
    "gegen", "ohne", "beim", "vom", "zum", "zur", "des", "der", "die", "das",
    "den", "dem", "ein", "eine", "als", "auf", "aus", "bei", "fuer", "für",
    "von", "vor", "wie", "wenn", "dass", "sein", "seine", "ihre", "ihrer",
})


def _normtext(norm: str, auszug: bool = False) -> Optional[str]:
    """Der Normtext, oder None, wenn der Korpus ihn nicht fuehrt.

    `auszug=True` liefert den gekuerzten Auszug, wie ihn die Module zitieren;
    ohne Flag den Volltext. Der Unterschied ist nicht kosmetisch: der Auszug
    bricht nach 190 Zeichen ab, und eine fruehere Fassung dieses Moduls maß
    gegen diesen Abbruch. 44 Stufen hatten ihren Beleg im Volltext und galten
    deshalb als unbelegt.
    """
    try:
        from corpus.statute_excerpt import excerpt, volltext
    except Exception:  # pragma: no cover
        return None
    if auszug:
        found = excerpt(norm)
        return found[1] if found else None
    return volltext(norm)


def _woerter(text: str) -> List[str]:
    """Inhaltswoerter, auf 6 Zeichen gestemmt.

    Der Stamm ist noetig, nicht bequem: „eingebracht" / „eingebrachten",
    „Verwaltungsakt" / „Verwaltungsaktes" sind dasselbe Wort. Ohne Stamm
    misst der Vergleich die Flexion, nicht die Belegnaehe — und das Ergebnis
    saehe schlechter aus, als es ist. Genau das war ein frueherer Messfehler
    hier: 6,4 % statt 18,4 %.
    """
    roh = re.findall(r"[a-zäöüß]{5,}", (text or "").lower())
    return [w[:6] for w in roh if w not in STOPP]


def belegnaehe(ask: str, normtext: str) -> float:
    """Anteil der `ask`-Woerter, die im Normtext stehen. 0.0 bis 1.0."""
    a = _woerter(ask)
    if not a:
        return 0.0
    t = set(_woerter(normtext))
    return sum(1 for w in a if w in t) / len(a)


def _saetze(text: str) -> List[str]:
    """Saetze des Auszugs. Ein Auszug mit einem Satz ergibt einen Satz.

    Eine fruehere Fassung verlangte `len(satz) > 20` und verwarf damit
    einsaetzige Auszuege wie Art. 31 GG („Bundesrecht bricht Landesrecht.")
    — der Befund „kein Satz gefunden" war dann ein Artefakt der Filterung,
    nicht eine Luecke im Korpus.
    """
    teile = re.split(r"(?<=[.;:])\s+", text or "")
    return [t.strip() for t in teile if t.strip()]


def traegender_satz(ask: str, normtext: str) -> Tuple[float, str]:
    """Der Satz des Auszugs mit der hoechsten Belegnaehe zum Stufensatz."""
    a = set(_woerter(ask))
    if not a:
        return 0.0, ""
    best = (0.0, "")
    for satz in _saetze(normtext):
        b = set(_woerter(satz))
        if not b:
            continue
        wert = len(a & b) / len(a)
        if wert > best[0]:
            best = (wert, satz)
    return best


def pruefe(schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Anker- und Wortlautluecken ueber alle Module."""
    if schema is None:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
            schema = json.load(fh)

    ankerluecken: List[Dict[str, str]] = []
    wortlautluecken: List[Dict[str, Any]] = []
    ohne_normtext: List[Dict[str, str]] = []
    stufen = 0
    verankert = 0
    naehe_summe = 0.0
    naehe_gezaehlt = 0
    satz_verankert = 0
    # Dieselben zwei Zaehler, gemessen gegen den gekuerzten Auszug. Sie werden
    # mitberichtet, weil die Differenz der beiden Zahlen der Befund ist: sie
    # beziffert, wie viel der Wortlautluecke ein Zuschnitt war und wie viel
    # im Text liegt.
    auszug_verankert = 0
    auszug_satz_verankert = 0
    auszug_gezaehlt = 0
    # Stufen, deren tragender Satz im Volltext belegt ist, im Auszug aber
    # abgeschnitten war. Sie muessen hier gezaehlt werden und nicht aus der
    # Lueckenliste abgeleitet: genau diese Stufen sind ja **keine** Luecke
    # mehr und stehen deshalb nicht in `wortlautluecken`.
    nur_im_volltext = 0

    for slug in sorted(schema.get("modules", {})):
        modul = schema["modules"][slug]
        target = set(modul.get("target_norms", []))
        for stufe in modul.get("stages", []):
            norm = stufe.get("norm")
            if not norm:
                continue
            stufen += 1
            if norm not in target:
                ankerluecken.append({
                    "modul": slug,
                    "stufe": stufe.get("name", ""),
                    "norm": norm,
                })
            text = _normtext(norm)
            if text is None:
                ohne_normtext.append({
                    "modul": slug, "stufe": stufe.get("name", ""), "norm": norm,
                })
                continue
            ask = stufe.get("ask", "")
            wert = belegnaehe(ask, text)
            satz_wert, satz = traegender_satz(ask, text)
            naehe_summe += wert
            naehe_gezaehlt += 1

            auszug = _normtext(norm, auszug=True)
            if auszug is not None:
                auszug_gezaehlt += 1
                auszug_wert = belegnaehe(ask, auszug)
                auszug_satz_wert, _ = traegender_satz(ask, auszug)
                if auszug_wert >= SCHWELLE:
                    auszug_verankert += 1
                if auszug_satz_wert >= SCHWELLE:
                    auszug_satz_verankert += 1
            else:
                auszug_wert = 0.0
                auszug_satz_wert = 0.0

            if wert >= SCHWELLE:
                verankert += 1
            else:
                wortlautluecken.append({
                    "modul": slug,
                    "stufe": stufe.get("name", ""),
                    "norm": norm,
                    "belegnaehe": round(wert, 3),
                    "satz_belegnaehe": round(satz_wert, 3),
                    # Der Auszugswert steht daneben, damit sichtbar bleibt, ob
                    # die Luecke im Text liegt oder im Zuschnitt des Zitats.
                    "auszug_belegnaehe": round(auszug_wert, 3),
                    "auszug_satz_belegnaehe": round(auszug_satz_wert, 3),
                    "ask": ask,
                    "satz": satz[:200],
                })
            # Der tragende Satz ist die schaerfere Frage: findet sich ueberhaupt
            # ein Satz im Normtext, der den Stufensatz traegt? Der Volltext kann
            # viele Woerter teilen und trotzdem keinen Satz enthalten, der die
            # Voraussetzung ausspricht.
            if satz_wert >= SCHWELLE:
                satz_verankert += 1
                if auszug_satz_wert < SCHWELLE:
                    nur_im_volltext += 1

    nach_modul = collections.Counter(w["modul"] for w in wortlautluecken)
    return {
        "stufen": stufen,
        "ankerluecken": ankerluecken,
        "wortlautluecken": wortlautluecken,
        "ohne_normtext": ohne_normtext,
        "verankert": verankert,
        "satz_verankert": satz_verankert,
        "auszug_verankert": auszug_verankert,
        "auszug_satz_verankert": auszug_satz_verankert,
        "auszug_gezaehlt": auszug_gezaehlt,
        "nur_im_volltext": nur_im_volltext,
        "schwelle": SCHWELLE,
        "anteil_verankert": round(verankert / stufen, 4) if stufen else 0.0,
        "satz_anteil": round(satz_verankert / stufen, 4) if stufen else 0.0,
        "auszug_anteil": round(auszug_verankert / stufen, 4) if stufen else 0.0,
        "auszug_satz_anteil": round(auszug_satz_verankert / stufen, 4) if stufen else 0.0,
        "mittlere_belegnaehe": round(naehe_summe / naehe_gezaehlt, 4) if naehe_gezaehlt else 0.0,
        "schwaechste_module": nach_modul.most_common(8),
    }


def render(ergebnis: Dict[str, Any]) -> str:
    zeilen = [
        "# Belegnaehe der Regelstufen zum Gesetzestext",
        "",
        "Eine Stufe nennt eine Norm. Dieses Modul prueft, ob der Normtext im",
        "Modul als `law`-Anker steht **und** ob der Stufensatz im Wortlaut",
        "verankert ist.",
        "",
        "## Zahlen",
        "",
        f"- Regelstufen mit Norm: **{ergebnis['stufen']}**",
        f"- Ankerluecke (Norm nicht in `target_norms`): **{len(ergebnis['ankerluecken'])}**",
        f"- Normtext nicht im Korpus: **{len(ergebnis['ohne_normtext'])}**",
        f"- im Wortlaut verankert, **Volltext** (Belegnaehe >= {ergebnis['schwelle']}): "
        f"**{ergebnis['verankert']}** ({ergebnis['anteil_verankert']:.1%})",
        f"- mit tragendem **Satz im Volltext** (>= {ergebnis['schwelle']}): "
        f"**{ergebnis['satz_verankert']}** ({ergebnis['satz_anteil']:.1%})",
        f"- mittlere Belegnaehe (Volltext): **{ergebnis['mittlere_belegnaehe']:.3f}**",
        "",
        "### Dieselbe Messung gegen den gekuerzten Auszug",
        "",
        "Die Module zitieren 190 Zeichen (`statute_excerpt.MAX_EXCERPT_CHARS`).",
        "Gegen diesen Auszug gemessen sind die Zahlen niedriger — und der",
        "Unterschied ist kein Textbefund, sondern der Zuschnitt des Zitats:",
        "",
        f"- im Wortlaut verankert, **Auszug**: "
        f"**{ergebnis['auszug_verankert']}** ({ergebnis['auszug_anteil']:.1%})",
        f"- mit tragendem **Satz im Auszug**: "
        f"**{ergebnis['auszug_satz_verankert']}** ({ergebnis['auszug_satz_anteil']:.1%})",
        f"- Stufen, deren Beleg **nur** der Volltext zeigt: "
        f"**{ergebnis['nur_im_volltext']}**",
        "",
        "Die zweite Zahl ist die ehrlichere: gemessen wird gegen den Text, den",
        "der Korpus fuehrt, nicht gegen den Ausschnitt, den dieses Framework",
        "selbst gewaehlt hat. Die erste bleibt trotzdem stehen, weil die",
        "Module den Auszug zeigen — wer ein Modul liest, sieht 190 Zeichen.",
        "",
        "## Ankerluecken",
        "",
    ]
    if ergebnis["ankerluecken"]:
        zeilen += ["| Modul | Stufe | Norm |", "|---|---|---|"]
        for e in ergebnis["ankerluecken"]:
            zeilen.append(f"| `{e['modul']}` | `{e['stufe']}` | `{e['norm']}` |")
        zeilen.append("")
    else:
        zeilen += ["Keine. Jede Stufennorm steht als Anker im Modul.", ""]

    zeilen += [
        "## Die Wortlautluecke ist der eigentliche Befund",
        "",
        "Die Ankerluecke ist ein Datenfehler und behebbar. Die Wortlautluecke ist",
        "strukturell: ein Stufensatz ist eine juristische Zusammenfassung, kein",
        "Zitat. Wer aus dem Gesetzestext ableiten will, muss den Satz aus dem",
        "Text gewinnen — und das ist die Arbeit, die dieses Framework noch nicht",
        "leistet.",
        "",
        f"Am schwaechsten belegt sind:",
        "",
    ]
    for modul, anzahl in ergebnis["schwaechste_module"]:
        zeilen.append(f"- `{modul}`: {anzahl} Stufen unter der Schwelle")
    zeilen += [
        "",
        "## Die Grenze",
        "",
        "Wortueberlappung ist ein Indikator fuer Belegnaehe, kein Beweis. Eine",
        "Stufe kann den Normtext korrekt zusammenfassen und trotzdem die falsche",
        "Voraussetzung pruefen. Und sie kann viele Woerter teilen, ohne ihn zu",
        "treffen — deshalb werden Fuellwoerter der Rechtssprache nicht gezaehlt.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> None:
    ergebnis = pruefe()
    print(render(ergebnis))
    out = os.path.join(ROOT_DIR, "BELEGNAEHE.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(ergebnis) + "\n")
    print(f"geschrieben: {os.path.relpath(out, ROOT_DIR)}", file=sys.stderr)


if __name__ == "__main__":
    main()
