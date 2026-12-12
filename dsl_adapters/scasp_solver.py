"""
Goal-Directed Top-Down s(CASP) Solver with:
1. Multi-Answer-Set enumeration for non-stratified even NAF cycles (clause-order independent)
2. Abductive reasoning (`abduce=True`): identifies minimal missing facts needed to derive a goal
3. Human-readable proof / justification trees expanded from Blawx `#pred` templates
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

from dsl_adapters.ir import DslDocument

Atom = Tuple[bool, str, Tuple[str, ...]]  # (is_naf, pred_name, args)
GroundAtom = Tuple[str, Tuple[str, ...]]

_PRED_TMPL_RE = re.compile(r"^#pred\s+([A-Za-z0-9_-]+)\(([^)]*)\)\s*::\s*['\"](.+?)['\"]\s*$")
_PRED_REPLACE_RE = re.compile(r"[@%]\(([A-Za-z0-9_]+)\)")

_CMP_OPS = (">=", "=<", "<=", "#>", "#<", "#=", "#\\=", ">", "<", "=")
_CMP_RE = re.compile(
    r"^\s*(-?\d+(?:\.\d+)?|[A-Z][A-Za-z0-9_]*)\s*(#>=|#=<|>=|=<|<=|#>|#<|#=|#\\=|>|<|=)\s*"
    r"(-?\d+(?:\.\d+)?|[A-Z][A-Za-z0-9_]*)\s*$"
)


def _eval_numeric_comparison(text: str, subst: Dict[str, str]) -> Optional[bool]:
    """Evaluate a CLP-style numeric comparison (`X >= 18`, `Amount #< 500`) or return None."""
    m = _CMP_RE.match(text)
    if not m:
        return None

    def _num(raw: str) -> Optional[float]:
        val = subst.get(raw, raw)
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    left = _num(m.group(1))
    right = _num(m.group(3))
    if left is None or right is None:
        return None
    op = m.group(2)
    if op in (">=", "#>= ".strip()):
        return left >= right
    if op in ("=<", "<=", "#=<"):
        return left <= right
    if op in (">", "#>"):
        return left > right
    if op in ("<", "#<"):
        return left < right
    if op in ("#=", "="):
        return left == right
    if op == "#\\=":
        return left != right
    return None


def _apply_comparison(text: str, subst: Dict[str, str]) -> str:
    """Substitute bound variables inside a textual comparison expression."""
    def _repl(match: "re.Match[str]") -> str:
        name = match.group(0)
        return str(subst.get(name, name))

    return re.sub(r"[A-Z][A-Za-z0-9_]*", _repl, text)


def _is_evaluable_goal(pred: str, args: Sequence[str]) -> bool:
    """True when a goal is a plain atom, not an unevaluated expression.

    The parser turns `H > f(X)` into predicate `H > grenze(X)` with an empty argument,
    so the operator can sit in the *predicate name* rather than in the arguments.
    Such a goal is not a fact that could be missing; it is a comparison the solver
    could not evaluate. Abducing it would put a fabricated fact into the explanation.
    """
    if any(op in pred for op in _CMP_OPS):
        return False
    if "(" in pred or ")" in pred:
        return False
    for arg in args:
        if any(op in arg for op in _CMP_OPS):
            return False
        if "(" in arg or ")" in arg:
            return False
    return True


# s(CASP) / ASP directives are *meta* syntax: they configure the solver or the
# presentation layer, and they never denote atoms of the program. Treating them as
# clauses makes `#show grant/1` a derivable fact and inflates every Answer Set.
_DIRECTIVE_KINDS: Tuple[Tuple[str, str], ...] = (
    ("#abducible", "abducible"),
    ("#show", "show"),
    ("#hide", "hide"),
    ("#minimize", "minimize"),
    ("#maximize", "maximize"),
    ("#const", "const"),
    ("#include", "include"),
    ("#pred", "pred_template"),
    ("#query", "query"),
    ("#end", "end"),
)

# Aggregate heads (`S #sum { ... }`) and comparison goals (`A #< limit`) are
# expressions, not atoms: `#` is an operator there, not a directive sigil.
_AGGREGATE_OPS = ("#sum", "#count", "#max", "#min", "#avg", "#div", "#abs")
_OPERATOR_PREFIXES = ("#=", "#<", "#>", "#\\=", "#=<", "#>=")


def classify_directive(text: str) -> Optional[str]:
    """Return the directive kind for a `#`-prefixed expression, else None.

    A directive must start with the sigil at position 0 and be followed by a
    known keyword. `S #sum { ... }` and `A #< limit` therefore classify as None:
    they carry `#` as an infix operator, not as a leading directive.
    """
    s = text.strip()
    if not s.startswith("#"):
        return None
    for prefix, kind in _DIRECTIVE_KINDS:
        if s.startswith(prefix):
            rest = s[len(prefix) : len(prefix) + 1]
            # Guard against `#showcase(...)`: a directive keyword must end at a boundary.
            if rest and (rest.isalnum() or rest == "_"):
                continue
            return kind
    return None


def extract_directives(scasp_clauses: Sequence[str]) -> Dict[str, List[str]]:
    """Group raw directive strings by kind, preserving source order per kind."""
    out: Dict[str, List[str]] = {}
    for raw in scasp_clauses:
        kind = classify_directive(raw)
        if kind is None:
            continue
        out.setdefault(kind, []).append(raw.strip())
    return out


def parse_const_directives(directives: Sequence[str]) -> Dict[str, str]:
    """Parse `#const name = value` into a name -> literal mapping."""
    consts: Dict[str, str] = {}
    for raw in directives:
        m = re.match(r"^#const\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", raw.strip())
        if m:
            consts[m.group(1)] = m.group(2).strip().rstrip(".")
    return consts


def parse_abducible_directives(directives: Sequence[str]) -> Set[str]:
    """Parse `#abducible pred(X, Y).` into the set of abducible predicate names."""
    names: Set[str] = set()
    for raw in directives:
        m = re.match(r"^#abducible\s+([A-Za-z_][A-Za-z0-9_-]*)\s*(?:\(|$|\.)", raw.strip())
        if m:
            names.add(m.group(1))
    return names


def parse_pred_templates(scasp_clauses: Sequence[str]) -> Dict[str, Tuple[Tuple[str, ...], str]]:
    """Extract Blawx `#pred atom(X, Y) :: 'template @(X) ...'` natural-language mappings."""
    templates: Dict[str, Tuple[Tuple[str, ...], str]] = {}
    for raw in scasp_clauses:
        s = raw.strip()
        m = _PRED_TMPL_RE.match(s)
        if m:
            pname = m.group(1)
            params = tuple(p.strip() for p in m.group(2).split(",") if p.strip())
            templates[pname] = (params, m.group(3))
    return templates


def _parse_atom(atom_str: str) -> Atom:
    s = atom_str.strip()
    is_naf = False
    if s.startswith("not "):
        is_naf = True
        s = s[4:].strip()
    elif s.startswith("\\+ "):
        is_naf = True
        s = s[3:].strip()
    m = re.match(r"^(-?[A-Za-z\u00C0-\u024F_][A-Za-z0-9\u00C0-\u024F_-]*)\((.*)\)$", s)
    if m:
        raw_args = []
        depth = 0
        buf: List[str] = []
        for ch in m.group(2):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            if ch == "," and depth == 0:
                p = "".join(buf).strip()
                if p:
                    raw_args.append(p)
                buf.clear()
            else:
                buf.append(ch)
        tail = "".join(buf).strip()
        if tail:
            raw_args.append(tail)
        return (is_naf, m.group(1), tuple(raw_args))
    return (is_naf, s.rstrip("."), ())


def _split_body(body_str: str) -> List[Atom]:
    if not body_str or body_str.strip() == "true":
        return []
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    for ch in body_str:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            p = "".join(buf).strip()
            if p:
                parts.append(p)
            buf.clear()
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return [_parse_atom(p) for p in parts]


def _unify(pattern: Tuple[str, ...], candidate: Tuple[str, ...], subst: Dict[str, str]) -> Optional[Dict[str, str]]:
    if len(pattern) != len(candidate):
        return None
    out = dict(subst)
    for p, c in zip(pattern, candidate):
        p_val = out.get(p, p)
        c_val = out.get(c, c)
        p_is_var = bool(p_val and p_val[0].isupper())
        c_is_var = bool(c_val and c_val[0].isupper())
        if p_is_var and c_is_var:
            out[p] = c_val
        elif p_is_var:
            out[p_val] = c_val
        elif c_is_var:
            out[c_val] = p_val
        elif p_val != c_val:
            return None
    return out


def _apply_subst(args: Tuple[str, ...], subst: Dict[str, str]) -> Tuple[str, ...]:
    return tuple(subst.get(a, a) for a in args)


def format_atom_nl(
    atom: Tuple[bool, str, Tuple[str, ...]],
    templates: Dict[str, Tuple[Tuple[str, ...], str]],
) -> str:
    is_naf, pred, args = atom
    raw_pred = pred[1:] if pred.startswith("-") else pred
    if raw_pred in templates:
        params, tmpl = templates[raw_pred]
        mapping = dict(zip(params, args))
        rendered = _PRED_REPLACE_RE.sub(lambda m: mapping.get(m.group(1), m.group(1)), tmpl)
        if pred.startswith("-"):
            rendered = f"NICHT / NOT: {rendered}"
        return f"Es ist nicht bewiesen, dass: {rendered}" if is_naf else rendered
    base = f"{pred}({', '.join(args)})" if args else pred
    return f"not {base}" if is_naf else base


@dataclass(frozen=True)
class AnswerModel:
    """One consistent Answer Set witness produced by top-down s(CASP) search."""

    query_atom: str
    substitution: Dict[str, str]
    assumed_positive: FrozenSet[GroundAtom]
    assumed_negative: FrozenSet[GroundAtom]
    abduced: Tuple[str, ...]
    proof_tree: Dict[str, Any]
    explanation_lines: List[str]


def solve_scasp_query(
    doc: DslDocument,
    query: str,
    ground_facts: Optional[Sequence[GroundAtom]] = None,
    abducibles: Optional[Set[str]] = None,
    allow_open_abduction: bool = True,
    max_depth: int = 24,
    max_models: int = 16,
) -> Dict[str, Any]:
    """
    Execute a goal-directed top-down s(CASP) query over a Blawx/s(CASP) DslDocument.

    Capabilities compared to bottom-up evaluation:
    - Enumerates multiple Answer Sets across non-stratified even NAF cycles (`p :- not q. q :- not p.`)
    - Abduces minimal unknown prerequisites (`abduce`) when no defining clauses exist
    - Renders structured `#pred` natural-language justification trees
    """
    clauses_raw = doc.metadata.get("scasp_clauses", [])
    templates = dict(doc.metadata.get("pred_templates", {}))
    declared_abducibles = set(doc.metadata.get("abducibles") or [])
    parsed_clauses: List[Tuple[Atom, List[Atom]]] = []
    constraints: List[List[Atom]] = []
    defined_preds: Set[str] = set()

    for c in clauses_raw:
        if classify_directive(c.get("head", "")) is not None:
            # Meta syntax leaked into the clause space (older corpus exports, hand
            # written documents). It must not become a fact of the model.
            continue
        head_a = _parse_atom(c["head"])
        body_as = _split_body(c.get("body", "true"))
        if not c["head"].strip():
            # Headless integrity constraint (`:- body.`) — forbids any model satisfying the body.
            constraints.append(body_as)
            continue
        parsed_clauses.append((head_a, body_as))
        defined_preds.add(head_a[1])

    facts_set: Set[GroundAtom] = set(ground_facts or [])
    for h_a, b_as in parsed_clauses:
        if not b_as and not h_a[0] and all(not (arg and arg[0].isupper()) for arg in h_a[2]):
            facts_set.add((h_a[1], h_a[2]))

    q_atom = _parse_atom(query)

    def _prove_goal_list(
        goals: List[Atom],
        subst: Dict[str, str],
        pos_stack: FrozenSet[GroundAtom],
        neg_stack: FrozenSet[GroundAtom],
        abduced: Tuple[GroundAtom, ...],
        depth: int,
        can_abduce: bool = True,
    ) -> List[Tuple[Dict[str, str], FrozenSet[GroundAtom], FrozenSet[GroundAtom], Tuple[GroundAtom, ...], List[Dict[str, Any]]]]:
        if depth > max_depth:
            return []
        if not goals:
            return [(subst, pos_stack, neg_stack, abduced, [])]

        first = goals[0]
        rest = goals[1:]
        is_naf, pred, raw_args = first
        args = _apply_subst(raw_args, subst)
        ground_key: GroundAtom = (pred, args)

        # CLP-style numeric comparison inside a rule body (`X >= 18`, `Amount #< 500`)
        if not is_naf and not args:
            cmp_val = _eval_numeric_comparison(_apply_comparison(pred, subst), {})
            if cmp_val is not None:
                if not cmp_val:
                    return []
                return _prove_goal_list(rest, subst, pos_stack, neg_stack, abduced, depth + 1, can_abduce)

        branches: List[Tuple[Dict[str, str], FrozenSet[GroundAtom], FrozenSet[GroundAtom], Tuple[GroundAtom, ...], List[Dict[str, Any]]]] = []

        # Negation as Failure (`not pred(...)`): prove via dual check & coinductive cycle tracking
        if is_naf:
            if ground_key in pos_stack:
                # Odd/contradictory assumption
                return []
            if ground_key in facts_set:
                return []
            if ground_key in neg_stack:
                # Even cycle closure (e.g., p :- not q. q :- not p.): consistent coinductive assumption
                node = {
                    "atom": format_atom_nl((True, pred, args), templates),
                    "predicate": f"not {pred}({','.join(args)})",
                    "status": "naf_assumed",
                    "children": [],
                }
                for s2, p2, n2, ab2, ch2 in _prove_goal_list(rest, subst, pos_stack, neg_stack, abduced, depth + 1, can_abduce):
                    branches.append((s2, p2, n2, ab2, [node] + ch2))
                return branches[:max_models]

            # Clean NAF check: run `pred(args)` without inventing abduced facts.
            # If ANY unconditionally valid proof exists (ignoring assumptions in `pos_stack`), NAF fails.
            uncond_pos = _prove_goal_list(
                [(False, pred, args)],
                subst,
                pos_stack,
                neg_stack,
                (),
                depth + 1,
                can_abduce=False,
            )
            if not uncond_pos:
                node = {
                    "atom": format_atom_nl((True, pred, args), templates),
                    "predicate": f"not {pred}({','.join(args)})",
                    "status": "naf_proven",
                    "children": [],
                }
                for s2, p2, n2, ab2, ch2 in _prove_goal_list(rest, subst, pos_stack, neg_stack | {ground_key}, abduced, depth + 1, can_abduce):
                    branches.append((s2, p2, n2, ab2, [node] + ch2))
            return branches[:max_models]

        # Positive atom
        if ground_key in neg_stack:
            return []
        if ground_key in pos_stack:
            return []

        # 1. Ground fact hit (or unifying with ground facts)
        for f_pred, f_args in facts_set:
            if f_pred == pred:
                u = _unify(args, f_args, subst)
                if u is not None:
                    ins = _apply_subst(args, u)
                    node = {
                        "atom": format_atom_nl((False, pred, ins), templates),
                        "predicate": f"{pred}({','.join(ins)})",
                        "status": "fact",
                        "children": [],
                    }
                    for s2, p2, n2, ab2, ch2 in _prove_goal_list(rest, u, pos_stack | {(pred, ins)}, neg_stack, abduced, depth + 1, can_abduce):
                        branches.append((s2, p2, n2, ab2, [node] + ch2))

        # 2. Clause resolution
        matched_any_clause = False
        for (h_naf, h_pred, h_args), body_atoms in parsed_clauses:
            if h_naf or h_pred != pred:
                continue
            u = _unify(args, h_args, subst)
            if u is None:
                continue
            matched_any_clause = True
            ins = _apply_subst(args, u)
            new_pos = pos_stack | {(pred, ins)}
            for s_b, p_b, n_b, ab_b, ch_b in _prove_goal_list(body_atoms, u, new_pos, neg_stack, abduced, depth + 1, can_abduce):
                node = {
                    "atom": format_atom_nl((False, pred, _apply_subst(args, s_b)), templates),
                    "predicate": f"{pred}({','.join(_apply_subst(args, s_b))})",
                    "status": "rule",
                    "children": ch_b,
                }
                for s2, p2, n2, ab2, ch2 in _prove_goal_list(rest, s_b, p_b, n_b, ab_b, depth + 1, can_abduce):
                    branches.append((s2, p2, n2, ab2, [node] + ch2))
                    if len(branches) >= max_models:
                        return branches

        # 3. Abduction fallback for undefined / open prerequisites (when no fact or clause matches)
        is_abducible = can_abduce and (
            (abducibles is not None and pred in abducibles)
            or pred in declared_abducibles
            or (
                allow_open_abduction
                and pred not in defined_preds
                and not any(fp == pred for fp, _ in facts_set)
            )
        )
        if not matched_any_clause and not branches and is_abducible:
            # A goal whose "arguments" still carry operators or nested calls is not a
            # fact at all -- it is an unevaluated comparison such as `H > f(X)`.
            # Abducing it would invent a missing fact that no clause ever asked for.
            if _is_evaluable_goal(pred, args) and all(not (a and a[0].isupper()) for a in args):
                new_ab = abduced if ground_key in abduced else abduced + (ground_key,)
                node = {
                    "atom": format_atom_nl((False, pred, args), templates),
                    "predicate": f"{pred}({','.join(args)})",
                    "status": "abduced",
                    "children": [],
                }
                for s2, p2, n2, ab2, ch2 in _prove_goal_list(rest, subst, pos_stack | {ground_key}, neg_stack, new_ab, depth + 1, can_abduce):
                    branches.append((s2, p2, n2, ab2, [node] + ch2))

        return branches[:max_models]

    def _flatten_tree(node: Dict[str, Any], indent: int = 0) -> List[str]:
        prefix = "  " * indent + f"[{node['status']}] "
        lines = [f"{prefix}{node['atom']}"]
        for c in node.get("children", []):
            lines.extend(_flatten_tree(c, indent + 1))
        return lines

    # Check if top-level program has symmetric even NAF cycles not directly mentioned on the single query atom,
    # e.g. querying `model` or individual atoms. Each proof returns its own consistent assumption set.
    raw_solutions = _prove_goal_list([q_atom], {}, frozenset(), frozenset(), (), 0)

    models_out: List[Dict[str, Any]] = []
    seen_sigs: Set[Tuple[Any, ...]] = set()
    for s_sol, p_sol, n_sol, ab_sol, tree_list in raw_solutions:
        q_args_inst = _apply_subst(q_atom[2], s_sol)
        q_str = f"{q_atom[1]}({','.join(q_args_inst)})"
        root_tree = tree_list[0] if tree_list else {"atom": q_str, "status": "ok", "children": []}
        sig = (q_str, frozenset(p_sol), frozenset(n_sol), ab_sol)
        if sig in seen_sigs:
            continue
        seen_sigs.add(sig)
        models_out.append({
            "query": q_str,
            "bindings": dict(s_sol),
            "positive_atoms": sorted(f"{p}({','.join(a)})" for p, a in p_sol),
            "negated_assumptions": sorted(f"not {p}({','.join(a)})" for p, a in n_sol),
            "abduced_facts": [f"{p}({','.join(a)})" for p, a in ab_sol],
            "proof_tree": root_tree,
            "explanation_lines": _flatten_tree(root_tree),
        })

    if constraints:
        def _body_holds_in_model(body_atoms: Sequence[Atom], model: Dict[str, Any]) -> bool:
            """True if the constraint body is satisfiable under the model's atoms (unification-based).

            The model's proof contains only the atoms needed for the query, so ground program
            facts are added: a constraint must fire whenever its body holds in the whole model,
            not merely in the queried sub-proof.
            """
            pos_ground = [(_parse_atom(a)[1], _parse_atom(a)[2]) for a in model["positive_atoms"]]
            pos_ground.extend(sorted(facts_set))
            neg_ground = [(_parse_atom(a[len("not "):])[1], _parse_atom(a[len("not "):])[2]) for a in model["negated_assumptions"]]

            def _search(idx: int, subst: Dict[str, str]) -> bool:
                if idx >= len(body_atoms):
                    return True
                is_naf, pred, raw_args = body_atoms[idx]
                args = _apply_subst(raw_args, subst)
                if is_naf:
                    for g_pred, g_args in pos_ground:
                        if g_pred != pred:
                            continue
                        if _unify(args, g_args, subst) is not None:
                            return False
                    for g_pred, g_args in neg_ground:
                        if g_pred != pred:
                            continue
                        u = _unify(args, g_args, subst)
                        if u is not None and _search(idx + 1, u):
                            return True
                    return _search(idx + 1, subst)
                for g_pred, g_args in pos_ground:
                    if g_pred != pred:
                        continue
                    u = _unify(args, g_args, subst)
                    if u is not None and _search(idx + 1, u):
                        return True
                return False

            return _search(0, {})

        models_out = [
            m for m in models_out
            if not any(b and _body_holds_in_model(b, m) for b in constraints)
        ]

    return {
        "query": query,
        "satisfiable": len(models_out) > 0,
        "model_count": len(models_out),
        "models": models_out,
        "abduced_solutions": [m for m in models_out if m["abduced_facts"]],
        "constraint_count": len(constraints),
    }


def _is_variable(term: str) -> bool:
    """True for a Prolog variable (`X`, `Fall`) — an uppercase or `_`-leading term."""
    return bool(term) and (term[0].isupper() or term[0] == "_")


def _ground_program(
    parsed: Sequence[Tuple[Atom, List[Atom]]],
    universe: Sequence[str],
    max_instances: int = 20000,
) -> List[Tuple[Atom, List[Atom]]]:
    """Instantiate variable-bearing clauses over the Herbrand universe.

    A stable-model enumeration over ungrounded clauses silently drops every rule
    whose head carries a variable: `municipal_lead(F) :- conflict(F), not
    judicial_stay(F).` never becomes `municipal_lead(fall_42)`, so the deadlock
    between two non-stratified rules collapses into a single empty model.
    """
    if not universe:
        return [(h, b) for h, b in parsed]

    out: List[Tuple[Atom, List[Atom]]] = []
    for h_a, b_as in parsed:
        variables: List[str] = []
        for _, _, args in [h_a] + list(b_as):
            for arg in args:
                if _is_variable(arg) and arg not in variables:
                    variables.append(arg)
        if not variables:
            out.append((h_a, b_as))
            continue
        if len(universe) ** len(variables) > max_instances:
            # Refuse to explode: keep the clause ungrounded rather than truncate
            # the model space and report a false "single model".
            out.append((h_a, b_as))
            continue
        for assignment in itertools.product(universe, repeat=len(variables)):
            subst = dict(zip(variables, assignment))
            g_head: Atom = (
                h_a[0],
                h_a[1],
                tuple(subst.get(a, a) for a in h_a[2]),
            )
            g_body: List[Atom] = [
                (b[0], b[1], tuple(subst.get(a, a) for a in b[2])) for b in b_as
            ]
            out.append((g_head, g_body))
    return out


def enumerate_stable_answer_sets(
    doc: DslDocument,
    ground_facts: Optional[Sequence[GroundAtom]] = None,
) -> List[Set[str]]:
    """
    Enumerate stable Answer Sets across non-stratified rules (including symmetric
    even NAF cycles like `p(a) :- not q(a). q(a) :- not p(a).`) independent of clause order.

    Variable-bearing clauses are grounded first over the constants of the program,
    so a rule with a variable head contributes its instances instead of vanishing.
    """
    clauses_raw = doc.metadata.get("scasp_clauses", [])
    parsed: List[Tuple[Atom, List[Atom]]] = []
    constraints: List[List[Atom]] = []
    for c in clauses_raw:
        if classify_directive(c.get("head", "")) is not None:
            continue
        if not c["head"].strip():
            constraints.append(_split_body(c.get("body", "true")))
            continue
        parsed.append((_parse_atom(c["head"]), _split_body(c.get("body", "true"))))
    # Collect all ground predicates mentioned in clauses + facts
    facts_base: Set[GroundAtom] = set(ground_facts or [])
    for h_a, b_as in parsed:
        if not b_as and not h_a[0]:
            facts_base.add((h_a[1], h_a[2]))
    # Herbrand universe: every constant that occurs anywhere in the program.
    universe: Set[str] = set()
    for _, _, args in [a for h, b in parsed for a in [h] + list(b)]:
        for arg in args:
            if not _is_variable(arg):
                universe.add(arg)
    for _, f_args in facts_base:
        for arg in f_args:
            if not _is_variable(arg):
                universe.add(arg)

    parsed = _ground_program(parsed, sorted(universe))

    head_preds: Set[GroundAtom] = set()
    for h_a, b_as in parsed:
        if all(not _is_variable(arg) for arg in h_a[2]):
            head_preds.add((h_a[1], h_a[2]))
        if not b_as and not h_a[0]:
            facts_base.add((h_a[1], h_a[2]))
    # A fact is not a choice point: it holds in every model. Counting it as a
    # candidate enumerates the same model 2^n times (n = number of facts).
    head_preds -= facts_base

    # Reconstruct candidate stable models for propositional / ground cyclic subsets via Gelfond-Lifschitz reduct
    reduct_preds = sorted(head_preds)
    if len(reduct_preds) > 12:
        # Bounded fallback to top-down queries over all heads
        models: List[Set[str]] = []
        for hp, ha in reduct_preds:
            res = solve_scasp_query(doc, f"{hp}({','.join(ha)})", ground_facts=ground_facts, allow_open_abduction=False)
            for m in res["models"]:
                s = set(m["positive_atoms"])
                if s not in models:
                    models.append(s)
        return models

    stable_models: List[Set[str]] = []
    n = len(reduct_preds)
    for mask in range(1 << n):
        candidate: Set[GroundAtom] = set(facts_base)
        for idx, atom in enumerate(reduct_preds):
            if (mask >> idx) & 1:
                candidate.add(atom)

        # Compute Gelfond-Lifschitz reduct least fixpoint relative to `candidate`
        definite_clauses = []
        for h_a, b_as in parsed:
            if any(b[0] and (b[1], b[2]) in candidate for b in b_as):
                continue
            pos_b = [(b[1], b[2]) for b in b_as if not b[0]]
            definite_clauses.append(((h_a[1], h_a[2]), pos_b))

        lfp: Set[GroundAtom] = set(facts_base)
        for _ in range(len(definite_clauses) + 2):
            changed = False
            for h_g, b_gs in definite_clauses:
                if all(bg in lfp for bg in b_gs) and h_g not in lfp:
                    lfp.add(h_g)
                    changed = True
            if not changed:
                break

        if lfp == candidate:
            stable_models.append({f"{p}({','.join(a)})" if a else p for p, a in lfp})

    if constraints:
        def _violates(model: Set[str]) -> bool:
            for body_atoms in constraints:
                if not body_atoms:
                    continue
                ok = True
                for is_naf, pred, bargs in body_atoms:
                    key = f"{pred}({','.join(bargs)})" if bargs else pred
                    if is_naf:
                        if key in model:
                            ok = False
                            break
                    elif key not in model:
                        ok = False
                        break
                if ok:
                    return True
            return False

        stable_models = [m for m in stable_models if not _violates(m)]

    # Distinct models only: `p(a) :- not q(a).` over one fact used to yield the same
    # Answer Set repeatedly because each redundant mask produced an identical set.
    seen: Set[FrozenSet[str]] = set()
    unique: List[Set[str]] = []
    for m in stable_models:
        key = frozenset(m)
        if key in seen:
            continue
        seen.add(key)
        unique.append(m)
    return unique

