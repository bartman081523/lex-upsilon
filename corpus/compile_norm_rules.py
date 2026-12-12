"""
Generator: Normpruefpfad-Schema → `.p2law`-Modul.

Warum ein Generator statt handgeschriebener Module
--------------------------------------------------
Ein Pruefpfad ist strukturell immer dasselbe: eine geordnete Stufenliste, je
Stufe eine Voraussetzung mit Abbruchgrund. Handgeschrieben ist das 40 Zeilen
Dialekt pro Norm und damit fehleranfaellig — der Platzhalter `⊥(CODE, ...)` in
`sozialrecht_datenschutz_grundrechte.p2law` ist der Beleg.

Das Schema (`corpus/norm_rule_schema.json`) ist die Eingabe, das erzeugte
`.p2law` wird **eingecheckt** und per Digest geprueft. Damit gibt es keine zwei
handgepflegten Wahrheiten: das Modul ist abgeleitet, nicht gepflegt.

Determinismus
-------------
Gleiches Schema ⇒ byte-identisches Modul. Kein Zeitstempel, keine Mengen­
iteration, keine Sortierung ohne Tiebreak.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any, Dict, List, Tuple

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(ROOT_DIR, "norm_rule_schema.json")
OUT_DIR = os.path.join(ROOT_DIR, "lex", "generated")
MANIFEST_PATH = os.path.join(ROOT_DIR, "lex", "generated", "generated_manifest.json")

HEADER = """// ERZEUGT von corpus/compile_norm_rules.py — NICHT von Hand bearbeiten.
// Quelle: corpus/norm_rule_schema.json (Modul "{slug}", Version {version})
// Aenderung am Pruefpfad gehoert ins Schema, nicht in diese Datei.
"""


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate(schema: Dict[str, Any]) -> None:
    """Reject a schema that cannot produce a parsable module.

    A stray space inside an error code (`VERNACHL AESSIGT`) renders a module that
    parses as garbage and only fails at the second token. Catching it here names
    the offending stage instead of a column number 30 lines later.
    """
    problems = []
    for slug, spec in sorted(schema.get("modules", {}).items()):
        if not _IDENT_RE.match(slug):
            problems.append(f"{slug}: module slug is not an identifier")
        for stage in spec.get("stages", []):
            for field in ("name", "bottom", "evidence"):
                value = stage.get(field, "")
                if not _IDENT_RE.match(str(value)):
                    problems.append(
                        f"{slug}/{stage.get('name')}: {field}={value!r} is not an identifier"
                    )
            if not stage.get("norm"):
                problems.append(f"{slug}/{stage.get('name')}: no norm")
        for priority in spec.get("priorities", []):
            if not _IDENT_RE.match(str(priority.get("target", ""))):
                problems.append(f"{slug}: priority target is not an identifier")
    if problems:
        raise SystemExit("Schema unbrauchbar:\n  " + "\n  ".join(problems))


def _load_schema(path: str = SCHEMA_PATH) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    _validate(schema)
    return schema


def _camel(name: str) -> str:
    """`legislative_verfahren` -> `LegislativeVerfahren`."""
    return "".join(part[:1].upper() + part[1:] for part in name.split("_") if part)


def _string_literal(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _emit_priority(priority: Dict[str, Any]) -> List[str]:
    """Render one `default_scope` block (Catala priority, see AP1)."""
    target = priority["target"]
    lines = [f"        default_scope {target} {{"]
    base_label = priority["base_label"]
    lines.append(
        f"            base {_string_literal(base_label)} "
        f"when {priority['base_when']} ↦ {priority['base_value']};"
    )
    for exc in priority.get("exceptions", []):
        base_part = f" base {_string_literal(exc['base'])}" if exc.get("base") else ""
        lines.append(
            f"            exception {_string_literal(exc['label'])}{base_part} "
            f"when {exc['when']} ↦ {exc['value']};"
        )
    lines.append("        }")
    return lines


def _law_anchors(norms: List[str]) -> List[Tuple[str, str]]:
    """(ref, text) je Norm, in Schema-Reihenfolge, ohne Doppelungen.

    Ein Artikel, den der Korpus nicht fuehrt, wird nicht zitiert — ein erfundenes
    Zitat waere schlimmer als ein fehlendes. Die Zitate sind Auszuege und als
    solche gekennzeichnet (siehe corpus/statute_excerpt.py).
    """
    try:
        from corpus.statute_excerpt import excerpt
    except Exception:  # pragma: no cover - Korpus nicht verfuegbar
        return []
    out: List[Tuple[str, str]] = []
    seen = set()
    for norm in norms:
        if norm in seen:
            continue
        seen.add(norm)
        found = excerpt(norm)
        if found is not None:
            out.append(found)
    return out


def render_module(slug: str, spec: Dict[str, Any], version: str) -> str:
    """Render one module spec as LEX-℧ source. Deterministic."""
    name = _camel(slug)
    stages = spec["stages"]
    norms = spec.get("target_norms", [])

    lines: List[str] = [HEADER.format(slug=slug, version=version).rstrip(), ""]
    lines.append(f'℧ {name} @ "p2-stable/1.2" epoch 1 {{')
    lines.append("    strata {")
    lines.append("        lex: Lex frozen;")
    lines.append("        evidence: Evidence epistemic;")
    lines.append("        audit: FallacyVec append_only;")
    lines.append("        trace: State trace;")
    lines.append("    }")
    lines.append("")

    # Literate-Form: Gesetzestext-Auszug neben der Regel, wie bei Catala/CLEAN.
    # Nur Auszuege ([Auszug]) — der Volltext bleibt im Korpus, aufgeloest ueber
    # die Norm-ID. Ein Auszug, der sich als Volltext ausgibt, waere eine Luege.
    for ref, text in _law_anchors(norms):
        lines.append(f"    law {_string_literal(ref)} : {_string_literal(text)};")
    if norms:
        lines.append("")

    # Normanker als lesbare Liste; der Volltext bleibt im Korpus, hier steht nur
    # die Referenz. So ist im Trace nachvollziehbar, worauf sich die Stufe stuetzt.
    # Keine `stage`-Angabe: die synthetische Stufe traegt keine Voraussetzung aus
    # dem Schema und darf deshalb nicht als "Stufe 0" neben der ersten echten
    # Stufe stehen — das waere eine erfundene Stufe.
    lines.append("    ::normanker() : Bool ↦ {")
    lines.append(f"        // {spec.get('title', slug)}")
    lines.append("        ⊢ ℧.lex.dignity_inviolable else "
                 "⊥(GROUNDING_ANCHOR_INVALID, \"Art. 1 Abs. 1 GG verletzt\");")
    anchor_list = ", ".join(_string_literal(n) for n in norms)
    lines.append(f"        ℧.trace.norm_anchors ⇾ [{anchor_list}];")
    lines.append("        return true;")
    lines.append("    }")
    lines.append("")

    for stage in stages:
        stage_no = int(stage["stage"])
        lines.append(f"    ::{stage['name']}() : Bool stage {stage_no} ↦ {{")
        lines.append(f"        // {stage['ask']} ({stage['norm']})")
        lines.append(
            f"        ⊢ ℧.evidence.{stage['evidence']} else "
            f"⊥({stage['bottom']}, {_string_literal(stage['bottom_detail'])});"
        )
        lines.append(f"        ℧.trace.{stage['name']} ⇾ true;")
        lines.append("        return true;")
        lines.append("    }")
        lines.append("")

    for priority in spec.get("priorities", []):
        lines.append("    ::priorities() : Bool stage 90 ↦ {")
        lines.extend(_emit_priority(priority))
        lines.append(f"        ℧.trace.priority_{priority['target']} ⇾ {priority['target']};")
        lines.append("        return true;")
        lines.append("    }")
        lines.append("")

    pipeline_steps = ["normanker"] + [s["name"] for s in stages]
    if spec.get("priorities"):
        pipeline_steps.append("priorities")
    lines.append("    pipeline {")
    for index, step in enumerate(pipeline_steps):
        comma = "," if index < len(pipeline_steps) - 1 else ""
        lines.append(f"        {step}{comma}")
    lines.append("    }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def compile_all(schema_path: str = SCHEMA_PATH) -> Dict[str, Any]:
    """Render every module in the schema, write it, and return the manifest."""
    schema = _load_schema(schema_path)
    version = schema.get("version", "0.0.0")
    os.makedirs(OUT_DIR, exist_ok=True)

    entries: Dict[str, Any] = {}
    for slug in sorted(schema["modules"]):
        spec = schema["modules"][slug]
        source = render_module(slug, spec, version).encode("utf-8")
        filename = f"{slug}.p2law"
        target = os.path.join(OUT_DIR, filename)
        with open(target, "wb") as fh:
            fh.write(source)
        entries[slug] = {
            "path": f"lex/generated/{filename}",
            "sha256": hashlib.sha256(source).hexdigest(),
            "bytes": len(source),
            "stages": len(spec["stages"]),
            "target_norms": spec.get("target_norms", []),
            "priorities": len(spec.get("priorities", [])),
        }

    manifest = {
        "schema": os.path.basename(schema_path),
        "schema_sha256": hashlib.sha256(open(schema_path, "rb").read()).hexdigest(),
        "schema_version": version,
        "total_modules": len(entries),
        "total_stages": sum(e["stages"] for e in entries.values()),
        "total_target_norms": len({n for e in entries.values() for n in e["target_norms"]}),
        "modules": entries,
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return manifest


def main() -> None:
    manifest = compile_all()
    print(json.dumps(
        {
            "modules": manifest["total_modules"],
            "stages": manifest["total_stages"],
            "target_norms": manifest["total_target_norms"],
            "schema_sha256": manifest["schema_sha256"][:12],
        },
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
