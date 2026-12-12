"""
Bilingual Catala (.catala_en / .catala_fr) literate-programming parser & default-logic evaluator.

Parses markdown headings/articles, Include/Module directives, ```catala / ```catala-metadata
fences, scope/structure/enumeration declarations, and prioritized default-logic definitions
(`label`, `exception`, `under condition`, `consequence equals`).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from dsl_adapters.catala_expr import (
    CatalaEvaluationError,
    ScopeResolver,
    evaluate_expression,
)
from dsl_adapters.ir import DslDeclaration, DslDocument, DslParseError, DslRule


_DIRECTIVE_RE = re.compile(
    r"^>\s*(Include|Inclusion|Module|Usage de)\s*:?\s*(.+?)\s*$"
)
_DECL_START_RE = re.compile(
    r"^(declaration|déclaration)\s+"
    r"(enumeration|énumération|structure|scope|champ d'application)\s+"
    r"([A-Za-z_][A-Za-z0-9_]*)\s*:\s*$"
)
_SCOPE_START_RE = re.compile(
    r"^(scope|champ d'application)\s+([A-Za-z_][A-Za-z0-9_]*)(.*?)[:：]\s*$"
)


def _strip_catala_comment(line: str) -> str:
    in_str = False
    for idx, ch in enumerate(line):
        if ch == '"' and (idx == 0 or line[idx - 1] != "\\"):
            in_str = not in_str
        elif ch == "#" and not in_str:
            return line[:idx]
    return line


def _extract_fences(source: str) -> Tuple[List[Dict[str, str]], List[str], List[Dict[str, Any]]]:
    """Split literate Catala source into code blocks, directives, and markdown article headings."""
    blocks: List[Dict[str, str]] = []
    directives: List[str] = []
    articles: List[Dict[str, Any]] = []

    in_fence = False
    fence_lang = ""
    fence_lines: List[str] = []
    current_heading = ""
    current_level = 0
    prose_buf: List[str] = []

    def _flush_prose() -> None:
        text = "\n".join(prose_buf).strip()
        if current_heading or text:
            if current_heading:
                articles.append({"level": current_level, "heading": current_heading, "prose": text})
        prose_buf.clear()

    for line in source.splitlines():
        stripped = line.strip()
        if not in_fence and stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            if lang in ("catala", "catala-metadata"):
                in_fence = True
                fence_lang = lang
                fence_lines = []
                continue
            elif lang == "catala-test-cli":
                in_fence = True
                fence_lang = lang
                fence_lines = []
                continue
        elif in_fence and stripped == "```":
            if fence_lang in ("catala", "catala-metadata"):
                blocks.append({"lang": fence_lang, "code": "\n".join(fence_lines)})
            in_fence = False
            fence_lang = ""
            fence_lines = []
            continue

        if in_fence:
            fence_lines.append(line)
            continue

        m_dir = _DIRECTIVE_RE.match(stripped)
        if m_dir:
            directives.append(f"{m_dir.group(1)}:{m_dir.group(2).strip()}")
            continue

        if stripped.startswith("#"):
            _flush_prose()
            current_level = len(stripped) - len(stripped.lstrip("#"))
            current_heading = stripped.lstrip("#").strip()
        elif stripped:
            prose_buf.append(stripped)

    if in_fence:
        raise DslParseError("Unterminated ```catala code fence.")
    _flush_prose()
    return blocks, directives, articles


def parse_catala(source: str, title: str = "CatalaDocument") -> DslDocument:
    """Parse a literate Catala (.catala_en or .catala_fr) file into a DslDocument."""
    blocks, directives, articles = _extract_fences(source)
    if not blocks and not directives:
        raise DslParseError("No ```catala / ```catala-metadata blocks or > Module directives found.")

    module_name = title
    includes: List[str] = []
    for d in directives:
        kind, val = d.split(":", 1)
        if kind in ("Module",):
            module_name = val
        elif kind in ("Include", "Inclusion", "Usage de"):
            includes.append(val)

    declarations: List[DslDeclaration] = []
    rules: List[DslRule] = []
    rule_idx = 0

    for blk in blocks:
        lines = blk["code"].splitlines()
        i = 0
        current_scope: Optional[str] = None
        scope_cond: str = ""
        pending_label: str = ""
        pending_exc: str = ""

        while i < len(lines):
            raw = lines[i]
            clean = _strip_catala_comment(raw).rstrip()
            stripped = clean.strip()
            if not stripped:
                i += 1
                continue

            m_decl = _DECL_START_RE.match(stripped)
            if m_decl:
                d_kind_raw = m_decl.group(2)
                d_name = m_decl.group(3)
                d_kind = (
                    "enumeration"
                    if "enum" in d_kind_raw or "énum" in d_kind_raw
                    else ("scope" if d_kind_raw in ("scope", "champ d'application") else "structure")
                )
                fields: List[Dict[str, Any]] = []
                i += 1
                while i < len(lines):
                    sub = _strip_catala_comment(lines[i]).rstrip()
                    if not sub.strip():
                        i += 1
                        continue
                    if not sub.startswith((" ", "\t")):
                        break
                    s_sub = sub.strip()
                    if s_sub.startswith("--"):
                        fields.append({"variant": s_sub[2:].strip()})
                    else:
                        fields.append({"member": s_sub})
                    i += 1
                declarations.append(DslDeclaration(name=d_name, kind=d_kind, fields=fields))
                continue

            m_scope = _SCOPE_START_RE.match(stripped)
            if m_scope:
                current_scope = m_scope.group(2)
                extra = m_scope.group(3).strip()
                scope_cond = re.sub(r"^(under condition|sous condition)\s+", "", extra).strip()
                i += 1
                continue

            # Inside a scope header or multiline scope header `scope Foo\nunder condition bar:`
            if stripped.startswith(("scope ", "champ d'application ")) and i + 1 < len(lines):
                nxt = _strip_catala_comment(lines[i + 1]).strip()
                if nxt.startswith(("under condition", "sous condition")) and nxt.endswith(":"):
                    current_scope = stripped.split()[1]
                    scope_cond = re.sub(r"^(under condition|sous condition)\s+", "", nxt[:-1]).strip()
                    i += 2
                    continue

            if stripped.startswith(("label ", "étiquette ")):
                pending_label = stripped.split(None, 1)[1].strip()
                i += 1
                continue

            if stripped.startswith("exception "):
                pending_exc = stripped.split(None, 1)[1].strip()
                i += 1
                continue

            m_rule = re.match(
                r"^(definition|définition|rule|règle|assertion)\s+([A-Za-z0-9_.\s]+?)"
                r"(?:\s+(equals|égal à|under condition|sous condition|consequence|conséquence).*)?$",
                stripped,
            )
            if m_rule and current_scope:
                r_kind = "rule" if m_rule.group(1) in ("rule", "règle") else "definition"
                if m_rule.group(1) == "assertion":
                    r_kind = "assert"
                target = m_rule.group(2).strip()
                clause_lines = [stripped]
                j = i + 1
                while j < len(lines):
                    nxt_raw = _strip_catala_comment(lines[j]).rstrip()
                    nxt_s = nxt_raw.strip()
                    if not nxt_s:
                        j += 1
                        continue
                    if not nxt_raw.startswith((" ", "\t")):
                        break
                    # Stop if next sibling rule starts at indent level 2 inside scope
                    if re.match(
                        r"^\s{1,2}(definition|définition|rule|règle|label|étiquette|exception|assertion)\b",
                        nxt_raw,
                    ):
                        break
                    clause_lines.append(nxt_s)
                    j += 1

                full_clause = " ".join(clause_lines)
                cond_parts: List[str] = []
                if scope_cond:
                    cond_parts.append(scope_cond)
                m_cond = re.search(
                    r"\b(?:under condition|sous condition)\s+(.+?)(?=\s+(?:consequence|conséquence|equals|égal à)\b|$)",
                    full_clause,
                )
                if m_cond:
                    cond_parts.append(m_cond.group(1).strip())

                body = ""
                m_eq = re.search(r"\b(?:equals|égal à)\s+(.+)$", full_clause)
                if m_eq:
                    body = m_eq.group(1).strip()
                elif re.search(r"\b(?:consequence\s+fulfilled|conséquence\s+remplie?)\b", full_clause):
                    body = "true"
                elif re.search(r"\b(?:consequence\s+not\s+fulfilled|conséquence\s+non\s+remplie?)\b", full_clause):
                    body = "false"
                elif r_kind == "assert":
                    body = stripped[len("assertion"):].strip()

                rule_idx += 1
                rules.append(
                    DslRule(
                        rule_id=f"{current_scope}_{target}_{rule_idx}",
                        kind=r_kind,
                        scope_or_pkg=current_scope,
                        target=target,
                        condition=" and ".join(cond_parts) if cond_parts else "true",
                        body=body,
                        label=pending_label,
                        exception_of=pending_exc,
                        defeasible=bool(pending_label or pending_exc),
                    )
                )
                pending_label = ""
                pending_exc = ""
                i = j
                continue

            i += 1

    return DslDocument(
        dsl="catala",
        title=title,
        package_or_module=module_name,
        includes=includes,
        declarations=declarations,
        rules=rules,
        articles=articles,
        metadata={"code_blocks": len(blocks)},
    )


def _eval_simple_cond(expr: str, env: Dict[str, Any]) -> bool:
    """Safely evaluate boolean Catala conditions without arbitrary code execution."""
    text = expr.strip()
    if text in ("true", "fulfilled", "vrai", "rempli"):
        return True
    if text in ("false", "faux"):
        return False

    env = dict(env)
    env.setdefault("_variant", lambda base, want: True)

    py_expr = text
    # Convert single-`=` Catala equality checks to Python `==` without touching <=, >=, !=, ==
    py_expr = re.sub(r"(?<![<>!=])=(?!=)", "==", py_expr)
    py_expr = re.sub(r"\btrue\b", "True", py_expr)
    py_expr = re.sub(r"\bfalse\b", "False", py_expr)
    py_expr = py_expr.replace("%", " * 0.01")
    py_expr = py_expr.replace("$", "")
    # Catala written-out operators: `not x`, `x and y`, `x or y`, decimal commas inside numbers
    py_expr = re.sub(r"\bnot\b", "not", py_expr)
    # German/French thousands separators first: `1.500,00` -> `1500,00`
    py_expr = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", py_expr)
    py_expr = re.sub(r"(?<=\d),(?=\d)", ".", py_expr)
    py_expr = re.sub(r"\bcontains\s*\(\s*([^,]+),\s*([^)]+)\)", r"(\2 in \1)", py_expr)
    # Variant test: `<expr> sous forme Type.Variant` / `<expr> with pattern Type.Variant`
    # becomes an equality against the variant name. Catala enum values are modelled as
    # plain strings, so `x sous forme T.A` holds iff x == "A".
    py_expr = re.sub(
        r"(?P<expr>[A-Za-z_][A-Za-z0-9_.\u00C0-\u024F]*(?:\([^()]*\))?)"
        r"\s+(?:sous\s+forme|with\s+pattern)\s+"
        r"(?P<type>[A-Za-z_\u00C0-\u024F][A-Za-z0-9_.\u00C0-\u024F]*)\s*\.\s*"
        r"(?P<variant>[A-Za-z_\u00C0-\u024F][A-Za-z0-9_\u00C0-\u024F]*)",
        r"(_variant(\g<expr>, '\g<variant>'))",
        py_expr,
    )
    # Map dotted lookups `a.b` or flat keys into env via helper
    import ast as _ast

    tree = _ast.parse(py_expr, mode="eval")
    allowed = (
        _ast.Expression, _ast.BoolOp, _ast.And, _ast.Or, _ast.UnaryOp, _ast.Not,
        _ast.Compare, _ast.Eq, _ast.NotEq, _ast.Lt, _ast.LtE, _ast.Gt, _ast.GtE,
        _ast.In, _ast.NotIn, _ast.List, _ast.Tuple, _ast.ListComp, _ast.comprehension,
        _ast.BinOp, _ast.Add, _ast.Sub, _ast.Mult, _ast.Div, _ast.Mod, _ast.USub,
        _ast.Name, _ast.Load, _ast.Attribute, _ast.Constant, _ast.Call,
    )
    for node in _ast.walk(tree):
        if not isinstance(node, allowed):
            raise DslParseError(f"Unsupported Catala condition AST node: {type(node).__name__}")

    def _eval_node(node: _ast.AST) -> Any:
        if isinstance(node, _ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, _ast.Constant):
            return node.value
        if isinstance(node, _ast.Name):
            if node.id == "_variant":
                return env.get("_variant")
            return env.get(node.id, False)
        if isinstance(node, _ast.Attribute):
            base = _eval_node(node.value)
            if node.attr == "length":
                return len(base) if base is not None else 0
            if isinstance(base, dict):
                return base.get(node.attr, False)
            return getattr(base, node.attr, False)
        if isinstance(node, _ast.UnaryOp) and isinstance(node.op, _ast.Not):
            return not bool(_eval_node(node.operand))
        if isinstance(node, _ast.UnaryOp) and isinstance(node.op, _ast.USub):
            return -_eval_node(node.operand)
        if isinstance(node, _ast.List):
            return [_eval_node(x) for x in node.elts]
        if isinstance(node, _ast.Tuple):
            return tuple(_eval_node(x) for x in node.elts)
        if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Name) and node.func.id == "_variant":
            base = _eval_node(node.args[0])
            want = _eval_node(node.args[1])
            if isinstance(base, dict):
                base = base.get("value", base)
            # Compare only the variant name, so `T.A` matches the value `A`.
            return str(base).rsplit(".", 1)[-1] == str(want).rsplit(".", 1)[-1]
        if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute):
            target = _eval_node(node.func.value)
            arg = _eval_node(node.args[0]) if node.args else None
            if node.func.attr in ("contains", "includes"):
                return arg in (target or [])
            if node.func.attr == "get":
                default = _eval_node(node.args[1]) if len(node.args) > 1 else False
                return target.get(arg, default) if isinstance(target, dict) else default
        if isinstance(node, _ast.BoolOp):
            vals = [_eval_node(v) for v in node.values]
            return all(bool(x) for x in vals) if isinstance(node.op, _ast.And) else any(bool(x) for x in vals)
        if isinstance(node, _ast.Compare):
            left = _eval_node(node.left)
            for op, right_node in zip(node.ops, node.comparators):
                right = _eval_node(right_node)
                ok = (
                    (left == right) if isinstance(op, _ast.Eq) else
                    (left != right) if isinstance(op, _ast.NotEq) else
                    (left in right) if isinstance(op, _ast.In) else
                    (left not in right) if isinstance(op, _ast.NotIn) else
                    (left < right) if isinstance(op, _ast.Lt) else
                    (left <= right) if isinstance(op, _ast.LtE) else
                    (left > right) if isinstance(op, _ast.Gt) else
                    (left >= right)
                )
                if not ok:
                    return False
                left = right
            return True
        if isinstance(node, _ast.BinOp):
            l_val = _eval_node(node.left)
            r_val = _eval_node(node.right)
            if isinstance(node.op, _ast.Add):
                return l_val + r_val
            if isinstance(node.op, _ast.Sub):
                return l_val - r_val
            if isinstance(node.op, _ast.Mult):
                return l_val * r_val
            return l_val / r_val
        raise DslParseError(f"Unhandled AST node: {type(node).__name__}")

    return bool(_eval_node(tree))


def evaluate_catala_default_logic(
    doc: DslDocument,
    scope: str,
    target: str,
    env: Dict[str, Any],
    scope_resolver: Optional["ScopeResolver"] = None,
    resolve_nested_scopes: bool = True,
    _depth: int = 0,
) -> Dict[str, Any]:
    """
    Evaluate prioritized Catala default logic for a scope/target variable.

    Detects:
      - Single active winner after exception overriding base labeled rules.
      - `CATALA_DEFAULT_CONFLICT`: two unprioritized definitions fire simultaneously.
      - `CATALA_NO_APPLICABLE_DEFAULT`: zero definitions match current facts.
      - `CATALA_UNEVALUATED_EXPRESSION`: the winning body is a real expression the
        evaluator cannot type (unknown function, cycle). The raw source is returned
        under `expression`, never silently as `value`.

    When `resolve_nested_scopes` is set, `(Base with x = a).y` is resolved by
    recursively evaluating scope `Base` with the supplied bindings, so a scope call
    is a computation and not an opaque string.
    """
    if _depth > 16:
        return {
            "status": "CATALA_UNEVALUATED_EXPRESSION",
            "value": None,
            "expression": "",
            "reason": "scope call recursion depth exceeded",
        }

    if scope_resolver is None and resolve_nested_scopes:
        def scope_resolver(nested_scope: str, bindings: Dict[str, Any], output: str) -> Any:  # type: ignore[misc]
            res = evaluate_catala_default_logic(
                doc,
                nested_scope,
                output,
                bindings,
                scope_resolver=None,
                resolve_nested_scopes=True,
                _depth=_depth + 1,
            )
            if res["status"] != "OK":
                raise CatalaEvaluationError(
                    f"scope call {nested_scope}.{output} did not resolve: {res['status']}"
                )
            return res["value"]

    candidates = [
        r for r in doc.rules
        if r.scope_or_pkg == scope and r.target == target
    ]
    active: List[DslRule] = []
    for r in candidates:
        if _eval_simple_cond(r.condition, env):
            active.append(r)

    if not active:
        return {"status": "CATALA_NO_APPLICABLE_DEFAULT", "value": None, "active_rules": []}

    overridden_labels = {r.exception_of for r in active if r.exception_of}
    survivors = [r for r in active if not r.label or r.label not in overridden_labels]

    if len(survivors) == 1:
        win = survivors[0]
        raw = win.body
        try:
            val: Any = evaluate_expression(raw, env, scope_resolver)
        except CatalaEvaluationError as exc:
            # A body that is not evaluable is a gap, not a value. Saying "OK" with the
            # source text as the result would let a caller print `match s with ...`
            # where a legal amount belongs.
            return {
                "status": "CATALA_UNEVALUATED_EXPRESSION",
                "value": None,
                "expression": raw,
                "reason": str(exc),
                "winner_rule": win.rule_id,
                "overridden_labels": sorted(overridden_labels),
            }
        return {
            "status": "OK",
            "value": val,
            "winner_rule": win.rule_id,
            "overridden_labels": sorted(overridden_labels),
        }

    return {
        "status": "CATALA_DEFAULT_CONFLICT",
        "value": None,
        "conflicting_rules": [r.rule_id for r in survivors],
        "bodies": [r.body for r in survivors],
    }
