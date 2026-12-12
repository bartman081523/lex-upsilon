"""Kollisionsregeln: Rangordnung, Spezialität, Zeitfolge — und der offene Rest.

Warum das hier steht und nicht im Schema
----------------------------------------
`default_scope` in `lex_upsilon.py` loest **Prioritaeten** auf: eine Ausnahme
verdraengt ihre Grundregel, und wenn zwei Zweige ohne Prioritaet aktiv sind,
endet der Lauf mit `BOTTOM(DEFAULT_CONFLICT)`. Das ist Catala-Semantik und
richtig — aber es ist *keine* juristische Kollisionsregel. Es sagt nicht, ob
die Ausnahme lex specialis ist oder lex posterior, und es kann `lex superior`
nicht ausdruecken, weil es keine Rangordnung kennt.

Dieses Modul macht die drei klassischen Regeln explizit und pruefbar:

    lex superior   hoeherrangiges Recht verdraengt niederrangiges
    lex specialis  die speziellere Norm verdraengt die allgemeinere
    lex posterior  die juengere Norm verdraengt die aeltere

Der wichtigste Punkt: **keine dieser Regeln wird stillschweigend angewandt.**
Jede Entscheidung ist ein Datensatz mit Regel, Gewinner, Verlierer und
Begruendung. Wo zwei Regeln kollidieren oder keine greift, lautet das Ergebnis
`UNRESOLVED` mit einem Code — genau wie ein fehlender Nachweis ein `⊥` ergibt
und nicht ein geratenes `false`.

Juristischer Hintergrund (knapp, damit die Rangliste nicht beliebig wirkt)
-------------------------------------------------------------------------
Art. 31 GG: Bundesrecht bricht Landesrecht — die einzige ausdrueckliche
Rangkollisionsnorm des Grundgesetzes. Unionsrecht geniesst Anwendungsvorrang
(nicht Geltungsvorrang) vor nationalem Recht; das ist keine GG-Norm, sondern
Rechtsprechung des BVerfG (BVerfGE 73, 339 — Solange II) und des EuGH.
Voelkerrecht: Art. 25 GG ordnet den allgemeinen Regeln des Voelkerrechts
Vorrang vor Gesetzen an, nicht vor der Verfassung. Vertraege (UN-Charta, EMRK)
stehen nach h.M. auf der Ebene des Zustimmungsgesetzes, nicht darueber.

Die Rangliste unten bildet diese Ordnung ab. Sie ist bewusst **flach** — sie
sagt nur, was hoeher steht, nicht um wieviel. Eine Kardinalzahl waere eine
Genauigkeit, die das Recht nicht hergibt.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# --------------------------------------------------------------------------
# Rangordnung
# --------------------------------------------------------------------------
# Hoehere Zahl = hoeherer Rang. Die Ordnung ist total, damit `lex superior`
# immer entscheiden kann, wenn die Raenge verschieden sind.
#
# Die Quelldaten (`norm_rank` in den Manifesten) benennen dieselbe Sache
# uneinheitlich — `constitutional` und `FEDERAL_CONSTITUTIONAL_PROC` sind
# beides Verfassungsrecht, `federal_statute` und `FEDERAL_STATUTORY_LAW` beides
# einfaches Bundesrecht. `canonical_rank()` fuehrt beide Schreibweisen zusammen;
# unbekannte Werte werden nicht geraten, sondern als `UNBEKANNT` gemeldet.
RANG: Dict[str, int] = {
    # --- Verfassungsrecht ------------------------------------------------
    "constitutional": 100,
    "verfassungsrecht": 100,
    # --- Unionsrecht: Primaerrecht ---------------------------------------
    # Vorrang des Unionsrechts vor nationalem Recht (Anwendungsvorrang).
    # Innerhalb der Union: Primaerrecht (Vertraege, Charta) > Sekundaerrecht.
    "eu_primary_law": 90,
    # --- Voelkerrecht mit Vorrangwirkung (Art. 25 GG) --------------------
    # Allgemeine Regeln des Voelkerrechts: Vorrang vor Gesetzen, nicht vor
    # der Verfassung. Die UN-Charta wird hier eingeordnet.
    "un_charter": 85,
    # --- Unionsrecht: Sekundaerrecht -------------------------------------
    # Verordnung gilt unmittelbar und verdraengt entgegenstehendes
    # nationales Recht; Richtlinie wirkt nach Umsetzung.
    "eu_regulation": 80,
    "eu_directive": 78,
    # --- Verfassungsrechtliches Verfahrensrecht --------------------------
    # BVerfGG regelt das Verfahren vor dem BVerfG. Es ist **einfaches
    # Bundesrecht**: Art. 94 Abs. 2 GG sagt „durch Bundesgesetz\", und § 31
    # BVerfGG verleiht den *Entscheidungen* Gesetzeskraft — nicht dem Gesetz
    # einen hoeheren Rang. Eine Sonderstellung ist institutionell, nicht
    # hierarchisch.
    #
    # Eine fruehere Fassung setzte 75 und begruendete das mit „einfaches
    # Bundesrecht mit Sonderstellung — ueber den uebrigen Bundesgesetzen\".
    # Das war eine erfundene Rangstufe: der Korpus kennt nur BVERFGG in dieser
    # Klasse, und keine Norm ordnet sie ueber andere Bundesgesetze. Folge
    # waren 57 `lex superior`-Entscheidungen, in denen BVerfGG gegen EMRK (48)
    # und gegen andere Bundesgesetze (9) gewann, obwohl beide gleichrangig
    # sind. Der vormalige Wert bleibt als Kommentar, damit die Korrektur
    # nachvollziehbar ist.
    "FEDERAL_CONSTITUTIONAL_PROC": 60,
    # --- Voelkerrechtliche Vertraege: KEIN Rangvorsprung -----------------
    # EMRK, UN-Charta und die UN-Pakte gelten innerstaatlich im Rang des
    # Zustimmungsgesetzes, also **gleichrangig** mit einfachem Bundesrecht.
    # Das ist h.M. und BVerfG-Rechtsprechung (BVerfGE 74, 358 — Solange II
    # zur EMRK; BVerfGE 111, 307 — Görgülü). Ein Rangvorsprung besteht nicht.
    #
    # Eine fruehere Fassung dieser Liste setzte sie auf 70 und damit ueber
    # das einfache Bundesrecht. Das war falsch: es haette `lex superior`
    # dazu gebracht, der EMRK automatisch Vorrang vor einem Bundesgesetz zu
    # geben, und damit eine Auslegungsfrage als Rangfrage ausgegeben.
    # Der vormalige Wert ist hier als Kommentar festgehalten, damit die
    # Korrektur nachvollziehbar bleibt.
    "un_treaty": 60,
    "international_human_rights": 60,
    "FEDERAL_STATUTE_CONSTITUTIONAL_INTERPRETATION_GUIDE": 60,
    # --- Allgemeine Regeln des Voelkerrechts (Art. 25 GG) ----------------
    # Diese haben nach Art. 25 GG Vorrang vor den Gesetzen — aber nur die
    # *allgemeinen Regeln* (Voelkergewohnheitsrecht, allgemeine Rechts-
    # grundsaetze), nicht einzelne Vertraege. Der Korpus fuehrt keine eigene
    # Klasse dafuer; der Wert steht hier, damit die Ordnung vollstaendig
    # dokumentiert ist, und wird von keinem Instrument erreicht.
    "voelkergewohnheitsrecht": 85,
    # --- Einfaches Bundesrecht -------------------------------------------
    "federal_statute": 60,
    "FEDERAL_STATUTORY_LAW": 60,
    # --- Rechtsprechung --------------------------------------------------
    # Kein Rang im Normsinne: Praezedenzien sind keine Normen. Sie stehen
    # hier, damit ein Vergleich nicht abstuerzt, aber `lex superior` darf
    # sie nie gegen eine Norm entscheiden — siehe `is_norm_rank()`.
    "judicial_precedent": 0,
    "international_court": 0,
}

# Diese Raenge sind keine Normen. Ein Rangvergleich gegen sie ist ein
# Kategorienfehler, kein Konflikt.
NICHT_NORM = frozenset({"judicial_precedent", "international_court"})

# Schreibvarianten, die dasselbe meinen.
_ALIASES: Dict[str, str] = {
    "constitutional": "constitutional",
    "verfassungsrecht": "verfassungsrecht",
    "federal_statute": "federal_statute",
    "FEDERAL_STATUTORY_LAW": "federal_statute",
    "FEDERAL_CONSTITUTIONAL_PROC": "FEDERAL_CONSTITUTIONAL_PROC",
    "international_human_rights": "international_human_rights",
    "un_treaty": "un_treaty",
    "FEDERAL_STATUTE_CONSTITUTIONAL_INTERPRETATION_GUIDE": "FEDERAL_STATUTE_CONSTITUTIONAL_INTERPRETATION_GUIDE",
    "eu_primary_law": "eu_primary_law",
    "eu_regulation": "eu_regulation",
    "eu_directive": "eu_directive",
    "un_charter": "un_charter",
    "judicial_precedent": "judicial_precedent",
    "international_court": "international_court",
}

UNBEKANNT = "UNBEKANNT"


def canonical_rank(raw: str) -> str:
    """Vereinheitlicht die Schreibweise eines `norm_rank`-Werts.

    Unbekannte Werte werden **nicht** auf einen Default abgebildet: ein
    geratener Rang waere schlimmer als ein gemeldeter. Der Aufrufer sieht
    `UNBEKANNT` und kann entscheiden.
    """
    if not raw:
        return UNBEKANNT
    return _ALIASES.get(raw, UNBEKANNT)


def rank_value(norm_rank: str) -> Optional[int]:
    """Zahlenwert des Rangs, oder None wenn unbekannt/keine Norm."""
    canonical = canonical_rank(norm_rank)
    if canonical == UNBEKANNT:
        return None
    return RANG.get(canonical)


def is_norm_rank(norm_rank: str) -> bool:
    """Praezedenzien sind keine Normen — ein Rangvergleich mit ihnen ist keiner."""
    return canonical_rank(norm_rank) not in NICHT_NORM | {UNBEKANNT}


# --------------------------------------------------------------------------
# Eine Norm, wie die Kollisionspruefung sie braucht
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class NormRef:
    """Das Minimum, das fuer eine Kollisionsentscheidung noetig ist.

    `features` sind die **benannten** Tatbestandsmerkmale. Sie sind noetig,
    weil sich Spezialitaet nicht aus dem Text ablesen laesst und eine blosse
    Merkmalszahl sie nicht belegt: zwei Normen mit je drei Merkmalen sind
    nicht deshalb in einem Spezialitaetsverhaeltnis. Erst wenn die eine
    Merkmalsmenge die andere echt enthaelt, ist die eine spezieller.

    Wer `features` nicht setzt, bekommt bei `lex specialis` **keine**
    Entscheidung — nicht eine vermutete.
    """

    norm_id: str
    norm_rank: str
    valid_from: Optional[str] = None       # ISO-Datum, "YYYY-MM-DD"
    valid_until: Optional[str] = None      # ISO-Datum, exklusiv gedacht
    features: Tuple[str, ...] = ()

    @property
    def specificity(self) -> int:
        """Anzahl benannter Merkmale. Ohne `features` also 0 — und damit
        nicht entscheidbar, was ehrlicher ist als eine Zahl zu erfinden."""
        return len(self.features)

    def gilt_am(self, tag: _dt.date) -> bool:
        if self.valid_from:
            if tag < _dt.date.fromisoformat(self.valid_from):
                return False
        if self.valid_until:
            if tag >= _dt.date.fromisoformat(self.valid_until):
                return False
        return True


# --------------------------------------------------------------------------
# Ergebnis einer Kollisionspruefung
# --------------------------------------------------------------------------
# Die Regelnamen sind absichtlich die juristischen, nicht technische.
REGEL_SUPERIOR = "lex superior"
REGEL_SPECIALIS = "lex specialis"
REGEL_POSTERIOR = "lex posterior"
REGEL_UNRESOLVED = "unentschieden"


@dataclass(frozen=True)
class Kollision:
    """Eine Entscheidung oder eine begruendete Nicht-Entscheidung.

    `gewinner` ist None genau dann, wenn `regel == REGEL_UNRESOLVED`. Ein
    Aufrufer, der den Konflikt trotzdem aufloest, tut das auf eigene
    Verantwortung — und nicht auf Kosten dieser Auskunft.
    """

    a: NormRef
    b: NormRef
    regel: str
    gewinner: Optional[str]
    begruendung: str
    alternativen: Tuple[str, ...] = ()

    @property
    def offen(self) -> bool:
        return self.gewinner is None

    def as_dict(self) -> Dict[str, object]:
        return {
            "a": self.a.norm_id,
            "b": self.b.norm_id,
            "regel": self.regel,
            "gewinner": self.gewinner,
            "begruendung": self.begruendung,
            "alternativen": list(self.alternativen),
            "offen": self.offen,
        }


def _verlierer(a: NormRef, b: NormRef, gewinner: Optional[str]) -> Optional[str]:
    if gewinner is None:
        return None
    return b.norm_id if gewinner == a.norm_id else a.norm_id


def _superior(a: NormRef, b: NormRef) -> Optional[Kollision]:
    """lex superior: der hoehere Rang gewinnt — wenn beide Normen sind."""
    if not (is_norm_rank(a.norm_rank) and is_norm_rank(b.norm_rank)):
        return None
    ra, rb = rank_value(a.norm_rank), rank_value(b.norm_rank)
    if ra is None or rb is None:
        return None
    if ra == rb:
        return None
    winner, loser = (a, b) if ra > rb else (b, a)
    return Kollision(
        a=a, b=b, regel=REGEL_SUPERIOR, gewinner=winner.norm_id,
        begruendung=(
            f"{winner.norm_id} steht als {canonical_rank(winner.norm_rank)} "
            f"ueber {loser.norm_id} ({canonical_rank(loser.norm_rank)})."
        ),
    )


def _specialis(a: NormRef, b: NormRef) -> Optional[Kollision]:
    """lex specialis: der engere Tatbestand gewinnt — nur bei gleichem Rang.

    Zwei Bedingungen, beide noetig:

    1. **Gleicher Rang.** Bei ungleichem Rang entscheidet `lex superior`
       zuerst; Spezialitaet als Rangdurchbrechung ist nicht h.M.
    2. **Der speziellere Tatbestand muss den allgemeineren ganz enthalten.**
       `a.specificity > b.specificity` allein genuegt nicht: Art. 5 Abs. 3 GG
       (Wissenschaftsfreiheit) und Art. 8 GG (Versammlungsfreiheit) koennen
       beide drei Merkmale haben, ohne dass eines das andere enthaelt. Eine
       hoehere Merkmalszahl ist dann Zufall, kein Spezialitaetsverhaeltnis.

       Deshalb verlangt diese Funktion zusaetzlich, dass der Aufrufer die
       Merkmale *benennt* (`features`). Nur wenn die Merkmalsmenge des einen
       eine echte Obermenge der anderen ist, liegt Spezialitaet vor.
       Ohne benannte Merkmale ist die Antwort "kein Spezialitaetsverhaeltnis"
       — nicht "vermutlich schon".
    """
    if not (is_norm_rank(a.norm_rank) and is_norm_rank(b.norm_rank)):
        return None
    if rank_value(a.norm_rank) != rank_value(b.norm_rank):
        return None
    if a.specificity == b.specificity:
        return None

    eng, weit = (a, b) if a.specificity > b.specificity else (b, a)
    if not (eng.features and weit.features):
        # Merkmalszahl vergleichbar, Inhalt nicht belegt: keine Entscheidung.
        return None
    if not set(weit.features) <= set(eng.features):
        # Der "engere" Tatbestand ist nicht der allgemeinere plus Zusatz —
        # es sind zwei verschiedene Regelungen, kein Spezialitaetsfall.
        return None

    zusatz = sorted(set(eng.features) - set(weit.features))
    return Kollision(
        a=a, b=b, regel=REGEL_SPECIALIS, gewinner=eng.norm_id,
        begruendung=(
            f"{eng.norm_id} enthaelt alle Merkmale von {weit.norm_id} "
            f"und zusaetzlich {', '.join(zusatz)}; bei gleichem Rang geht "
            f"der engere Tatbestand vor."
        ),
    )


def _posterior(a: NormRef, b: NormRef) -> Optional[Kollision]:
    """lex posterior: die juengere Norm gewinnt — nur bei gleichem Rang.

    Ohne belegtes `valid_from` auf beiden Seiten gibt es keine Entscheidung.
    Ein geratenes Datum waere eine erfundene Tatsache.
    """
    if not (is_norm_rank(a.norm_rank) and is_norm_rank(b.norm_rank)):
        return None
    if rank_value(a.norm_rank) != rank_value(b.norm_rank):
        return None
    if not (a.valid_from and b.valid_from):
        return None
    if a.valid_from == b.valid_from:
        return None
    winner, loser = (a, b) if a.valid_from > b.valid_from else (b, a)
    return Kollision(
        a=a, b=b, regel=REGEL_POSTERIOR, gewinner=winner.norm_id,
        begruendung=(
            f"{winner.norm_id} gilt seit {winner.valid_from}, "
            f"{loser.norm_id} seit {loser.valid_from}; bei gleichem Rang "
            f"geht die juengere Norm vor."
        ),
    )


def resolve(a: NormRef, b: NormRef) -> Kollision:
    """Wendet die Regeln in der Reihenfolge an, in der Juristen sie pruefen.

    Reihenfolge und Begruendung:

    1. **lex superior** zuerst. Die Rangordnung ist die staerkste Aussage und
       braucht keine Wertung des Tatbestands. Wer sie hinter die Spezialitaet
       stellt, laesst einfaches Recht Verfassungsrecht verdraengen.
    2. **lex specialis** danach, aber nur bei gleichem Rang.
    3. **lex posterior** zuletzt, ebenfalls nur bei gleichem Rang.
    4. Sonst **unentschieden** — mit den Regeln, die geprueft wurden, und dem
       Grund, warum keine griff.

    Es wird genau eine Regel angewandt. Zwei gleichzeitig anzuwenden, die zum
    selben Ergebnis fuehren, waere Zufall als Begruendung.
    """
    for funktion in (_superior, _specialis, _posterior):
        treffer = funktion(a, b)
        if treffer is not None:
            return treffer

    geprueft: List[str] = []
    # Drei verschiedene Gruende, nicht zwei: "ist keine Norm" (Praezedenz),
    # "Klasse unbekannt" und "gleicher Rang" sind nicht dasselbe. Eine
    # Zusammenfassung waere bequem und falsch.
    if canonical_rank(a.norm_rank) in NICHT_NORM or canonical_rank(b.norm_rank) in NICHT_NORM:
        geprueft.append("lex superior: keine Normen (Praezedenz)")
    elif canonical_rank(a.norm_rank) == UNBEKANNT or canonical_rank(b.norm_rank) == UNBEKANNT:
        geprueft.append(
            f"lex superior: Rang nicht bestimmbar "
            f"({a.norm_id}: {canonical_rank(a.norm_rank)}, "
            f"{b.norm_id}: {canonical_rank(b.norm_rank)})"
        )
    else:
        geprueft.append("lex superior: gleicher Rang")
        # Vier unterscheidbare Situationen. "Gleiche Merkmalszahl" ist als
        # Diagnose nur dann richtig, wenn beide nicht-leer sind: 0 gegen 0
        # heisst "nicht benannt", 3 gegen 3 mit verschiedenen Mengen heisst
        # "verschiedene Regelungen". Beides als "gleiche Zahl" auszugeben
        # waere eine Aussage ueber den Zaehler statt ueber den Grund.
        if not a.features and not b.features:
            geprueft.append("lex specialis: Merkmale nicht benannt")
        elif not (a.features and b.features):
            geprueft.append("lex specialis: Merkmale nur einseitig benannt")
        elif set(a.features) <= set(b.features) or set(b.features) <= set(a.features):
            geprueft.append("lex specialis: Obermenge vorhanden, aber kein Rangunterschied")
        elif len(a.features) == len(b.features):
            geprueft.append(
                f"lex specialis: gleich viele Merkmale ({len(a.features)}), "
                f"aber verschiedene — keine Obermenge"
            )
        else:
            geprueft.append("lex specialis: keine Merkmals-Obermenge")
        if not (a.valid_from and b.valid_from):
            geprueft.append("lex posterior: kein belegtes Inkrafttreten")
        elif a.valid_from == b.valid_from:
            geprueft.append("lex posterior: gleiches Inkrafttreten")

    return Kollision(
        a=a, b=b, regel=REGEL_UNRESOLVED, gewinner=None,
        begruendung="Keine Regel greift. " + "; ".join(geprueft) + ".",
        alternativen=tuple(geprueft),
    )


def resolve_all(pairs: Iterable[Tuple[NormRef, NormRef]]) -> List[Kollision]:
    """Deterministisch: die Reihenfolge der Eingabe bleibt erhalten."""
    return [resolve(a, b) for a, b in pairs]


def offene(kollisionen: Sequence[Kollision]) -> List[Kollision]:
    """Nur die ungeloesten — das ist die Arbeitsliste, nicht die Erfolgsliste."""
    return [k for k in kollisionen if k.offen]


def render_markdown(kollisionen: Sequence[Kollision]) -> str:
    """Lesbare Ausgabe. Zaehlt offene und entschiedene getrennt."""
    entschieden = [k for k in kollisionen if not k.offen]
    offen = offene(kollisionen)
    zeilen = [
        "# Kollisionspruefung",
        "",
        f"{len(kollisionen)} Paare: **{len(entschieden)} entschieden**, "
        f"**{len(offen)} offen**.",
        "",
    ]
    if entschieden:
        zeilen += ["## Entschieden", "", "| A | B | Regel | Gewinner |", "|---|---|---|---|"]
        for k in entschieden:
            zeilen.append(f"| `{k.a.norm_id}` | `{k.b.norm_id}` | {k.regel} | `{k.gewinner}` |")
        zeilen.append("")
    if offen:
        zeilen += ["## Offen", "", "Diese Paare sind **nicht** aufgeloest. "
                   "Eine Aufloesung waere hier eine Wertung, keine Regelanwendung.", ""]
        for k in offen:
            zeilen.append(f"- `{k.a.norm_id}` / `{k.b.norm_id}` — {k.begruendung}")
        zeilen.append("")
    return "\n".join(zeilen)
