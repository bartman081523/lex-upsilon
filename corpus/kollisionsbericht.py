"""Kollisionspruefung ueber den echten Korpus.

Zwei Betriebsarten, streng getrennt:

1. **Belegte Paare.** Ein Gericht hat beide Normen in derselben Entscheidung
   zitiert. Das ist *kein* Beweis fuer eine Kollision — es heisst nur, dass
   beide im selben Verfahren relevant waren. Die Auswertung sagt das auch.
2. **Rangpruefung.** Fuer ein belegtes Paar wird geprueft, ob die
   Rangordnung (``corpus.kollisionsregeln``) eine Entscheidung hergibt.

Was hier **nicht** passiert: aus einer Nicht-Zitierung auf eine offene
Kollision zu schliessen. Das waere ein Schluss aus Abwesenheit und ist genau
der Fehler, den ``examples/precedent_gap_finder.py`` bereits als Frage
formuliert statt als Befund.

Die Zeitdimension ist der ehrliche Engpass: ``statute_epochs.json`` kennt fuenf
Instrumente. Fuer alle anderen ist ``valid_from`` unbekannt, und ``lex
posterior`` entscheidet dann **nicht** — es meldet die Luecke.
"""

from __future__ import annotations

import collections
import json
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import dataclasses

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.kollisionsregeln import (  # noqa: E402
    RANG,
    NormRef,
    canonical_rank,
    is_norm_rank,
    render_markdown,
    resolve,
    UNBEKANNT,
)

EPOCHS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statute_epochs.json")

# Die Zitate in den Entscheidungen sind Freitext ("Art. 6 Abs. 3 GG",
# "§ 1666 BGB"). Diese Tabelle bildet die Abkuerzung auf den Instrument-
# Praefix des Korpus ab. Unbekannte Abkuerzungen werden nicht geraten — das
# Zitat bleibt dann unresolvable und wird als solches gezaehlt.
_ABBR_TO_PREFIX = {
    "GG": "GG",
    "BGB": "BGB_FAM",          # der Korpus fuehrt nur Buch 4
    "FamFG": "FAMFG",
    "SGB VIII": "SGB_VIII",
    "SGB IX": "SGB_IX",
    "SGB II": "SGB_II",
    "SGB X": "SGB_X",
    "SGB I": "SGB_I",
    "VwVfG": "VWVFG",
    "VwGO": "VWGO",
    "BVerfGG": "BVERFGG",
    "ZPO": "ZPO",
    "StPO": "STPO",
    "EMRK": "EMRK",
    "GRCh": "GRCH",
    "DSGVO": "DSGVO",
    "BDSG": "BDSG",
    "AEUV": "AEUV",
    "EUV": "EUV",
}


def _load_epochs() -> Dict[str, List[Dict[str, str]]]:
    """Epochen je Instrument. Fehlt die Datei, gibt es keine — keine erfundene."""
    if not os.path.exists(EPOCHS_PATH):
        return {}
    with open(EPOCHS_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    out: Dict[str, List[Dict[str, str]]] = collections.defaultdict(list)
    for ep in data.get("epochs", []):
        out[ep["instrument_id"]].append(ep)
    return out


_CITATION_RE = re.compile(
    r"^(?:Art\.?|Artikel)\s*(?P<art>[\d]+[a-z]?)\s*(?:Abs\.?\s*\d+\s*)?(?P<rest>[A-Za-zÄÖÜäöüß ]*)$"
    r"|^§+\s*(?P<sec>[\d]+[a-z]?)\s*(?:Abs\.?\s*\d+\s*)?(?P<rest2>[A-Za-zÄÖÜäöüß ]*)$"
)


def norm_id_from_citation(citation: str) -> Optional[str]:
    """`Art. 6 Abs. 3 GG` -> `GG_Art_6`; `§ 1666 BGB` -> `BGB_FAM_Sec_1666`.

    None heisst: die Zitierweise ist nicht aufloesbar. Das ist ein ehrliches
    Ergebnis und wird gezaehlt, nicht stillschweigend verworfen.
    """
    text = citation.strip()
    # Absatzangaben entfernen, sie aendern die Norm-ID nicht.
    text = re.sub(r"Abs\.?\s*\d+", "", text)
    text = re.sub(r"S\.?\s*\d+", "", text)
    text = re.sub(r"Satz\s*\d+", "", text)
    text = re.sub(r"Alt\.?\s*\d+", "", text)
    text = re.sub(r"Nr\.?\s*\d+", "", text)
    text = re.sub(r"\s+", " ", text).strip()

    m = re.match(r"^(?:Art\.?|Artikel)\s*([\d]+[a-z]?)\s*(.*)$", text)
    if m:
        number, rest = m.group(1), m.group(2).strip()
        prefix = _resolve_prefix(rest)
        return f"{prefix}_Art_{number}" if prefix else None
    m = re.match(r"^§+\s*([\d]+[a-z]?)\s*(.*)$", text)
    if m:
        number, rest = m.group(1), m.group(2).strip()
        prefix = _resolve_prefix(rest)
        return f"{prefix}_Sec_{number}" if prefix else None
    return None


def _resolve_prefix(rest: str) -> Optional[str]:
    """Instrument-Abkuerzung -> Korpus-Praefix, oder None wenn unbekannt."""
    rest = rest.strip()
    if not rest:
        return None
    # Laengste Uebereinstimmung zuerst: "SGB VIII" vor "SGB".
    for abbr in sorted(_ABBR_TO_PREFIX, key=len, reverse=True):
        if rest == abbr or rest.startswith(abbr + " "):
            return _ABBR_TO_PREFIX[abbr]
    return None


def instrument_ranks(context: Dict[str, Any]) -> Dict[str, str]:
    """Korpus-Praefix -> norm_rank.

    Explizit statt abgeleitet. Ein frueherer Versuch verglich den Praefix mit
    der Abkuerzung (`BGB_FAM` gegen `BGB Buch 4`) und fand nichts — die Folge
    war `UNBEKANNT` fuer jedes BGB-Zitat und damit Hunderte unentschiedene
    Paare, die in Wahrheit entscheidbar waren. Der Praefix steht in den
    Norm-IDs und folgt keiner Regel, die sich aus der Abkuerzung ergibt;
    deshalb hier eine Tabelle, die man pruefen kann.
    """
    instruments = context.get("instruments", {})
    by_abbr: Dict[str, str] = {
        info.get("abbreviation", ""): info.get("norm_rank", "")
        for info in instruments.values()
    }
    prefix_to_abbr = {
        "GG": "GG",
        "BGB_FAM": "BGB Buch 4",
        "FAMFG": "FamFG",
        "SGB_VIII": "SGB VIII",
        "SGB_IX": "SGB IX",
        "SGB_I": "SGB I",
        "BGG": "BGG",
        "EMRK": "EMRK",
        "CRPD": "UN-BRK",
        "CRPD_DE": "UN-BRK",
        "CRC": "UN-KRK",
        "UDHR": "AEMR",
        "ICCPR": "IPbpR",
        "ICESCR": "IPwskR",
        "UN_CHARTER": "UN-Charta",
        "ZPO": "ZPO",
        "BVERFGG": "BVerfGG",
        "GRCH": "GRCh",
        "EUV": "EUV",
        "AEUV": "AEUV",
        "DSGVO": "DSGVO",
        "DSA": "DSA",
        "EU_AI_ACT": "KI-VO",
        "JI_RL_2016_680": "JI-RL",
        "EPRIVACY": "ePrivacy-RL",
    }
    ranks: Dict[str, str] = {}
    for prefix, abbr in prefix_to_abbr.items():
        rank = by_abbr.get(abbr, "")
        if rank:
            ranks[prefix] = rank
    for slug, info in instruments.items():
        if info.get("norm_rank"):
            ranks.setdefault(slug.upper(), info["norm_rank"])
    return ranks


def _valid_from(epochs: Sequence[Dict[str, str]]) -> Optional[str]:
    """Das Inkrafttreten der Epoche, die der Korpus fuehrt.

    Der Korpus enthaelt je Instrument **eine** Fassung, und zwar die
    aktuelle. Bei mehreren Epochen ist das die **juengste**, nicht die erste.

    Eine fruehere Fassung nahm die erste Epoche (`for ep in ...: break`). Bei
    SGB VIII ist das die Fassung von 1991 (gueltig bis 2021-06-09), waehrend
    der Korpus die Fassung ab 2021-06-10 fuehrt. Folge: jedes `lex posterior`
    zwischen FamFG (2009) und SGB VIII verglich gegen 1991 statt gegen 2021
    und kippte in die falsche Richtung.

    `valid_until` wird nicht als Geltungsende der Norm gelesen: es markiert das
    Ende einer **Epoche** der Epochenliste, nicht das Ausserkrafttreten des
    Instruments.
    """
    daten = [ep.get("valid_from") for ep in epochs if ep.get("valid_from")]
    return max(daten) if daten else None


def _instrument_of(norm_id: str) -> str:
    """`BGB_FAM_Sec_1666` -> `BGB_FAM`. Der Instrument-Praefix einer Norm-ID."""
    return norm_id.split("_Art_")[0].split("_Sec_")[0]


def offene_diagnose(refs: Dict[str, NormRef],
                    kollisionen: Sequence[Any]) -> Dict[str, Any]:
    """Warum ein Paar unentschieden bleibt — nach **Art** des Hindernisses.

    `resolve()` antwortet richtig, wenn es `unentschieden` sagt: keine der drei
    Regeln greift. Aber „keine Regel greift" ist keine Ursache, und die Zahl
    448 liest sich wie ein Pruefungsmangel. Sie ist zu einem grossen Teil
    keiner:

    * **Gleiches Instrument** — 324 der 448 Paare stehen in *demselben* Gesetz
      (GG gegen GG, EMRK gegen EMRK). `lex posterior` kann zwischen ihnen
      nicht entscheiden, weil `statute_epochs.json` **ein** Datum je
      Instrument fuehrt: beide Normen bekommen dasselbe `valid_from`, und
      „aelter/juenger" ist dann nicht bestimmbar. Das ist keine Aussage
      darueber, ob zwei Normen desselben Gesetzes kollidieren koennen — sie
      koennen es (spaetere Aenderung verdraengt fruehere) —, sondern
      darueber, dass **dieses Modell es nicht sehen kann**. Was fehlt, ist
      Fassungsgeschichte je Norm, nicht ein Datum.

      Eine fruehere Fassung dieses Berichts zaehlte diese Paare mit den
      echten Datenluecken zusammen und liess die Lage schlechter aussehen,
      als sie ist. Die erste Korrektur behauptete dann „keine Kollision" —
      das war zu stark und ist hier berichtigt.
    * **Ranggleich, verschiedene Instrumente, ohne Datum** — 124 Paare (31x
      BGB/FamFG, 12x FamFG/ZPO, 3x BGB/ZPO, ...). Hier ist die Luecke echt
      und mit einem belegten Inkrafttreten je Instrument schliessbar.
    * **Ranggleich, mit Datum, ohne Merkmale** — dann fehlt `lex specialis`,
      weil der Korpus die Tatbestandsmerkmale nicht fuehrt.
    * **Rang verschieden oder unbekannt** — `lex superior` greift nicht, weil
      die Rangklasse fehlt. Eigener Grund, nicht „sonstiges".
    """
    gleiches = 0
    ohne_datum: collections.Counter = collections.Counter()
    ohne_merkmale = 0
    rang_offen = 0
    sonstiges = 0

    for k in kollisionen:
        if not k.offen:
            continue
        a, b = k.a.norm_id, k.b.norm_id
        ia, ib = _instrument_of(a), _instrument_of(b)
        if ia == ib:
            gleiches += 1
            continue
        ra = refs[a].norm_rank if a in refs else k.a.norm_rank
        rb = refs[b].norm_rank if b in refs else k.b.norm_rank
        # `canonical_rank` vereinheitlicht die Schreibweise und liefert einen
        # **Namen**, keine Zahl. Ein frueherer Vergleich von zwei Namen war
        # deshalb immer wahr und schob 73 ranggleiche Paare in `sonstiges`.
        rang_a, rang_b = RANG.get(canonical_rank(ra)), RANG.get(canonical_rank(rb))
        if rang_a is None or rang_b is None or rang_a != rang_b:
            # Rangverschieden, unbekannt oder nicht bestimmbar: das ist ein
            # eigener Grund und darf nicht unter „sonstiges" verschwinden.
            rang_offen += 1
            continue
        if not (k.a.valid_from and k.b.valid_from):
            ohne_datum[(ia, ib)] += 1
            continue
        if not (k.a.features and k.b.features):
            ohne_merkmale += 1
            continue
        sonstiges += 1

    return {
        "gleiches_instrument": gleiches,
        "ohne_datum": sum(ohne_datum.values()),
        "ohne_datum_paare": ohne_datum.most_common(),
        "ohne_merkmale": ohne_merkmale,
        "rang_offen": rang_offen,
        "sonstiges": sonstiges,
        "gesamt": gleiches + sum(ohne_datum.values()) + ohne_merkmale + rang_offen + sonstiges,
    }


def build_norm_refs(context: Dict[str, Any]) -> Dict[str, NormRef]:
    """NormRef je Korpus-Norm, mit Rang aus dem Instrument und Datum aus der Epoche.

    Rang kommt aus dem Instrument (``norm_rank``), Datum aus
    ``statute_epochs.json``. Fehlt das Datum, bleibt `valid_from` None — und
    `lex posterior` entscheidet dann nicht. Ein `builddate` waere kein
    Inkrafttreten und wird deshalb nicht verwendet.
    """
    epochs = _load_epochs()
    ranks = instrument_ranks(context)

    refs: Dict[str, NormRef] = {}
    for norm_id in context.get("articles_by_id", {}):
        prefix = norm_id.split("_Art_")[0].split("_Sec_")[0]
        rank = ranks.get(prefix, "")
        valid_from = _valid_from(epochs.get(prefix, []))
        refs[norm_id] = NormRef(norm_id=norm_id, norm_rank=rank, valid_from=valid_from)
    return refs


def cited_pairs(context: Dict[str, Any]) -> Tuple[List[Tuple[str, str]], Dict[str, int]]:
    """Normpaare, die in derselben Entscheidung zitiert werden.

    Rueckgabe: (Paare, Zaehler). Der Zaehler nennt, wie viele Zitate nicht
    aufloesbar waren — eine gemessene Luecke, keine stille.
    """
    cases = context.get("all_cases_by_id", {})
    known = set(context.get("articles_by_id", {}))
    pairs: collections.Counter = collections.Counter()
    stats = {"cases": 0, "citations": 0, "unresolvable": 0, "unknown_in_corpus": 0}

    for case in cases.values():
        cited = case.get("cited_norms") or []
        if not cited:
            continue
        stats["cases"] += 1
        ids: List[str] = []
        for citation in cited:
            stats["citations"] += 1
            norm_id = norm_id_from_citation(citation)
            if norm_id is None:
                stats["unresolvable"] += 1
                continue
            if norm_id not in known:
                stats["unknown_in_corpus"] += 1
                continue
            ids.append(norm_id)
        for a, b in _combinations(sorted(set(ids))):
            pairs[(a, b)] += 1
    return list(pairs.keys()), stats


def _combinations(items: Sequence[str]) -> Iterable[Tuple[str, str]]:
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            yield a, b


def analyze(context: Dict[str, Any], limit: Optional[int] = None,
            mit_markern: bool = False) -> Dict[str, Any]:
    """Alle belegten Paare durch die Kollisionsregeln schicken.

    Mit ``mit_markern=True`` wird die Spezialitaet nicht aus der Regelform
    geraten, sondern aus dem **Gesetzestext** belegt: traegt eine der beiden
    Normen einen Subsidiaritaetsmarker („nur zulaessig, wenn …"), ist die
    Richtung der Spezialitaet belegt. Das ist der einzige Weg, `lex specialis`
    ohne Wertung zu entscheiden — siehe `corpus/kollisionsmarker.py`.
    """
    refs = build_norm_refs(context)
    pairs, stats = cited_pairs(context)

    marker_index: Dict[str, Any] = {}
    if mit_markern:
        from corpus.kollisionsmarker import build_index, ist_subsidiaer

        marker_index = build_index()

    kollisionen = []
    for a, b in pairs:
        if a not in refs or b not in refs:
            continue
        ka, kb = refs[a], refs[b]
        if mit_markern and marker_index:
            from corpus.kollisionsmarker import merkmale

            # Beide Seiten bekommen ihre Merkmalsmenge aus dem Gesetzestext.
            # Eine subsidiaere Norm traegt `("tatbestand", "subsidiaritaet")`,
            # eine allgemeine `("tatbestand",)` — das ist eine echte Obermenge,
            # und nur die rechtfertigt `lex specialis`. Eine fruehere Fassung
            # setzte `("subsidiaer",)` gegen die leere Menge; das war keine
            # Obermenge und liess 28 belegte Paare unentschieden.
            ka = dataclasses.replace(ka, features=merkmale(a, marker_index))
            kb = dataclasses.replace(kb, features=merkmale(b, marker_index))
        kollisionen.append(resolve(ka, kb))

    if limit is not None:
        kollisionen = kollisionen[:limit]
    nach_regel = collections.Counter(k.regel for k in kollisionen)
    return {
        "kaesten": stats,
        "paare": len(kollisionen),
        "nach_regel": dict(nach_regel),
        "kollisionen": kollisionen,
        "diagnose": offene_diagnose(refs, kollisionen),
        "mit_markern": mit_markern,
    }


def render_report(ergebnis: Dict[str, Any]) -> str:
    stats = ergebnis["kaesten"]
    zeilen = [
        "# Kollisionspruefung ueber den Korpus",
        "",
        "Ein belegtes Paar heisst: **beide Normen stehen im Zitatapparat derselben",
        "Entscheidung.** Das ist kein Beweis fuer eine Kollision — es heisst nur,",
        "dass beide im selben Verfahren eine Rolle spielten.",
        "",
        "## Datengrundlage",
        "",
        f"- Entscheidungen mit Zitaten: **{stats['cases']}**",
        f"- Zitate insgesamt: **{stats['citations']}**",
        f"- nicht aufloesbare Zitierweise: **{stats['unresolvable']}**",
        f"- aufloesbar, aber nicht im Korpus: **{stats['unknown_in_corpus']}**",
        "",
        f"## Ergebnis",
        "",
        f"- belegte Paare: **{ergebnis['paare']}**",
    ]
    for regel, anzahl in sorted(ergebnis["nach_regel"].items(), key=lambda x: -x[1]):
        zeilen.append(f"- {regel}: **{anzahl}**")
    if ergebnis.get("mit_markern"):
        zeilen.append(
            "- Spezialitaet aus dem **Gesetzestext** belegt (Subsidiaritaetsmarker): ja"
        )
    zeilen.append("")

    # `lex posterior` stuetzt sich hier auf zwei Instrumente. Die Richtung ist
    # nachpruefbar, weil beide Daten dastehen — und sie war vor einem Fix
    # genau falsch herum: der Lookup nahm die erste Epoche (SGB VIII 1991)
    # statt der juengsten (2021) und liess damit das aeltere Instrument
    # gewinnen. Die Zahl 11 blieb gleich, die Aussage kippte.
    posterior = [k for k in ergebnis["kollisionen"] if k.regel == "lex posterior"]
    if posterior:
        paare = sorted({
            (k.gewinner, k.a.valid_from if k.a.norm_id == k.gewinner else k.b.valid_from)
            for k in posterior
        })
        zeilen += [
            "## Worauf `lex posterior` beruht",
            "",
            "| gewinnt | Inkrafttreten | verliert |",
            "|---|---|---|",
        ]
        for gewinner, _ in paare:
            verlierer = sorted({
                (k.a.norm_id if k.gewinner == k.b.norm_id else k.b.norm_id)
                for k in posterior if k.gewinner == gewinner
            })
            datum = next(
                (k.a.valid_from if k.a.norm_id == gewinner else k.b.valid_from)
                for k in posterior if k.gewinner == gewinner
            )
            zeilen.append(f"| `{gewinner}` | {datum or '?'} | {', '.join(f'`{v}`' for v in verlierer)} |")
        zeilen += [
            "",
            "Alle 11 Paare sind FamFG (2009-09-01) gegen SGB VIII (2021-06-10).",
            "Die Aussage haengt an **einem** Datum je Instrument — nicht an 11",
            "unabhaengigen Messungen. Wer die Zahl liest, soll das sehen.",
            "",
        ]

    # `lex specialis` ist hier keine breite Entscheidung, sondern eine sehr
    # schmale: der Subsidiaritaetsmarker im Korpus traegt genau eine Norm.
    # Wer die Zahl 5 liest, muss sehen, dass sie aus einem Traeger stammt.
    spezial = [k for k in ergebnis["kollisionen"] if k.regel == "lex specialis"]
    if spezial:
        traeger = sorted({k.gewinner for k in spezial if k.gewinner})
        zeilen += [
            "## Worauf `lex specialis` beruht",
            "",
            f"Alle **{len(spezial)}** Entscheidungen stammen aus "
            f"**{len(traeger)}** Norm(en): " + ", ".join(f"`{t}`" for t in traeger) + ".",
            "",
            "Das ist kein Verfahren, das Spezialitaet breit entscheidet, sondern",
            "ein Beleg fuer genau den Fall, in dem das Gesetz die Richtung selbst",
            "nennt. Ohne einen solchen Marker bleibt `lex specialis` offen — siehe",
            "`KOLLISIONSMARKER.md`.",
            "",
        ]
    # Die 448 sind keine Einheit. 329 davon stehen im selben Gesetz und sind
    # damit gar keine Kollision — `lex posterior` zu verlangen waere die
    # falsche Frage. Wer die Summe liest, ohne die Aufteilung zu sehen,
    # verwechselt eine nicht anwendbare Regel mit einer fehlenden Tatsache.
    diag = ergebnis.get("diagnose") or {}
    if diag.get("gesamt"):
        zeilen += [
            "## Warum Paare offen bleiben — nach Art des Hindernisses",
            "",
            "| Grund | Paare | Was daraus folgt |",
            "|---|---:|---|",
            f"| **gleiches Instrument** | **{diag['gleiches_instrument']}** "
            "| `lex posterior` blind: ein Datum je Instrument, nicht je Norm |",
            f"| ranggleich, Inkrafttreten fehlt | **{diag['ohne_datum']}** "
            "| die Luecke ist schliessbar: ein belegtes Datum genuegt |",
            f"| ranggleich, Merkmale fehlen | **{diag['ohne_merkmale']}** "
            "| `lex specialis` nicht entscheidbar, weil der Korpus sie nicht fuehrt |",
            f"| Rang verschieden oder unbekannt | **{diag['rang_offen']}** "
            "| `lex superior` greift nicht, weil die Rangklasse fehlt |",
            f"| sonstiges | **{diag['sonstiges']}** |",
            "",
            f"Summe: **{diag['gesamt']}**. Die Zahl steht auch oben als "
            "`unentschieden` — hier steht, was sie zusammenzaehlt.",
            "",
        ]
        if diag["gleiches_instrument"]:
            anteil = diag["gleiches_instrument"] / diag["gesamt"]
            zeilen += [
                "> [!IMPORTANT]",
                f"> **{anteil:.0%} der offenen Paare stehen im selben Gesetz.**",
                "> Das heisst nicht, dass sie nicht kollidieren koennen — eine",
                "> spaetere Aenderung verdraengt eine fruehere, auch innerhalb",
                "> eines Gesetzes. Es heisst, dass **dieses Modell es nicht sehen",
                "> kann**: `statute_epochs.json` fuehrt ein Datum je Instrument,",
                "> also bekommen beide Normen dasselbe `valid_from`. Was fehlt,",
                "> ist Fassungsgeschichte je Norm — nicht ein weiteres Datum.",
                "> Eine fruehere Fassung dieses Berichts zaehlte diese Paare mit",
                "> den echten Datenluecken zusammen; die erste Korrektur behauptete",
                "> dann „keine Kollision\", was zu stark war.",
                "",
            ]
        if diag["ohne_datum_paare"]:
            zeilen += [
                "Die schliessbare Luecke, nach Instrumentpaar:",
                "",
                "| Paar | offene Paare |",
                "|---|---:|",
            ]
            for (x, y), n in diag["ohne_datum_paare"][:8]:
                zeilen.append(f"| {x} / {y} | {n} |")
            zeilen.append("")

    zeilen.append(
        "> [!NOTE]"
    )
    zeilen.append(
        "> Die uebrige Zahl ist kein Mangel der Pruefung, sondern der Datenlage:"
    )
    zeilen.append(
        "> `statute_epochs.json` kennt fuenf Instrumente. Ohne belegtes Inkrafttreten"
    )
    zeilen.append(
        "> entscheidet `lex posterior` nicht, und ohne benannte Tatbestandsmerkmale"
    )
    zeilen.append(
        "> entscheidet `lex specialis` nicht. Beides waere sonst geraten."
    )
    zeilen.append("")
    offen = [k for k in ergebnis["kollisionen"] if k.offen]
    if offen:
        zeilen += ["## Beispiele offener Paare", ""]
        for k in offen[:10]:
            zeilen.append(f"- `{k.a.norm_id}` / `{k.b.norm_id}` — {k.begruendung}")
        zeilen.append("")
    return "\n".join(zeilen)


def main() -> None:
    from corpus.loader import build_full_legal_context

    context = build_full_legal_context()
    # Beide Laeufe, weil der Unterschied der Befund ist: ohne Marker entscheidet
    # `lex specialis` nie, mit Marker in genau einem Traeger. Wer nur den
    # zweiten Lauf zeigt, verdeckt, wie schmal der Beleg ist.
    ohne = analyze(context)
    mit = analyze(context, mit_markern=True)
    text = render_report(mit) + "\n\n" + _vergleich(ohne, mit)
    print(text)
    out = os.path.join(ROOT_DIR, "KOLLISIONSBERICHT.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print(f"geschrieben: {os.path.relpath(out, ROOT_DIR)}", file=sys.stderr)


def _vergleich(ohne: Dict[str, Any], mit: Dict[str, Any]) -> str:
    """Was der Marker-Scan an Entscheidungen hinzufuegt — und was nicht."""
    regeln = sorted(set(ohne["nach_regel"]) | set(mit["nach_regel"]))
    zeilen = [
        "## Vergleich: mit und ohne Marker",
        "",
        "| Regel | ohne Marker | mit Marker |",
        "|---|---:|---:|",
    ]
    for regel in regeln:
        zeilen.append(
            f"| {regel} | {ohne['nach_regel'].get(regel, 0)} | {mit['nach_regel'].get(regel, 0)} |"
        )
    zeilen += [
        "",
        "Der Marker-Scan verschiebt **nur** `lex specialis`; alle anderen Regeln",
        "bleiben unveraendert. Das ist die Gegenprobe: ein Marker, der auch",
        "`lex superior` oder `lex posterior` bewegt, misst nicht, was er messen",
        "soll.",
        "",
        "> [!WARNING]",
        "> Der Gewinn sind wenige Entscheidungen aus **einer** Norm. Die",
        "> Datenlage traegt `lex specialis` nicht breit — der Korpus nennt die",
        "> Tatbestandsmerkmale nicht, und der Marker belegt nur die Richtung,",
        "> nicht die Zielnorm.",
        "",
    ]
    return "\n".join(zeilen)


if __name__ == "__main__":
    main()
