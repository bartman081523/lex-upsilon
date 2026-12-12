"""
AST → natürliche Sprache für LEX-℧ (`p2-stable`).

Warum es diese Datei gibt
-------------------------
Die Pipeline konnte bisher Regeln *ausführen* und das Ergebnis als
Richtervorlage *rendern* — aber der deutsche Text war handgeschrieben: er stand
als String-Literal in `⊥(CODE, "…")` und in einer Vorlagenfunktion. Damit war die
Begründung nicht aus der Regel *herleitbar*, sondern nur neben ihr abgelegt.

`describe()` schließt diese Lücke: es liest den AST und baut die Begründung aus
den Regeln selbst — Stufen, Voraussetzungen, Fehlercodes, Normanker.

Grenze der Aussage
------------------
`describe()` erzeugt eine *strukturelle* Beschreibung der Regel, keine
Rechtsauslegung. Ein Satz wie „Voraussetzung X muss erfüllt sein" gibt wieder,
was im Modul steht, nicht was das Gesetz bedeutet. Der normative Gehalt bleibt
im Modul und in den dort verankerten Normtexten (`law`-Anker).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

import lex_upsilon as lu

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
ERROR_TEXTS_PATH = os.path.join(ROOT_DIR, "corpus", "lex", "error_texts.json")

# Stufenbezeichnungen der Verhältnismäßigkeitsprüfung. Deklarativ, nicht im Code
# verstreut: eine neue Stufe erfordert einen Eintrag, keinen neuen `if`-Zweig.
STAGE_NAMES_DE = {
    0: "Schutzbereich / Ausgangsprüfung",
    1: "Eingriff / Normverankerung",
    2: "Legitimer Zweck",
    3: "Geeignetheit",
    4: "Erforderlichkeit",
    5: "Angemessenheit",
    6: "Entscheidungserheblichkeit",
    7: "Rahmenprüfung",
    8: "Selbstkontrolle (Fixpunkt)",
    9: "Invarianzprüfung",
    10: "Synthese",
    11: "Abwägung und Ergebnis",
    12: "Ergebnis",
    13: "Selbstkritik",
    14: "Lückenmaß",
}

# Die Nummern oben sind die Leiter der Verhältnismäßigkeitsprüfung. Sie gelten nur
# für Konstrukte, die diese Leiter tatsächlich abbilden. Die generierten Module
# (corpus/lex/generated/) verwenden Stage-Nummern als reine Reihenfolge — dort
# hiesse „Stufe 2 = Legitimer Zweck" neben § 39 VwVfG schlicht die Unwahrheit.
#
# Deshalb: numerische Stufennamen nur für die ausdrücklich gelisteten Leitern,
# sonst der Modulname. Die Liste ist kurz und belegt; sie wächst nicht mit.
PROPORTIONALITY_CONSTRUCTS = frozenset({
    "RechtsherleitungUmgangsrecht",
    "SozialDatenschutzGrundrechte",
    "GewaltenteilungJugendamt",
    "ConstitutionalUnBridge",
})

RELATIONS_DE = {
    "==": "ist gleich",
    "!=": "ist ungleich",
    "<=": "ist höchstens",
    ">=": "ist mindestens",
    "<": "ist kleiner als",
    ">": "ist größer als",
    "&&": "und",
    "||": "oder",
    "->": "daraus folgt",
    "->s": "daraus folgt strikt",
    "(+)": "zusammen mit",
    "compose": "verknüpft mit",
}


def load_error_texts(path: str = ERROR_TEXTS_PATH) -> Dict[str, Any]:
    """Read the error-code registry; an empty registry is not an error."""
    if not os.path.exists(path):
        return {"codes": {}}
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _humanise(ident: str) -> str:
    """`umgang_gelebte_bindung` -> `umgang gelebte bindung`."""
    parts = [p for p in ident.replace("-", "_").split("_") if p]
    return " ".join(parts) if parts else ident


def _path_de(parts: Sequence[str]) -> str:
    """`('℧','evidence','umgang_eingeschraenkt')` -> `Nachweis „umgang eingeschraenkt“`."""
    if not parts:
        return "Wert"
    if parts[0] in ("℧", "U"):
        rest = list(parts[1:])
        if not rest:
            return "Kontext"
        stratum, tail = rest[0], rest[1:]
        label = " ".join(_humanise(t) for t in tail) if tail else stratum
        stratum_de = {
            "lex": "Normschicht",
            "evidence": "Nachweis",
            "audit": "Prüfprotokoll",
            "trace": "Ablaufprotokoll",
        }.get(stratum, stratum)
        return f"{stratum_de} „{label}“"
    return " ".join(_humanise(p) for p in parts)


def _expr_de(expr: Any, depth: int = 0) -> str:
    """Render an expression as German prose, never as raw AST syntax."""
    if depth > 6:
        return "…"
    if isinstance(expr, lu.Literal):
        value = expr.value
        if isinstance(value, bool):
            return "ja" if value else "nein"
        if isinstance(value, str):
            return f"„{value}“"
        return str(value)
    if isinstance(expr, lu.PathExpr):
        return _path_de(expr.parts)
    if isinstance(expr, lu.UnaryOp):
        inner = _expr_de(expr.operand, depth + 1)
        return f"nicht ({inner})" if expr.op == "!" else f"-({inner})"
    if isinstance(expr, lu.BinOp):
        left = _expr_de(expr.left, depth + 1)
        right = _expr_de(expr.right, depth + 1)
        rel = RELATIONS_DE.get(expr.op, expr.op)
        return f"{left} {rel} {right}"
    if isinstance(expr, lu.CallExpr):
        args = ", ".join(_expr_de(a, depth + 1) for a in expr.args)
        return f"{_humanise(expr.name)}({args})" if args else _humanise(expr.name)
    if isinstance(expr, lu.BoxExpr):
        inner = _expr_de(expr.expr, depth + 1)
        anchor = _expr_de(expr.anchor, depth + 1)
        bits = [f"bewachten Fixpunkt von {inner}", f"verankert an {anchor}"]
        if expr.fuel is not None:
            bits.append(f"höchstens {expr.fuel} Schritte")
        if expr.wick is not None:
            bits.append(f"Dämpfung {expr.wick}")
        return ", ".join(bits)
    if isinstance(expr, lu.RecordLit):
        fields = ", ".join(f"{_humanise(k)}: {_expr_de(v, depth + 1)}" for k, v in expr.fields)
        return f"{{ {fields} }}"
    if isinstance(expr, lu.ListLit):
        return ", ".join(_expr_de(i, depth + 1) for i in expr.items)
    return str(expr)


def stage_label(construct_name: str, module: Any) -> str:
    """Wie eine Stufe zu benennen ist, ohne eine Leiter zu erfinden.

    `RechtsherleitungUmgangsrecht` bildet die Verhältnismäßigkeitsleiter ab — dort
    ist „Stufe 4: Erforderlichkeit" richtig. Ein generiertes Modul prüft dagegen
    § 39 VwVfG in Stufe 2; „Legitimer Zweck" wäre dort eine falsche Aussage.
    """
    stage = getattr(module, "stage", None)
    if construct_name in PROPORTIONALITY_CONSTRUCTS and stage in STAGE_NAMES_DE:
        return f"Stufe {stage}: {STAGE_NAMES_DE[stage]}"
    name = _humanise(getattr(module, "name", ""))
    if stage is None:
        return f"{name} (ohne Stufe)"
    return f"Stufe {stage}: {name}"


def _error_text(code: str, registry: Dict[str, Any], lang: str) -> str:
    entry = (registry.get("codes") or {}).get(code) or {}
    return entry.get(lang) or entry.get("de") or f"Fehlercode {code}"


def _statements_de(
    stmts: Sequence[Any],
    registry: Dict[str, Any],
    lang: str,
    indent: int = 0,
) -> List[str]:
    pad = "  " * indent
    out: List[str] = []
    for stmt in stmts:
        if isinstance(stmt, lu.RequireStmt):
            cond = _expr_de(stmt.cond)
            if stmt.error is not None:
                code = stmt.error.code
                detail = stmt.error.message or _error_text(code, registry, lang)
                out.append(f"{pad}- Voraussetzung: {cond}. Fehlt sie, endet die Prüfung mit "
                           f"{code} ({detail}).")
            else:
                out.append(f"{pad}- Voraussetzung: {cond}.")
        elif isinstance(stmt, lu.IfStmt):
            out.append(f"{pad}- Wenn {_expr_de(stmt.cond)}:")
            out.extend(_statements_de(stmt.then_body, registry, lang, indent + 1))
            if stmt.else_body:
                out.append(f"{pad}- Andernfalls:")
                out.extend(_statements_de(stmt.else_body, registry, lang, indent + 1))
        elif isinstance(stmt, lu.DefaultScopeStmt):
            out.append(f"{pad}- Vorrangregel für „{_humanise(stmt.target)}“:")
            for br in stmt.branches:
                cond = _expr_de(br.cond)
                val = _expr_de(br.expr)
                if br.exception_of:
                    base_note = (
                        f" und verdrängt „{br.label}“" if br.label else " und verdrängt alle Grundregeln"
                    )
                    out.append(f"{pad}  - Ausnahme „{br.exception_of}“ greift, wenn {cond}{base_note}; "
                               f"dann gilt {val}.")
                else:
                    out.append(f"{pad}  - Grundregel „{br.label}“: wenn {cond}, gilt {val}.")
        elif isinstance(stmt, lu.EmitStmt):
            out.append(f"{pad}- Festgehalten: {_path_de(stmt.target_path)} wird "
                       f"{_expr_de(stmt.expr)}.")
        elif isinstance(stmt, lu.LetStmt):
            out.append(f"{pad}- Hilfswert „{_humanise(stmt.name)}“ ist {_expr_de(stmt.expr)}.")
        elif isinstance(stmt, lu.ReturnStmt):
            out.append(f"{pad}- Ergebnis: {_expr_de(stmt.expr)}.")
    return out


@dataclass(frozen=True)
class ModuleDescription:
    name: str
    stage: Optional[int]
    stage_name: str
    lines: List[str]

    def to_text(self) -> str:
        return "\n".join(self.lines)


def describe_module(
    module: lu.ModuleDecl,
    registry: Dict[str, Any],
    lang: str = "de",
    construct_name: str = "",
) -> ModuleDescription:
    stage = module.stage
    label = stage_label(construct_name, module)
    stage_name = label if stage is not None else "ohne Stufe"
    header = f"### {label}"
    lines = [header, "", f"Modul `{module.name}` prüft:"]
    body = _statements_de(module.body, registry, lang)
    if not body:
        body = ["  - (keine Prüfschritte)"]
    lines.extend(body)
    return ModuleDescription(name=module.name, stage=stage, stage_name=stage_name, lines=lines)


def describe(ast: lu.ConstructDecl, lang: str = "de", registry: Optional[Dict[str, Any]] = None) -> str:
    """Render a whole construct as German (or English) prose.

    Deterministic: the same AST yields the same text. No network, no clock, no
    randomness — that is what makes the output checkable.
    """
    registry = registry if registry is not None else load_error_texts()
    modules = sorted(ast.modules, key=lambda m: (m.stage if m.stage is not None else 99, m.name))
    pipeline = list(ast.pipeline)

    lines: List[str] = []
    lines.append(f"# {ast.name}")
    lines.append("")
    lines.append(f"Fassung `{ast.version}`, Epoche {ast.epoch}. "
                 f"Die Prüfung läuft in {len(pipeline)} Schritten über {len(modules)} Module.")
    lines.append("")

    if ast.laws:
        lines.append("## Verankerte Normen")
        lines.append("")
        for law in ast.laws:
            lines.append(f"- **{law.ref}** — „{law.text}“")
        lines.append("")

    lines.append("## Prüfpfad")
    lines.append("")
    by_name = {m.name: m for m in modules}
    for index, name in enumerate(pipeline, start=1):
        module = by_name.get(name)
        if module is None:
            lines.append(f"{index}. Modul `{name}` ist im Pipeline-Schritt genannt, "
                         f"aber nicht deklariert.")
            lines.append("")
            continue
        desc = describe_module(module, registry, lang, construct_name=ast.name)
        desc_lines = list(desc.lines)
        desc_lines[0] = f"{index}. {desc_lines[0].lstrip('# ').strip()}"
        lines.extend(desc_lines)
        lines.append("")

    used_errors = _collect_error_codes(ast)
    if used_errors:
        lines.append("## Mögliche Abbruchgründe")
        lines.append("")
        for code in sorted(used_errors):
            lines.append(f"- `{code}` — {_error_text(code, registry, lang)}")
        lines.append("")

    if lang == "de":
        lines.append("## Grenze dieser Beschreibung")
        lines.append("")
        lines.append("Der Text gibt wieder, was in den Regeln steht. Er ist keine "
                     "Rechtsauslegung und ersetzt keine Prüfung des Einzelfalls.")
    return "\n".join(lines).rstrip() + "\n"


def _collect_error_codes(ast: lu.ConstructDecl) -> set:
    codes: set = set()

    def walk(stmts: Sequence[Any]) -> None:
        for stmt in stmts:
            if isinstance(stmt, lu.RequireStmt) and stmt.error is not None:
                codes.add(stmt.error.code)
            elif isinstance(stmt, lu.IfStmt):
                walk(stmt.then_body)
                walk(stmt.else_body)

    for module in ast.modules:
        walk(module.body)
    return codes


def describe_file(path: str, lang: str = "de") -> str:
    with open(path, "r", encoding="utf-8") as fh:
        source = fh.read()
    return describe(lu.parse(source), lang=lang)
