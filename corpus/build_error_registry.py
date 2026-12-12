"""Fehlercode-Registry aus den Modulen selbst ableiten.

Warum generiert und nicht gepflegt
----------------------------------
Ein Fehlercode traegt im Modul bereits einen deutschen Satz:
`⊥(KEINE_BUNDESKOMPETENZ, "Art. 70 Abs. 1 GG: ...")`. Diesen Satz in eine
zweite Datei abzuschreiben erzeugt zwei Wahrheiten, die auseinanderlaufen —
genau der Fehler, der bei `⊥(CODE, ...)` schon einmal passiert ist.

Dieses Skript liest die Module und traegt den modul-eigenen Text in die Registry
ein. Wo ein Code in mehreren Modulen mit *verschiedenem* Text vorkommt, wird das
im Eintrag vermerkt: dann ist der Code allein nicht eindeutig, und der Modultext
bleibt maszgeblich (so steht es schon in der `note` der Registry).

Prioritaet: vorhandene Eintraege werden **nicht** ueberschrieben. Ein von Hand
formulierter Text bleibt stehen; ergaenzt werden nur fehlende Codes. Damit ist
der Lauf idempotent und zerstoert keine Redaktion.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ROOT_DIR))

import lex_upsilon as lu  # noqa: E402

REGISTRY_PATH = os.path.join(ROOT_DIR, "lex", "error_texts.json")
SCHEMA_PATH = os.path.join(ROOT_DIR, "norm_rule_schema.json")


def _kind(code: str) -> str:
    """Grobe Sachgebietszuordnung aus dem Code selbst.

    Kein semantisches Urteil, nur eine Sortierhilfe fuer die Lesbarkeit der
    Registry. Ein Code, der in keine Schublade passt, bleibt `allgemein`.
    """
    rules = (
        ("grundrecht", ("WESENSGEHALT", "SCHRANKE", "EINGRIFF", "GEHOER", "MEINUNG",
                        "GLAUBE", "GEWISSEN", "VERSAMMLUNG", "BERUF", "EIGENTUM",
                        "WOHNUNG", "FERNMELDE", "PETITION", "ASYL", "AUSLIEFERUNG",
                        "AUSBUERGERUNG", "MENSCHENWUERDE", "GLEICHHEIT", "DIFFERENZIERUNG",
                        "UNVERHAELTNISMAESSIG", "ZITIERGEBOT", "VERWIRKUNG")),
        ("legislative", ("INITIATIV", "BUNDESRAT", "VERFAHRENSART", "ZUSTANDE", "VERKUENDUNG",
                         "ERMAECHTIGUNG", "KOMPETENZ", "SPERRWIRKUNG", "RANGKOLLISION",
                         "KATALOG", "GESETZGEBUNGSNOTSTAND", "EWIGKEITSGARANTIE",
                         "VERFASSUNGSAENDERUNG", "ZUSTIMMUNG_DES_BUNDESRATES")),
        ("exekutive", ("VERWALTUNGSAKT", "BESTIMMTHEIT", "BEGRUENDUNG", "ERMESSEN",
                       "RUECKNAHME", "WIDERRUF", "ANHOERUNG", "BEKANNTGABE", "NICHTIG",
                       "SOFORTVOLLZUG", "BEHOERDENAUFBAU", "WEISUNGSBINDUNG",
                       "BUNDESAUFSICHT", "AMTSHILFE", "STELLVERTRETUNG", "RESSORTPRINZIP",
                       "ERNENNUNG", "KANZLERWAHL", "VERTRAUENSFRAGE", "AMTSEID",
                       "GEGENZEICHNUNG", "IMMUNITAET", "KOMMANDOGEWALT")),
        ("kontrolle", ("RECHNUNGSPRUEFUNG", "ENTLASTUNG", "PRUEFUNGSUMFANG", "UNABHAENGIG",
                       "BINDUNGSWIRKUNG", "NOTENBANK", "BERICHTSPFLICHT", "STABILITAETSRAT")),
        ("haushalt", ("HAUSHALT", "AUSGABE", "KREDIT", "ERTRAGSHOHEIT", "FINANZAUSGLEICH",
                      "FINANZVERWALTUNG", "STEUERKOMPETENZ", "FINANZHILFE", "SOLIDARBEITRAG",
                      "AUSGABENLAST", "NOTLAGENHILFE", "UEBERPLANMAESSIGE")),
        ("foederation", ("SELBSTVERWALTUNG", "LAENDERBETEILIGUNG", "STIMMENGEWICHTUNG",
                         "GEBIETSAENDERUNG", "BUNDESTREUE", "PERSONALVERTEILUNG",
                         "ZUSAMMENSETZUNG", "GEMEINSCHAFTSAUFGABE", "KOSTENANTEIL",
                         "IT_ZUSAMMENARBEIT", "LEISTUNGSVERGLEICH", "WAHLGREMIUM",
                         "HAUPTSTADT", "HANDELSFLOTTE", "VERTRETUNG")),
        ("judikative", ("RICHTER", "SPRUCHKOERPER", "GESETZLICHEN_RICHTER", "STRAFBARE",
                        "FREIHEITSENTZIEHUNG", "RECHTSWEG", "RECHTSBEHELF", "GERICHT",
                        "TODESSTRAFE", "OBERSTE", "ZUSTAENDIGKEIT", "LANDESVERFASSUNGSSTREIT",
                        "AMTSPFLICHT", "HAFTUNG", "BVERFG")),
        ("datenschutz", ("DATENSCHUTZ", "DSFA", "AUTOMATISIERTE_ENTSCHEIDUNG",
                         "RECHTSGRUNDLAGE", "ABHILFEBEFUGNIS", "BUSSGELD", "BESCHWERDE")),
        ("ki", ("KI_PRAKTIK", "RISIKOKLASSE", "RISIKOMANAGEMENT", "MARKTUEBERWACHUNG",
                "AUFSICHT_NUR_FORMAL")),
        ("europa", ("CHARTA", "GRUNDRECHT", "DISKRIMINIERUNG", "GUTE_VERWALTUNG",
                    "HOHEITSRECHTE", "VERTRAG_OHNE", "INTEGRATIONSGRENZE", "KRIEGSWAFFEN")),
        ("emrk", ("MENSCHENUNWUERDIGE", "VERFAHREN_UNFAIR", "EINGRIFF_UNVERHAELTNISMAESSIG",
                  "WIRKSAME_BESCHWERDE", "ERSCHOEPFT")),
    )
    upper = code.upper()
    for kind, markers in rules:
        if any(marker in upper for marker in markers):
            return kind
    return "allgemein"


def _collect() -> Dict[str, List[Dict[str, str]]]:
    """code -> [{module, text}] aus allen Modulen (generiert und handgeschrieben)."""
    found: Dict[str, List[Dict[str, str]]] = {}
    directories = (os.path.join(ROOT_DIR, "lex", "generated"), os.path.join(ROOT_DIR, "lex"))
    for directory in directories:
        if not os.path.isdir(directory):
            continue
        for filename in sorted(os.listdir(directory)):
            if not filename.endswith(".p2law"):
                continue
            path = os.path.join(directory, filename)
            with open(path, "r", encoding="utf-8") as fh:
                try:
                    ast = lu.parse(fh.read())
                except lu.DslError:
                    continue
            for module in ast.modules:
                _walk(module.body, filename, found)
    return found


def _walk(stmts, module: str, found: Dict[str, List[Dict[str, str]]]) -> None:
    for stmt in stmts:
        if isinstance(stmt, lu.RequireStmt) and stmt.error is not None:
            entry = found.setdefault(stmt.error.code, [])
            if stmt.error.message:
                entry.append({"module": module, "text": stmt.error.message})
        elif isinstance(stmt, lu.IfStmt):
            _walk(stmt.then_body, module, found)
            _walk(stmt.else_body, module, found)
        elif isinstance(stmt, lu.DefaultScopeStmt):
            for branch in stmt.branches:
                if isinstance(branch.expr, lu.ErrorExpr):
                    entry = found.setdefault(branch.expr.code, [])
                    if branch.expr.message:
                        entry.append({"module": module, "text": branch.expr.message})


def main() -> None:
    with open(REGISTRY_PATH, "r", encoding="utf-8") as fh:
        registry: Dict[str, Any] = json.load(fh)
    codes: Dict[str, Any] = registry.setdefault("codes", {})
    collected = _collect()

    added, ambiguous = [], []
    for code in sorted(collected):
        occurrences = collected[code]
        texts = {o["text"] for o in occurrences}
        if code in codes:
            continue
        if len(texts) > 1:
            ambiguous.append(code)
        primary = occurrences[0]["text"].rstrip(".")
        entry: Dict[str, Any] = {
            "de": primary,
            "en": "",  # bewusst leer statt maschinell uebersetzt
            "kind": _kind(code),
            "note": (
                "Der Code traegt in mehreren Modulen verschiedene Texte; der "
                "Modultext bleibt maszgeblich. Hier steht der erste belegte Text."
                if len(texts) > 1
                else "Aus dem Modultext abgeleitet (corpus/build_error_registry.py)."
            ),
        }
        codes[code] = entry
        added.append(code)

    registry["codes"] = dict(sorted(codes.items()))
    with open(REGISTRY_PATH, "w", encoding="utf-8") as fh:
        json.dump(registry, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    print(json.dumps(
        {
            "added": len(added),
            "ambiguous": len(ambiguous),
            "total_codes": len(registry["codes"]),
            "en_missing": sum(1 for c in registry["codes"].values() if not c.get("en")),
        },
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
