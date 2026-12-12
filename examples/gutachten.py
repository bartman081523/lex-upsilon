"""CLI: ein Regelmodul als deutsches Gutachten ausgeben.

    python3 -m examples.gutachten corpus/lex/generated/legislative_verfahren.p2law --alle-wahr
    python3 -m examples.gutachten corpus/lex/generated/verwaltungsakt.p2law \
        --nachweis hinreichend_bestimmt=true --nachweis begruendet_mit_erwaegungen=false

Zwei Betriebsarten
------------------
`--alle-wahr` setzt jeden im Modul referenzierten Nachweis auf `ja`. Damit traegt
jede Stufe, und die Ausgabe zeigt den vollstaendigen Pruefpfad — das ist die
Leseprobe, nicht das Ergebnis eines echten Falls.

Einzelne `--nachweis key=wert` werden darueber gelegt. Mit
`--nachweis begruendet_mit_erwaegungen=false` bricht das Gutachten an genau der
Stufe ab, die diesen Nachweis verlangt — und die Ausgabe nennt sie.

Die Ausgabe ist deterministisch und wird aus dem AST erzeugt. Sie ist keine
Vorlage mit eingesetzten Werten: Aenderst du das Modul, aendert sich der Text.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import lex_upsilon as lu  # noqa: E402
from lex_gutachten import render_gutachten, run_gutachten  # noqa: E402


def _collect_evidence(paths) -> dict:
    """Alle `℧.evidence.<key>`-Pfade eines Moduls, mit `true` vorbelegt."""
    found: dict = {}

    def walk(expr) -> None:
        if isinstance(expr, lu.PathExpr):
            if len(expr.parts) > 2 and expr.parts[0] == "℧" and expr.parts[1] == "evidence":
                found[".".join(expr.parts[2:])] = True
            return
        for field in ("left", "right", "operand", "cond", "expr", "value"):
            inner = getattr(expr, field, None)
            if inner is not None and not isinstance(inner, (str, int, float, bool)):
                walk(inner)
        for item in getattr(expr, "items", ()) or ():
            walk(item)
        for _key, value in getattr(expr, "fields", ()) or ():
            walk(value)
        for arg in getattr(expr, "args", ()) or ():
            walk(arg)

    def walk_stmts(stmts) -> None:
        for stmt in stmts:
            for field in ("expr", "cond"):
                inner = getattr(stmt, field, None)
                if inner is not None:
                    walk(inner)
            for field in ("then_body", "else_body", "body"):
                inner = getattr(stmt, field, None)
                if inner:
                    walk_stmts(inner)
            for branch in getattr(stmt, "branches", ()) or ():
                walk(branch.cond)
                walk(branch.expr)

    for module in paths:
        walk_stmts(module.body)
    return found


def _parse_pairs(pairs) -> dict:
    out: dict = {}
    for pair in pairs or ():
        if "=" not in pair:
            raise SystemExit(f"--nachweis erwartet key=wert, bekommen: {pair!r}")
        key, _, raw = pair.partition("=")
        value = raw.strip().lower()
        if value in ("true", "ja", "1"):
            out[key.strip()] = True
        elif value in ("false", "nein", "0"):
            out[key.strip()] = False
        elif value.replace(".", "", 1).isdigit():
            out[key.strip()] = float(value) if "." in value else int(value)
        else:
            out[key.strip()] = raw
    return out


def _fassungsbefund(ast, entscheidungsdatum: str) -> dict:
    """Fassungsstand der zitierten Instrumente gegen ein Entscheidungsdatum.

    Ein Gutachten prueft gegen den Text, den der Korpus fuehrt — und das ist
    die **aktuelle** Fassung. Wer eine Entscheidung von 2016 nachprueft,
    prueft damit gegen den Text von heute. Der Befund wird hier geholt, nicht
    im Renderer: `corpus/fassungspruefung.py` braucht den Korpus und die
    Fassungstabelle, `lex_gutachten.py` soll beides nicht kennen.

    Fehlt ein Fassungsstand, fehlt der Eintrag. Kein erfundener Stand.
    """
    try:
        from corpus.fassungspruefung import (
            instrument_from_citation,
            load_fassungen,
        )
    except Exception:  # pragma: no cover
        return {}

    fassungen = load_fassungen()
    eintraege = []
    gesehen = set()
    for law in getattr(ast, "laws", ()) or ():
        inst = instrument_from_citation(law.ref, "")
        if not inst or inst in gesehen:
            # Ein Instrument steht meist mehrfach im Obersatz. Der Befund
            # betrifft das Instrument, nicht die einzelne Norm — mehrfach
            # gedruckt waere er derselbe Satz in acht Zeilen.
            continue
        gesehen.add(inst)
        info = fassungen.get(inst)
        # `load()` liefert `Fassung`-Objekte, nicht Dicts. Ein `.get()` darauf
        # war ein AttributeError — genau der Typ Fehler, den ein Test faengt,
        # kein Bericht.
        stand = info.fassungsstand if info is not None else None
        if not stand:
            continue
        befund = "PASST" if stand <= entscheidungsdatum else "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG"
        eintrag = {
            "instrument": inst,
            "fassungsstand": stand,
            "entscheidung": entscheidungsdatum,
            "befund": befund,
        }
        if befund != "PASST":
            from datetime import date

            eintrag["abstand_tage"] = (
                date.fromisoformat(stand) - date.fromisoformat(entscheidungsdatum)
            ).days
        eintraege.append(eintrag)
    return {"instrumente": eintraege} if eintraege else {}


def main() -> None:
    parser = argparse.ArgumentParser(description="Regelmodul als Gutachten rendern")
    parser.add_argument("path")
    parser.add_argument("--alle-wahr", action="store_true",
                        help="jeden Nachweis auf ja setzen (Leseprobe des vollen Pfads)")
    parser.add_argument("--nachweis", action="append", metavar="KEY=WERT")
    parser.add_argument(
        "--entscheidungsdatum",
        metavar="YYYY-MM-DD",
        help="Datum der nachgeprueften Entscheidung. Setzt einen Hinweis, wenn "
        "der Fassungsstand des Instruments juenger ist — der Korpus fuehrt nur "
        "die aktuelle Fassung.",
    )
    parser.add_argument("--aus", help="Datei statt stdout")
    args = parser.parse_args()

    path = pathlib.Path(args.path)
    source = path.read_text(encoding="utf-8")
    ast = lu.parse(source)

    evidence = _collect_evidence(ast.modules) if args.alle_wahr else {}
    uebergeben = _parse_pairs(args.nachweis)

    # Ein Nachweisname, den das Modul nicht kennt, wird nicht stillschweigend
    # uebernommen. Sonst schreibt jemand `--nachweis wirksame_beschwerde=false`,
    # das Modul fragt aber `wirksame_beschwerde_offen` — der Wert landet nirgends,
    # und das Gutachten sagt "alle Voraussetzungen liegen vor". Die Meldung
    # nennt die gemeinten Namen, damit der Tippfehler sichtbar wird.
    bekannt = set(_collect_evidence(ast.modules))
    unbekannt = sorted(set(uebergeben) - bekannt)
    if unbekannt:
        naehe = sorted(bekannt)
        print(
            "Warnung: Nachweis nicht im Modul: "
            + ", ".join(repr(u) for u in unbekannt)
            + "\nBekannte Nachweise: "
            + ", ".join(naehe),
            file=sys.stderr,
        )

    evidence.update(uebergeben)
    if "claim_grade" not in evidence:
        evidence["claim_grade"] = "Grade::A"

    context = {
        "lex": {"dignity_inviolable": True},
        "evidence": evidence,
        "audit": {
            "gamma_max": 0,
            "flags": [],
            "steelman_present": True,
            "crucis_defined": True,
            "self_falsifiable": True,
            "burden_met": True,
            "epsilon_probes": [],
        },
        "trace": {},
    }

    if args.entscheidungsdatum:
        befund = _fassungsbefund(ast, args.entscheidungsdatum)
        if befund:
            context["fassung"] = befund
        abweichend = [
            e for e in (befund.get("instrumente") or [])
            if e.get("befund") != "PASST"
        ]
        if abweichend:
            print(
                "# Fassungshinweis: "
                + ", ".join(
                    f"{e['instrument']} Stand {e['fassungsstand']} "
                    f"(Entscheidung {e['entscheidung']})"
                    for e in abweichend
                )
                + " — geprueft wird gegen die aktuelle Fassung.",
                file=sys.stderr,
            )

    if not args.alle_wahr:
        print(
            "# Hinweis: ohne --alle-wahr gilt jeder nicht angegebene Nachweis als "
            "nicht gefuehrt. Die Pruefung endet dann beim ersten fehlenden Nachweis; "
            "das ist die sichere Richtung.",
            file=sys.stderr,
        )

    report = run_gutachten(ast, context)
    text = render_gutachten(ast, report, context)

    if args.aus:
        pathlib.Path(args.aus).write_text(text, encoding="utf-8")
        print(f"geschrieben: {args.aus}")
    else:
        print(text)

    print(
        f"# {report.construct}: {len(report.stages)} Schritte, "
        f"{'vollstaendig geprueft' if report.is_complete else 'Abbruch bei Schritt ' + str(report.stopped_at)}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
