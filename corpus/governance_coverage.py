"""Vollstaendigkeitsmessung der AI-Governance-Abdeckung.

Warum ein Messinstrument und keine Behauptung
---------------------------------------------
"Vollstaendig" ist ohne Bezugsmenge kein pruefbarer Satz. Dieses Modul legt die
Bezugsmenge fest (alle Artikel des Grundgesetzes, gegliedert nach den amtlichen
Abschnitten) und misst je Artikel, in welcher Form er im Framework vorkommt:

    STUFE       Der Artikel traegt eine Voraussetzung in einem Regelmodul.
                Das ist die staerkste Form: die Norm entscheidet ueber Abbruch.
    ANKER       Der Artikel ist in einem Modul als Normschicht (`℧.trace`) oder
                Gesetzestext (`law`) referenziert, aber ohne eigene Stufe.
    NUR_TEXT    Der Artikel liegt im Volltextkorpus, sonst nirgends.

Die drei Klassen sind bewusst getrennt. Ein Artikel, der nur als Ankerliste im
Trace steht, prueft nichts — ihn als "abgedeckt" zu zaehlen waere die Art von
Selbsttaeuschung, die dieses Projekt an anderen Stellen bereits korrigiert hat
(siehe SPEC "Vier behobene Identitaetsfehler").

Die Messung ist reproduzierbar: kein Netz, keine Uhr, keine Menge ohne
Sortierung. Zwei Laeufe liefern dasselbe Ergebnis.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, Iterable, List, Set, Tuple

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ROOT_DIR))

import lex_upsilon as lu  # noqa: E402

LEX_DIR = os.path.join(ROOT_DIR, "lex")
GENERATED_DIR = os.path.join(LEX_DIR, "generated")
GG_PATH = os.path.join(ROOT_DIR, "json", "gg.json")
SCHEMA_PATH = os.path.join(ROOT_DIR, "norm_rule_schema.json")
OUT_PATH = os.path.join(ROOT_DIR, "governance_coverage.json")
EXCLUSIONS_PATH = os.path.join(ROOT_DIR, "coverage_exclusions.json")

# Text-Registries enthalten keine Regeln; ihre "Module" sind Artikel-Listen.
# Sie mitzuzaehlen wuerde die Abdeckung kuenstlich erhoehen.
REGISTRY_FILES = frozenset(
    {
        "complete_norm_index.p2law",
        "full_norm_registry.p2law",
        "statutory_norm_registry.p2law",
        "caselaw_norm_registry.p2law",
    }
)


def _gg_sections() -> Dict[str, List[str]]:
    """Artikel-IDs je amtlichem GG-Abschnitt, in Numerik-Reihenfolge."""
    with open(GG_PATH, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    sections: Dict[str, List[str]] = {}
    for art in doc.get("articles", []):
        section = art.get("section") or "(ohne Abschnitt)"
        sections.setdefault(section, []).append(f"GG_Art_{art['article_number']}")
    for ids in sections.values():
        ids.sort(key=_article_sort_key)
    return dict(sorted(sections.items(), key=lambda kv: _section_sort_key(kv[0])))


def _article_sort_key(norm_id: str) -> Tuple[int, str]:
    suffix = norm_id.rsplit("_", 1)[-1]
    digits = "".join(ch for ch in suffix if ch.isdigit()) or "0"
    letters = "".join(ch for ch in suffix if ch.isalpha())
    return (int(digits), letters)


_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _section_sort_key(name: str) -> Tuple[int, str]:
    """`XI. ...` -> (11, ...), `IV a. ...` -> (4, 'a').

    Ein echter roemischer Parser, nicht `value * 10 + ziffer`: letzteres liest
    `II` als 11 und `III` als 111 und stellte die Abschnitte in die Reihenfolge
    I, V, X, II, IV, IX … — sichtbar falsch im ersten Bericht.

    Subtraktiv: steht eine kleinere vor einer groesseren, wird sie abgezogen
    (`IV` = 5 - 1 = 4). Buchstabensuffixe (`IV a`) werden als Tiebreak gefuehrt.
    """
    head = name.split(".")[0].strip()
    letters = head.replace(" ", "")
    total = 0
    suffix = ""
    for index, ch in enumerate(letters.upper()):
        if ch not in _ROMAN_VALUES:
            suffix = letters[index:]
            break
        value = _ROMAN_VALUES[ch]
        nxt = letters[index + 1].upper() if index + 1 < len(letters) else ""
        if nxt in _ROMAN_VALUES and _ROMAN_VALUES[nxt] > value:
            total -= value
        else:
            total += value
    else:
        suffix = ""
    if not total:
        return (999, name)
    return (total, suffix)


def _rule_modules() -> List[Tuple[str, lu.ConstructDecl]]:
    """Alle geparsten Regelmodule (ohne Text-Registries), nach Dateiname sortiert."""
    modules: List[Tuple[str, lu.ConstructDecl]] = []
    for directory in (GENERATED_DIR, LEX_DIR):
        if not os.path.isdir(directory):
            continue
        for filename in sorted(os.listdir(directory)):
            if not filename.endswith(".p2law") or filename in REGISTRY_FILES:
                continue
            path = os.path.join(directory, filename)
            with open(path, "r", encoding="utf-8") as fh:
                try:
                    ast = lu.parse(fh.read())
                except lu.DslError:
                    continue
            modules.append((filename, ast))
    return modules


def _norm_ids_in_trace(ast: lu.ConstructDecl) -> Set[str]:
    """Norm-IDs, die in einer `℧.trace.* ⇾ [...]`-Liste stehen.

    Der Generator schreibt dort die Ankerliste. Ein Artikel in dieser Liste ist
    referenziert, prueft aber nichts — er wird als ANKER gezaehlt, nicht als
    STUFE. Deshalb ist die Trennung im Report wichtig.
    """
    found: Set[str] = set()

    def scan(node: Any) -> None:
        """Sammle Norm-IDs aus Listen und Records, rekursiv."""
        if isinstance(node, lu.ListLit):
            for item in node.items:
                if isinstance(item, lu.Literal) and isinstance(item.value, str):
                    if _looks_like_norm(item.value):
                        found.add(item.value)
                else:
                    scan(item)
        elif isinstance(node, lu.RecordLit):
            for _key, value in node.fields:
                scan(value)

    def walk(stmts: Iterable[Any]) -> None:
        for stmt in stmts:
            if isinstance(stmt, lu.EmitStmt):
                scan(stmt.expr)
            elif isinstance(stmt, lu.IfStmt):
                walk(stmt.then_body)
                walk(stmt.else_body)

    for module in ast.modules:
        walk(module.body)
    return found


def _looks_like_norm(value: str) -> bool:
    """`GG_Art_76`, `VWVFG_Sec_35`, `BVERFGG_Sec_31` — Kanonische ID-Form."""
    if value.count("_") < 1:
        return False
    head = value.split("_")[0]
    if not (head.isupper() or head.isdigit()):
        return False
    return "_Art_" in value or "_Sec_" in value


def measure(schema_path: str = SCHEMA_PATH) -> Dict[str, Any]:
    """Abdeckung je GG-Artikel, aggregiert nach Abschnitt."""
    with open(schema_path, "r", encoding="utf-8") as fh:
        schema = json.load(fh)

    stage_norms: Dict[str, Set[str]] = {}
    for slug, spec in schema["modules"].items():
        for stage in spec.get("stages", []):
            stage_norms.setdefault(stage["norm"], set()).add(slug)
        for norm in spec.get("target_norms", []):
            stage_norms.setdefault(norm, set())

    anchored: Dict[str, Set[str]] = {}
    for filename, ast in _rule_modules():
        for norm in _norm_ids_in_trace(ast):
            anchored.setdefault(norm, set()).add(filename)
        for law in ast.laws:
            for norm in _norm_ids_from_citation(law.ref):
                anchored.setdefault(norm, set()).add(filename)

    excluded = _load_exclusions()
    sections = _gg_sections()
    report_sections: List[Dict[str, Any]] = []
    totals = {"STUFE": 0, "ANKER": 0, "NUR_TEXT": 0}

    for section, ids in sections.items():
        rows = []
        for norm_id in ids:
            if norm_id in stage_norms and stage_norms[norm_id]:
                kind = "STUFE"
                where = sorted(stage_norms[norm_id])
            elif norm_id in anchored:
                kind = "ANKER"
                where = sorted(anchored[norm_id])
            else:
                kind = "NUR_TEXT"
                where = []
            entry = excluded.get(norm_id)
            totals[kind] += 1
            rows.append({
                "norm": norm_id,
                "kind": kind,
                "where": where,
                "excluded": entry["category"] if entry else None,
                "reason": entry["reason"] if entry else None,
            })
        report_sections.append(
            {
                "section": section,
                "articles": len(rows),
                "stage": sum(1 for r in rows if r["kind"] == "STUFE"),
                "anchor": sum(1 for r in rows if r["kind"] == "ANKER"),
                "text_only": sum(1 for r in rows if r["kind"] == "NUR_TEXT"),
                "rows": rows,
            }
        )

    unexplained = [
        r["norm"]
        for section in report_sections
        for r in section["rows"]
        if r["kind"] == "NUR_TEXT" and not r["excluded"]
    ]
    total_articles = sum(totals.values())
    covered = totals["STUFE"] + totals["ANKER"]
    return {
        "schema": os.path.basename(schema_path),
        "rule_modules": len(_rule_modules()),
        "gg_articles": total_articles,
        "totals": totals,
        "covered_share": round(covered / total_articles, 4) if total_articles else 0.0,
        "stage_share": round(totals["STUFE"] / total_articles, 4) if total_articles else 0.0,
        "excluded_articles": sum(1 for c in report_sections for r in c["rows"] if r["excluded"]),
        "unexplained_text_only": unexplained,
        "sections": report_sections,
    }


def _load_exclusions() -> Dict[str, Dict[str, str]]:
    """Artikel ohne Regel, mit Begruendung. Fehlt die Datei, ist die Liste leer
    und jede Luecke erscheint als unerklaert — das ist die sichere Richtung."""
    if not os.path.exists(EXCLUSIONS_PATH):
        return {}
    with open(EXCLUSIONS_PATH, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    return doc.get("excluded", {})


def _norm_ids_from_citation(ref: str) -> Set[str]:
    """`Art. 6 Abs. 2 S. 1 GG` -> `GG_Art_6`.

    Bewusst schmal: nur die Formen, die im Korpus als `law`-Anker vorkommen. Ein
    breiterer Parser wuerde hier Zuordnungen erfinden, und eine erfundene
    Zuordnung ist schlimmer als eine fehlende.
    """
    import re

    found: Set[str] = set()
    for match in re.finditer(r"Art\.?\s*(\d+[a-z]?)\s*(?:Abs\.?\s*\d+\s*)?(?:S\.?\s*\d+\s*)?GG", ref):
        found.add(f"GG_Art_{match.group(1)}")
    for match in re.finditer(r"§{1,2}\s*(\d+[a-z]?)\s*(?:Abs\.?\s*\d+\s*)?(BVerfGG|VwVfG|VwGO|BGB|FamFG)", ref):
        fam = {
            "BVerfGG": "BVERFGG",
            "VwVfG": "VWVFG",
            "VwGO": "VWGO",
            "BGB": "BGB_FAM",
            "FamFG": "FAMFG",
        }[match.group(2)]
        found.add(f"{fam}_Sec_{match.group(1)}")
    return found


def _de_percent(value: float) -> str:
    """0.5771 -> '57,7 %' — deutsche Zahlenschreibweise, nicht '57.71%'."""
    return f"{value * 100:.1f}".replace(".", ",") + " %"


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Governance-Abdeckung des Grundgesetzes",
        "",
        f"Bezugsmenge: **{report['gg_articles']} GG-Artikel** in "
        f"{len(report['sections'])} amtlichen Abschnitten, gemessen gegen "
        f"**{report['rule_modules']} Regelmodule**.",
        "",
        "| Klasse | Bedeutung | Artikel |",
        "|---|---|---:|",
        f"| `STUFE` | traegt eine Voraussetzung, entscheidet ueber Abbruch | {report['totals']['STUFE']} |",
        f"| `ANKER` | referenziert, prueft aber nichts | {report['totals']['ANKER']} |",
        f"| `NUR_TEXT` | nur im Volltextkorpus | {report['totals']['NUR_TEXT']} |",
        "",
        f"Regelgestuetzt: **{_de_percent(report['stage_share'])}**. "
        f"Irgendwie referenziert: **{_de_percent(report['covered_share'])}**.",
        "",
        f"Von den {report['totals']['NUR_TEXT']} Artikeln ohne Regel sind "
        f"**{report['excluded_articles']} begruendet ausgeschlossen**. "
        f"Unerklaert: **{len(report['unexplained_text_only'])}**"
        + (f" — {', '.join(report['unexplained_text_only'])}" if report['unexplained_text_only'] else "") + ".",
        "",
        "Die Ausschlussgruende stehen in `corpus/coverage_exclusions.json` und sind",
        "je Artikel benannt: `uebergangsrecht` (Frist abgelaufen), `aufgehoben`",
        "(weggefallen) und `fortgeltend` (gilt, ist aber kein Pruefpfad dieses",
        "Frameworks). Die dritte Kategorie ist eine Abgrenzung, keine Erledigung —",
        "Art. 140 GG etwa gilt fort und uebernimmt das Staatskirchenrecht der",
        "Weimarer Verfassung.",
        "",
        "## Je Abschnitt",
        "",
        "| Abschnitt | Art. | `STUFE` | `ANKER` | `NUR_TEXT` |",
        "|---|---:|---:|---:|---:|",
    ]
    for section in report["sections"]:
        lines.append(
            f"| {section['section']} | {section['articles']} | {section['stage']} | "
            f"{section['anchor']} | {section['text_only']} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    report = measure()
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    # Das Markdown wurde frueher **nicht** geschrieben: `render_markdown` war
    # vorhanden, aber ungenutzt, und GOVERNANCE_COVERAGE.md damit von Hand
    # gepflegt. Folge: der Bericht konnte veralten, ohne dass es auffiel —
    # und die Aussage darin war nicht aus dem Lauf reproduzierbar.
    md_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "GOVERNANCE_COVERAGE.md")
    with open(os.path.normpath(md_path), "w", encoding="utf-8") as fh:
        fh.write(render_markdown(report))
    print(json.dumps(
        {
            "gg_articles": report["gg_articles"],
            "totals": report["totals"],
            "stage_share": report["stage_share"],
            "written": os.path.relpath(OUT_PATH, os.path.dirname(ROOT_DIR)),
            "markdown": "GOVERNANCE_COVERAGE.md",
        },
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
