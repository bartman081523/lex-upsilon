"""Spezialitaet aus dem Gesetzestext: die Marker, die das Gesetz selbst setzt.

Das Problem mit „Spezialitaet"
------------------------------
`lex specialis` sagt: der engere Tatbestand verdraengt den weiteren. Aber
„enger" ist keine Eigenschaft, die man an der Regelform ablesen kann.
`sboghossian/nomos` zaehlt `requires`-Klauseln und nennt das selbst eine
Schwaeche: *„Real lex specialis is about the domain of the rule, not its
shape."* Eine Norm mit fuenf Nebensaetzen ist nicht spezieller als eine mit
zwei.

Was das Gesetz selbst sagt
--------------------------
Der Gesetzestext enthaelt **ausdrueckliche** Kollisionsmarker. Wer schreibt

    „§ 1666a (1) Massnahmen … sind nur zulaessig, wenn der Gefahr nicht auf
     andere Weise … abgeholfen werden kann"

der sagt damit: diese Norm greift nur, wenn die mildere nicht greift. Das ist
ein Spezialitaetsverhaeltnis, das **im Gesetz steht** — nicht eines, das ein
Parser aus der Syntax ableitet.

Neun Marker, gemessen ueber den Korpus (Zahlen im Bericht):

    gilt nicht            Ausnahme vom Regelfall
    im uebrigen           Abgrenzung („im Uebrigen bleibt es bei …")
    bleibt unberuehrt     Vorbehalt zugunsten einer anderen Norm
    unbeschadet           Vorbehalt zugunsten einer anderen Norm
    soweit nicht          gegenstaendliche Beschraenkung
    nur zulaessig wenn    Subsidiaritaet (milderes Mittel zuerst) — **1** Norm
    vorbehaltlich         Vorbehalt
    tritt zurueck         ausdrueckliche Ruecktrittsanordnung — **0** Treffer
    geht vor              Vergleichsaussage, meist Pflichtenrang — **keine Richtung**

Ein Fehler, den der eigene Befund korrigiert hat
------------------------------------------------
Die erste Fassung des `nur_zulaessig_wenn`-Markers matchte nur
„nur zulaessig … wenn" und lieferte **106** „subsidiaere" Normen. 105 davon
waren Verfahrensvoraussetzungen („Die Klage ist nur zulaessig, wenn …") — sie
sagen nichts ueber eine andere Norm, sondern ueber die Zulaessigkeit des
Antrags. Materielle Subsidiaritaet nennt das mildere Mittel ausdruecklich;
deshalb verlangt der Marker jetzt zusaetzlich `_MILDES_MITTEL`. Ergebnis:
**106 -> 1**. Eine Zahl, die 105-mal falsch ist, ist kein Beleg, sondern ein
Rauschgenerator.

Die Grenze
----------
Ein Marker belegt, dass die Norm **auf eine andere verweist** — nicht auf
welche. `„§ 1666a ist nur zulaessig, wenn …"` nennt keine Norm. Deshalb liefert
dieses Modul **keine** fertigen Paare. Es liefert, was es belegen kann:

    Norm X traegt Marker M an Position P.

Wer daraus ein Paar macht, muss die Zielnorm benennen — und das ist eine
Leseleistung, keine Parserleistung. Ein automatisch geratenes Ziel waere die
Erfindung, die dieses Projekt vermeidet.

Der Nutzen fuer die Kollisionspruefung: wo ein Paar aus dem Zitatapparat
**belegt** ist und eine der beiden Normen einen Subsidiaritaetsmarker traegt,
ist die Richtung der Spezialitaet belegt — nicht geraten.
"""

from __future__ import annotations

import collections
import os
import re
import sys
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.statute_excerpt import _corpus, _text_of  # noqa: E402


@dataclass(frozen=True)
class Marker:
    """Ein Marker mit seiner juristischen Bedeutung.

    `richtung == "subsidiar"` heisst: die Norm greift nur, wenn die mildere
    nicht greift. Das ist die einzige Richtungsaussage, die der Text selbst
    traegt — und damit die einzige, die `lex specialis` belegen kann.

    `braucht_milderes_mittel` unterscheidet **materielle** Subsidiaritaet von
    einer Verfahrensvoraussetzung. Der Unterschied ist wichtig:

        „§ 1666a Massnahmen … sind nur zulaessig, wenn der Gefahr nicht auf
         andere Weise abgeholfen werden kann"
            -> materiell: die Norm greift hinter der milderen zurueck

        „Die Klage ist nur zulaessig, wenn …"
            -> Verfahrensvoraussetzung: sie sagt nichts ueber eine andere Norm

    Ohne diese Unterscheidung lieferte der Scan 106 „subsidiaere" Normen, von
    denen 105 keine waren. Ein Marker, der 105 Fehltreffer produziert, ist
    kein Beleg — er ist ein Rauschgenerator.
    """

    name: str
    pattern: str
    bedeutung: str
    richtung: Optional[str]
    rang: int
    braucht_milderes_mittel: bool = False


# Ein materiell subsidiaerer Normtext nennt das mildere Mittel ausdruecklich.
_MILDES_MITTEL = (
    r"(?:nicht\s+auf\s+andere\s+weise|nicht\s+anders|milderes\s+mittel|"
    r"nicht\s+abgeholfen|nicht\s+auf\s+andere\s+art|anderweitig\s+abgeholfen|"
    r"nicht\s+anders\s+abgewendet|nicht\s+auf\s+andere\s+Weise\s+abgewendet)"
)


MARKER: Tuple[Marker, ...] = (
    Marker(
        "nur_zulaessig_wenn",
        r"\bnur\s+(?:dann\s+)?zul(?:ä|ae)ssig\b[^.]{0,90}\bwenn\b[^.]{0,140}" + _MILDES_MITTEL,
        "materielle Subsidiaritaet: nur zulaessig, wenn das mildere Mittel nicht greift",
        "subsidiar", 5, braucht_milderes_mittel=True,
    ),
    Marker(
        "tritt_zurueck",
        r"\btritt\s+zur(?:ü|ue)ck\b",
        "ausdrueckliche Ruecktrittsanordnung",
        "subsidiar", 5,
    ),
    # `geht_vor` traegt **keine** Richtung. Grund: die 13 Treffer im Korpus
    # sind fast alle kein Normrangvergleich, sondern ein Vergleich von
    # Pflichten, Taetigkeiten, Versicherungen oder eine Verfahrensbeschreibung:
    #
    #   „Die Verpflichtung des Vaters geht der Verpflichtung der Verwandten
    #    der Mutter vor."          -> Unterhaltsrang, nicht Normrang
    #   „Die Taetigkeit als Richter … geht der Taetigkeit als Hochschullehrer
    #    vor."                     -> Nebentaetigkeit
    #   „Zur Erreichung der Ziele des Artikels 170 geht die Union wie folgt
    #    vor."                     -> Verfahrensbeschreibung, kein Vorrang
    #
    # Der Marker bleibt als **Indikator** erhalten (er zeigt eine Stelle, die
    # man lesen muss), aber er darf keine Entscheidung tragen. Wer hier
    # `vorrang` setzt, behauptet einen Normrang, den der Satz nicht nennt.
    Marker(
        "geht_vor",
        r"\bgeht\s+(?:der|die|dem)\b[^.]{0,50}\bvor\b",
        "Vergleichsaussage im Text — meist Pflichtenrang, nicht Normrang",
        None, 1,
    ),
    Marker(
        "soweit_nicht",
        r"\bsoweit\s+nicht\b",
        "gegenstaendliche Beschraenkung: die Norm reicht nur so weit",
        "beschraenkung", 3,
    ),
    Marker(
        "unbeschadet",
        r"\bunbeschadet\b",
        "Vorbehalt zugunsten einer anderen Norm",
        "vorbehalt", 2,
    ),
    Marker(
        "bleibt_unberuehrt",
        r"\bbleibt\s+unber(?:ü|ue)hrt\b",
        "Vorbehalt zugunsten einer anderen Norm",
        "vorbehalt", 2,
    ),
    Marker(
        "vorbehaltlich",
        r"\bvorbehaltlich\b",
        "Vorbehalt",
        "vorbehalt", 2,
    ),
    Marker(
        "gilt_nicht",
        r"\bgilt\s+nicht\b",
        "Ausnahme vom Regelfall",
        "ausnahme", 2,
    ),
    Marker(
        "im_uebrigen",
        r"\bim\s+(?:ü|ue)brigen\b",
        "Abgrenzung: der Rest bleibt bei der allgemeinen Regel",
        "abgrenzung", 1,
    ),
)


@dataclass(frozen=True)
class MarkerFund:
    norm_id: str
    marker: str
    bedeutung: str
    richtung: Optional[str]
    rang: int
    textstelle: str


def _saetze(text: str) -> List[str]:
    """Grobe Satztrennung. Genuegt, um die Fundstelle zu zeigen."""
    teile = re.split(r"(?<=[.;:])\s+", text)
    return [t.strip() for t in teile if t.strip()]


def finde_marker(norm_id: str, text: str) -> List[MarkerFund]:
    """Alle Marker in einem Normtext, mit Satz als Fundstelle."""
    gefunden: List[MarkerFund] = []
    for satz in _saetze(text):
        for m in MARKER:
            if re.search(m.pattern, satz, re.I):
                gefunden.append(MarkerFund(
                    norm_id=norm_id,
                    marker=m.name,
                    bedeutung=m.bedeutung,
                    richtung=m.richtung,
                    rang=m.rang,
                    textstelle=satz[:220],
                ))
    return gefunden


def scan(corpus: Optional[Dict[str, Dict[str, str]]] = None) -> List[MarkerFund]:
    """Alle Marker im Korpus, deterministisch sortiert."""
    corpus = corpus if corpus is not None else _corpus()
    out: List[MarkerFund] = []
    for norm_id in sorted(corpus):
        text, _lang = _text_of(corpus[norm_id])
        if not text:
            continue
        out.extend(finde_marker(norm_id, text))
    return out


def by_norm(funde: Iterable[MarkerFund]) -> Dict[str, List[MarkerFund]]:
    out: Dict[str, List[MarkerFund]] = collections.defaultdict(list)
    for f in funde:
        out[f.norm_id].append(f)
    return dict(out)


def staerkster(funde: Sequence[MarkerFund]) -> Optional[MarkerFund]:
    """Der Marker mit dem hoechsten Rang. None, wenn es keinen gibt."""
    if not funde:
        return None
    return max(funde, key=lambda f: (f.rang, f.marker))


def build_index(funde: Optional[Sequence[MarkerFund]] = None) -> Dict[str, List[MarkerFund]]:
    return by_norm(funde if funde is not None else scan())


def ist_subsidiaer(norm_id: str, index: Dict[str, List[MarkerFund]]) -> bool:
    """Traegt diese Norm einen Subsidiaritaetsmarker?

    Das ist die einzige Frage, die fuer `lex specialis` wirklich zaehlt: wenn
    Norm A nur greift, wenn das mildere Mittel nicht greift, dann ist A die
    speziellere — und die Richtung ist belegt, nicht geraten.
    """
    return any(f.richtung == "subsidiar" for f in index.get(norm_id, ()))


# Die Merkmalsmenge, die eine subsidiaere Norm traegt. Sie ist **echte
# Obermenge** der allgemeinen Merkmalsmenge: eine Norm, die „nur zulaessig ist,
# wenn das mildere Mittel nicht greift", verlangt alles, was die allgemeine
# Norm verlangt, **und zusaetzlich** die Subsidiaritaetspruefung.
#
# Eine fruehere Fassung setzte nur `("subsidiaer",)` gegen die leere Menge.
# Das ist keine Obermenge, sondern ein einseitiges Merkmal — und die
# Obermengen-Regel verlangt Merkmale auf beiden Seiten. Folge: 28 Paare mit
# belegter Subsidiaritaet blieben unentschieden.
ALLGEMEINE_MERKMALE: Tuple[str, ...] = ("tatbestand",)
SUBSIDIAERE_MERKMALE: Tuple[str, ...] = ALLGEMEINE_MERKMALE + ("subsidiaritaet",)


def merkmale(norm_id: str, index: Dict[str, List[MarkerFund]]) -> Tuple[str, ...]:
    """Die Merkmalsmenge einer Norm, soweit der Text sie belegt.

    Allgemeine Norm: `("tatbestand",)`.
    Subsidiaere Norm: `("tatbestand", "subsidiaritaet")` — echte Obermenge.

    Mehr wird nicht behauptet. Eine Norm ohne Marker bekommt **nicht** die
    leere Menge (dann waere sie mit nichts vergleichbar), sondern die
    allgemeine: sie hat einen Tatbestand, das ist alles, was sich sagen laesst.
    """
    if ist_subsidiaer(norm_id, index):
        return SUBSIDIAERE_MERKMALE
    return ALLGEMEINE_MERKMALE


def render(funde: Sequence[MarkerFund]) -> str:
    """Bericht: wie viele Normen welchen Marker tragen, mit Beispielen."""
    pro_marker = collections.Counter(f.marker for f in funde)
    pro_norm = by_norm(funde)
    bedeutung = {m.name: m.bedeutung for m in MARKER}
    richtung = {m.name: m.richtung or "-" for m in MARKER}

    zeilen = [
        "# Kollisionsmarker im Gesetzestext",
        "",
        "Das Gesetz sagt selbst, wann es zuruecktritt. Diese Marker sind",
        "**belegt** — sie stehen im Text, nicht in einer Ableitung aus der",
        "Regelform.",
        "",
        f"- Normen mit mindestens einem Marker: **{len(pro_norm)}**",
        f"- Markerfunde insgesamt: **{len(funde)}**",
        "",
        "| Marker | Normen | Bedeutung | Richtung |",
        "|---|---:|---|---|",
    ]
    for name, anzahl in pro_marker.most_common():
        zeilen.append(
            f"| `{name}` | {anzahl} | {bedeutung.get(name, '')} | {richtung.get(name, '-')} |"
        )
    zeilen.append("")

    subsidiar = sorted(n for n, fs in pro_norm.items() if any(f.richtung == "subsidiar" for f in fs))
    zeilen += [
        "## Subsidiaritaet — die einzige Richtungsaussage",
        "",
        f"**{len(subsidiar)}** Normen sagen ausdruecklich, dass sie nur greifen,",
        "wenn das mildere Mittel nicht greift. Bei diesen ist die Richtung der",
        "Spezialitaet **belegt**, nicht geraten.",
        "",
    ]
    if subsidiar:
        zeilen += ["Beispiele:", ""]
        for norm_id in subsidiar[:12]:
            f = staerkster(pro_norm[norm_id])
            if f:
                zeilen.append(f"- `{norm_id}` — {f.textstelle}")
        zeilen.append("")

    zeilen += [
        "## Die Grenze",
        "",
        "Ein Marker belegt, **dass** die Norm auf eine andere verweist — nicht,",
        "auf welche. `„§ 1666a ist nur zulaessig, wenn …\"` nennt keine Norm.",
        "Deshalb liefert dieses Modul keine fertigen Paare. Wer eines bildet,",
        "muss die Zielnorm benennen; das ist eine Leseleistung.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> None:
    funde = scan()
    print(render(funde))
    out = os.path.join(ROOT_DIR, "KOLLISIONSMARKER.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(funde) + "\n")
    print(f"geschrieben: {os.path.relpath(out, ROOT_DIR)}", file=sys.stderr)


if __name__ == "__main__":
    main()
