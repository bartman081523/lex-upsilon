"""
AWS Cedar policy language parser & `forbid-overrides-permit` evaluator.

Parses `@id("...")` annotations, `permit(...)` / `forbid(...)` principal/action/resource
constraints (`==`, `is`, `in [...]`), and `when { ... }` / `unless { ... }` conditions.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from dsl_adapters.ir import DslDeclaration, DslDocument, DslParseError, DslRule


def _strip_cedar_comments(source: str) -> str:
    out_lines: List[str] = []
    for line in source.splitlines():
        in_str = False
        cut = len(line)
        i = 0
        while i < len(line) - 1:
            ch = line[i]
            if ch == '"' and (i == 0 or line[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str and line[i : i + 2] == "//":
                cut = i
                break
            i += 1
        out_lines.append(line[:cut])
    return "\n".join(out_lines)


def _split_statements(clean: str) -> List[str]:
    stmts: List[str] = []
    buf: List[str] = []
    in_str = False
    for idx, ch in enumerate(clean):
        if ch == '"' and (idx == 0 or clean[idx - 1] != "\\"):
            in_str = not in_str
        if ch == ";" and not in_str:
            s = "".join(buf).strip()
            if s:
                stmts.append(s)
            buf.clear()
        else:
            buf.append(ch)
    leftover = "".join(buf).strip()
    if leftover:
        raise DslParseError(f"Unterminated Cedar policy statement near: {leftover[:60]!r}")
    return stmts


def parse_cedar(source: str, title: str = "CedarPolicyBundle") -> DslDocument:
    """Parse one or more Cedar statements into a normalized DslDocument."""
    clean = _strip_cedar_comments(source)
    stmts = _split_statements(clean)
    if not stmts:
        raise DslParseError("No Cedar statements found.")

    rules: List[DslRule] = []
    declarations: List[DslDeclaration] = []

    for idx, stmt in enumerate(stmts, start=1):
        annotations: Dict[str, str] = {}
        rest = stmt.strip()
        while rest.startswith("@"):
            m_ann = re.match(r'^@([A-Za-z_][A-Za-z0-9_]*)\(\s*"([^"]*)"\s*\)\s*', rest)
            if not m_ann:
                raise DslParseError(f"Malformed Cedar annotation near: {rest[:50]!r}")
            annotations[m_ann.group(1)] = m_ann.group(2)
            rest = rest[m_ann.end():].strip()

        m_head = re.match(r"^(permit|forbid)\s*\(", rest)
        if not m_head:
            raise DslParseError(f"Expected 'permit' or 'forbid' near: {rest[:50]!r}")
        effect = m_head.group(1)

        # Match balanced parentheses for (principal, action, resource)
        open_pos = m_head.end() - 1
        depth = 0
        close_pos = -1
        in_str = False
        for j in range(open_pos, len(rest)):
            c = rest[j]
            if c == '"' and (j == 0 or rest[j - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        close_pos = j
                        break
        if close_pos == -1:
            raise DslParseError(f"Unclosed scope parentheses in Cedar rule {idx}")

        scope_text = rest[open_pos + 1 : close_pos].strip()
        tail = rest[close_pos + 1 :].strip()

        guards: List[str] = []
        while tail:
            m_guard = re.match(r"^(when|unless)\s*\{", tail)
            if not m_guard:
                raise DslParseError(f"Unexpected trailing Cedar syntax: {tail[:40]!r}")
            g_kind = m_guard.group(1)
            g_open = m_guard.end() - 1
            g_depth = 0
            g_close = -1
            in_str = False
            for j in range(g_open, len(tail)):
                c = tail[j]
                if c == '"' and (j == 0 or tail[j - 1] != "\\"):
                    in_str = not in_str
                elif not in_str:
                    if c == "{":
                        g_depth += 1
                    elif c == "}":
                        g_depth -= 1
                        if g_depth == 0:
                            g_close = j
                            break
            if g_close == -1:
                raise DslParseError(f"Unclosed Cedar {g_kind} block.")
            expr = tail[g_open + 1 : g_close].strip()
            guards.append(expr if g_kind == "when" else f"not ({expr})")
            tail = tail[g_close + 1 :].strip()

        policy_id = annotations.get("id", f"policy_{idx}")
        declarations.append(DslDeclaration(name=policy_id, kind="cedar_scope", fields=[{"scope": scope_text}]))
        rules.append(
            DslRule(
                rule_id=policy_id,
                kind=effect,
                scope_or_pkg=title,
                target=scope_text,
                condition=" && ".join(guards) if guards else "true",
                body=f"{effect}({scope_text})",
                label=policy_id,
            )
        )

    return DslDocument(
        dsl="cedar",
        title=title,
        package_or_module=title,
        declarations=declarations,
        rules=rules,
    )


def _extract_cedar_entity(tok: str) -> Tuple[str, str]:
    """Extract `(entity_type, entity_id)` from `Ns::Type::\"id\"` or plain `\"id\"`."""
    t = tok.strip()
    m = re.match(r'^([A-Za-z0-9_:]+)::"([^"]*)"$', t)
    if m:
        return m.group(1), m.group(2)
    return "", t.strip('"')


def _match_cedar_clause(clause: str, request: Dict[str, Any]) -> bool:
    """Match principal / action / resource scope constraints."""
    for part in [p.strip() for p in clause.split(",") if p.strip()]:
        if part in ("principal", "action", "resource"):
            continue
        m_is = re.match(r"^(principal|action|resource)\s+is\s+([A-Za-z0-9_:]+)$", part)
        if m_is:
            slot, expected_type = m_is.group(1), m_is.group(2)
            actual = request.get(slot, {})
            if isinstance(actual, dict):
                if actual.get("type") != expected_type:
                    return False
            elif actual != expected_type:
                return False
            continue
        m_eq = re.match(r"^(principal|action|resource)\s*==\s*(.+)$", part)
        if m_eq:
            slot, expected_val = m_eq.group(1), m_eq.group(2).strip()
            exp_type, exp_id = _extract_cedar_entity(expected_val)
            actual = request.get(slot, {})
            if isinstance(actual, dict):
                actual_id = str(actual.get("id", ""))
                actual_type = str(actual.get("type", ""))
                if exp_type and actual_type and actual_type != exp_type and actual_id != expected_val.strip('"'):
                    return False
                if actual_id != exp_id and actual_id != expected_val.strip('"'):
                    return False
            else:
                if str(actual) != exp_id and str(actual) != expected_val.strip('"'):
                    return False
            continue
        m_in = re.match(r"^(principal|action|resource)\s+in\s+\[(.+)\]$", part)
        if m_in:
            slot = m_in.group(1)
            raw_choices = [c.strip() for c in m_in.group(2).split(",")]
            choice_ids = {_extract_cedar_entity(c)[1] for c in raw_choices} | {c.strip('"') for c in raw_choices}
            actual = request.get(slot, {})
            actual_id = actual.get("id", actual) if isinstance(actual, dict) else actual
            if str(actual_id) not in choice_ids:
                return False
            continue
    return True


def _eval_cedar_guard(cond: str, request: Dict[str, Any]) -> bool:
    if cond == "true":
        return True
    clauses = [c.strip() for c in cond.split("&&") if c.strip()]
    for c in clauses:
        negate = False
        if c.startswith("not (") and c.endswith(")"):
            negate = True
            c = c[5:-1].strip()

        matched = False
        for op in ("==", "!="):
            if op in c:
                lhs, rhs = [x.strip() for x in c.split(op, 1)]
                def _lookup(tok: str) -> Any:
                    if tok in ("true", "false"):
                        return tok == "true"
                    if tok.startswith('"') and tok.endswith('"'):
                        return tok[1:-1]
                    parts = tok.split(".")
                    cur: Any = request
                    for p in parts:
                        if isinstance(cur, dict) and p in cur:
                            cur = cur[p]
                        else:
                            return None
                    if isinstance(cur, dict) and "id" in cur:
                        return cur["id"]
                    return cur
                lv, rv = _lookup(lhs), _lookup(rhs)
                matched = (lv == rv) if op == "==" else (lv != rv)
                break
        if negate:
            matched = not matched
        if not matched:
            return False
    return True


def evaluate_cedar_policies(doc: DslDocument, request: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate Cedar `forbid-overrides-permit` authorization decision."""
    forbids: List[str] = []
    permits: List[str] = []

    for rule in doc.rules:
        if _match_cedar_clause(rule.target, request) and _eval_cedar_guard(rule.condition, request):
            if rule.kind == "forbid":
                forbids.append(rule.rule_id)
            elif rule.kind == "permit":
                permits.append(rule.rule_id)

    decision = "ALLOW" if (permits and not forbids) else "DENY"
    return {
        "decision": decision,
        "matched_permits": permits,
        "matched_forbids": forbids,
        "forbid_override_triggered": bool(permits and forbids),
    }
