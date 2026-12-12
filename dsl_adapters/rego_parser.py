"""
OPA Rego (v0/v1) parser & deterministic evaluator for EU AI Act / AI Governance bundles.

Supports:
  - `# RequiredMetrics:` / `# RequiredParams:` header metadata
  - `package ...`, `import ...`, `default <name> := <val>`
  - `allow if { ... }`, `deny contains msg if { ... }`, scalar/helper rules `name := val` / `name if { ... }`
  - Deterministic evaluation against an `input` JSON document.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Tuple

from dsl_adapters.ir import DslDeclaration, DslDocument, DslParseError, DslRule


def _strip_rego_comment(line: str) -> str:
    in_str = False
    for idx, ch in enumerate(line):
        if ch == '"' and (idx == 0 or line[idx - 1] != "\\"):
            in_str = not in_str
        elif ch == "#" and not in_str:
            return line[:idx]
    return line


def _extract_braced_blocks(lines: List[str]) -> List[Tuple[str, List[str]]]:
    """Extract top-level `header { ... }` blocks and standalone assignments."""
    blocks: List[Tuple[str, List[str]]] = []
    i = 0
    while i < len(lines):
        clean = _strip_rego_comment(lines[i]).strip()
        if not clean:
            i += 1
            continue
        if "{" in clean:
            depth = clean.count("{") - clean.count("}")
            header = clean
            body_lines = []
            if depth == 0:
                # Single-line block or inline dict/object literal assignment
                blocks.append((header, []))
                i += 1
                continue
            i += 1
            while i < len(lines) and depth > 0:
                sub = _strip_rego_comment(lines[i]).rstrip()
                depth += sub.count("{") - sub.count("}")
                if depth > 0 and sub.strip():
                    body_lines.append(sub.strip())
                elif depth == 0:
                    before_close = sub.rsplit("}", 1)[0].strip()
                    if before_close:
                        body_lines.append(before_close)
                i += 1
            blocks.append((header, body_lines))
            continue

        # Multi-line bracket literal `[ ... ]` or single-line statement
        if "[" in clean and clean.count("[") > clean.count("]"):
            buf = [clean]
            depth = clean.count("[") - clean.count("]")
            i += 1
            while i < len(lines) and depth > 0:
                sub = _strip_rego_comment(lines[i]).strip()
                depth += sub.count("[") - sub.count("]")
                buf.append(sub)
                i += 1
            blocks.append((" ".join(buf), []))
            continue

        blocks.append((clean, []))
        i += 1
    return blocks


def parse_rego(source: str, title: str = "RegoPolicy") -> DslDocument:
    """Parse an OPA Rego policy file into a normalized DslDocument."""
    lines = source.splitlines()
    pkg = title
    imports: List[str] = []
    required_metrics: List[str] = []
    required_params: List[str] = []
    section = ""
    for line in lines:
        s = line.strip()
        if s.startswith("# RequiredMetrics:"):
            section = "metrics"
        elif s.startswith("# RequiredParams:"):
            section = "params"
        elif s.startswith("#   -") and section == "metrics":
            required_metrics.append(s[5:].strip())
        elif s.startswith("#   -") and section == "params":
            required_params.append(s[5:].strip())
        elif not s.startswith("#"):
            section = ""

    declarations: List[DslDeclaration] = []
    rules: List[DslRule] = []
    defaults: Dict[str, str] = {}

    rule_counter = 0
    for header, body_lines in _extract_braced_blocks(lines):
        if header.startswith("package "):
            pkg = header[len("package "):].strip()
            continue
        if header.startswith("import "):
            imports.append(header[len("import "):].strip())
            continue
        if header.startswith("default "):
            rest = header[len("default "):].strip()
            name, _, val = rest.partition(":=")
            if not _:
                name, _, val = rest.partition("=")
            defaults[name.strip()] = val.strip()
            declarations.append(DslDeclaration(name=name.strip(), kind="default", raw=header))
            continue

        # Metadata / required_fields assignment (`foo := { ... }` or `foo := ...`)
        m_assign = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:=\s*(.+)$", header)
        if m_assign and not m_assign.group(2).strip().endswith("if"):
            declarations.append(
                DslDeclaration(
                    name=m_assign.group(1),
                    kind="binding",
                    fields=[{"value": m_assign.group(2).strip()}],
                    raw=header,
                )
            )
            continue

        # Rule block: `deny contains msg if { ... }`, `deny[msg] { ... }`, `allow if { ... }`, `helper if { ... }`
        rule_counter += 1
        head_clean = re.sub(r"\s*\{$", "", header).strip()
        if head_clean.endswith(" if"):
            head_clean = head_clean[:-3].strip()

        r_kind = "rule"
        target = head_clean
        msg_var = ""
        if head_clean.startswith("deny contains "):
            r_kind = "deny"
            msg_var = head_clean[len("deny contains "):].strip()
            target = "deny"
        elif re.match(r"^deny\[(.+)\]$", head_clean):
            r_kind = "deny"
            msg_var = head_clean[5:-1].strip()
            target = "deny"
        elif head_clean.startswith("warn contains "):
            r_kind = "warn"
            msg_var = head_clean[len("warn contains "):].strip()
            target = "warn"
        elif head_clean == "allow" or head_clean.startswith("allow "):
            r_kind = "allow"
            target = "allow"
        elif ":=" in head_clean:
            target = head_clean.split(":=", 1)[0].strip()

        rules.append(
            DslRule(
                rule_id=f"{pkg}.{target}_{rule_counter}",
                kind=r_kind,
                scope_or_pkg=pkg,
                target=target,
                condition=" && ".join(body_lines) if body_lines else "true",
                body=msg_var or head_clean,
                label=head_clean,
            )
        )

    if pkg == title and not rules and not declarations:
        raise DslParseError("Empty or invalid Rego source: missing package and rules.")

    return DslDocument(
        dsl="rego",
        title=title,
        package_or_module=pkg,
        includes=imports,
        declarations=declarations,
        rules=rules,
        metadata={
            "required_metrics": required_metrics,
            "required_params": required_params,
            "defaults": defaults,
        },
    )


def _resolve_dotted(path: str, ctx: Dict[str, Any]) -> Any:
    """Resolve `input.a.b` or `a.b` safely; returns None if missing."""
    parts = path.split(".")
    cur: Any = ctx
    for p in parts:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return None
    return cur


def _parse_literal_or_ref(token: str, ctx: Dict[str, Any]) -> Any:
    t = token.strip()
    if t.startswith('"') and t.endswith('"'):
        return t[1:-1]
    if t == "true":
        return True
    if t == "false":
        return False
    if t == "null":
        return None
    if re.fullmatch(r"-?\d+(\.\d+)?", t):
        return float(t) if "." in t else int(t)
    if t.startswith("[") and t.endswith("]"):
        try:
            return json.loads(t)
        except json.JSONDecodeError:
            inner = [x.strip().strip('"') for x in t[1:-1].split(",") if x.strip()]
            return inner
    return _resolve_dotted(t, ctx)


def _eval_rego_stmt(stmt: str, ctx: Dict[str, Any], bindings: Dict[str, Any]) -> bool:
    s = stmt.strip()
    if not s or s == "true":
        return True

    # Assignment `msg := "..."` or `x := expr`
    if ":=" in s:
        lhs, rhs = [p.strip() for p in s.split(":=", 1)]
        val = _parse_literal_or_ref(rhs, {**ctx, **bindings})
        bindings[lhs] = val
        return True

    if s.startswith("not "):
        sub = s[4:].strip()
        if any(op in sub for op in ("==", "!=", ">=", "<=", ">", "<")):
            return not _eval_rego_stmt(sub, ctx, bindings)
        val = _resolve_dotted(sub, {**ctx, **bindings})
        return not bool(val)

    for op_sym, fn in (
        ("==", lambda a, b: a == b),
        ("!=", lambda a, b: a != b),
        (">=", lambda a, b: a is not None and b is not None and a >= b),
        ("<=", lambda a, b: a is not None and b is not None and a <= b),
        (">", lambda a, b: a is not None and b is not None and a > b),
        ("<", lambda a, b: a is not None and b is not None and a < b),
    ):
        if op_sym in s:
            lhs, rhs = [p.strip() for p in s.split(op_sym, 1)]
            env = {**ctx, **bindings}
            return bool(fn(_parse_literal_or_ref(lhs, env), _parse_literal_or_ref(rhs, env)))

    if " in " in s:
        lhs, rhs = [p.strip() for p in s.split(" in ", 1)]
        env = {**ctx, **bindings}
        lval = _parse_literal_or_ref(lhs, env)
        rval = _parse_literal_or_ref(rhs, env)
        return isinstance(rval, (list, tuple, set, dict)) and lval in rval

    return bool(_resolve_dotted(s, {**ctx, **bindings}))


def evaluate_rego_policy(doc: DslDocument, input_data: Dict[str, Any], external_data: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """
    Evaluate parsed Rego `deny`, `allow`, and boolean helper rules against `input_data`.
    Returns structured violations (`deny`), warnings (`warn`), and effective `allow` verdict.
    """
    ctx: Dict[str, Any] = {"input": input_data}
    if external_data:
        ctx.update(external_data)
    for k, v in doc.metadata.get("defaults", {}).items():
        if v == "true":
            ctx[k] = True
        elif v == "false":
            ctx[k] = False
        elif re.fullmatch(r"-?\d+(\.\d+)?", str(v)):
            ctx[k] = float(v) if "." in str(v) else int(v)

    # First pass for helper rules so `allow` / `deny` can reference derived flags
    for _ in range(2):
        for rule in doc.rules:
            if rule.kind in ("rule",) and rule.target not in ("allow", "deny", "warn"):
                bindings: Dict[str, Any] = {}
                ok = all(
                    _eval_rego_stmt(stmt, ctx, bindings)
                    for stmt in rule.condition.split(" && ")
                )
                if ok:
                    ctx[rule.target] = bindings.get(rule.target, True)

    denies: List[str] = []
    warns: List[str] = []
    allows: List[bool] = []

    for rule in doc.rules:
        stmts = [x.strip() for x in rule.condition.split(" && ") if x.strip()]
        bindings = {}
        matched = all(_eval_rego_stmt(stmt, ctx, bindings) for stmt in stmts)
        if not matched:
            continue
        if rule.kind == "deny":
            msg = str(bindings.get(rule.body, rule.rule_id))
            denies.append(msg)
        elif rule.kind == "warn":
            warns.append(str(bindings.get(rule.body, rule.rule_id)))
        elif rule.kind == "allow":
            allows.append(True)

    has_allow_rules = any(r.kind == "allow" for r in doc.rules)
    effective_allow = (bool(allows) if has_allow_rules else True) and len(denies) == 0

    return {
        "package": doc.package_or_module,
        "allow": effective_allow,
        "deny": denies,
        "warn": warns,
    }
