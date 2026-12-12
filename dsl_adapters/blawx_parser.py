"""
Lexpedite/Blawx (.yaml Django fixture, Blockly XML, s(CASP) Horn/defeasible logic)
and Lexpedite/CLEAN (.clean structured statute text) parsers & defeasible evaluator.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Set, Tuple

import yaml

from dsl_adapters.ir import DslDeclaration, DslDocument, DslParseError, DslRule
from dsl_adapters.scasp_solver import (
    classify_directive,
    enumerate_stable_answer_sets,
    extract_directives,
    parse_abducible_directives,
    parse_const_directives,
    parse_pred_templates,
    solve_scasp_query,
)


def _split_prolog_clauses(scasp_text: str) -> List[str]:
    """Split s(CASP) encoding into directives/clauses ending with `.` outside quotes."""
    clauses: List[str] = []
    buf: List[str] = []
    in_sq = False
    in_dq = False
    for line in scasp_text.splitlines():
        s = line.strip()
        if not s or s.startswith("%"):
            continue
        if s.startswith("#pred ") and not buf:
            # #pred directives span until trailing '.'
            pass
        for idx, ch in enumerate(line):
            if ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == '"' and not in_sq:
                in_dq = not in_dq
            buf.append(ch)
            if ch == "." and not in_sq and not in_dq:
                clause = "".join(buf).strip()
                if clause:
                    clauses.append(clause[:-1].strip())
                buf.clear()
        if buf:
            buf.append(" ")
    return clauses


def _parse_blockly_xml_summary(xml_text: str) -> Dict[str, Any]:
    """Inspect Blawx Google Blockly XML for defeasible/attributed rules and declarations."""
    if not xml_text or not xml_text.strip():
        return {"categories": [], "attributes": [], "attributed_rules": []}
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise DslParseError(f"Invalid Blawx Blockly XML: {exc}") from exc

    categories: List[str] = []
    attributes: List[str] = []
    attributed_rules: List[Dict[str, Any]] = []

    for elem in root.iter():
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag != "block":
            continue
        btype = elem.attrib.get("type", "")
        fields: Dict[str, str] = {}
        for child in elem:
            ctag = child.tag.rsplit("}", 1)[-1]
            if ctag == "field" and "name" in child.attrib:
                fields[child.attrib["name"]] = (child.text or "").strip()
        if btype == "new_category_declaration" and "category_name" in fields:
            categories.append(fields["category_name"])
        elif btype == "new_attribute_declaration" and "attribute_name" in fields:
            attributes.append(fields["attribute_name"])
        elif btype == "attributed_rule":
            attributed_rules.append(
                {
                    "defeasible": fields.get("defeasible", "FALSE") == "TRUE",
                    "inapplicable": fields.get("inapplicable", "FALSE") == "TRUE",
                }
            )
    return {
        "categories": categories,
        "attributes": attributes,
        "attributed_rules": attributed_rules,
    }


def _split_top_level_commas(text: str) -> List[str]:
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    for ch in text:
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
    return parts


def parse_blawx(source: str, title: str = "BlawxProject") -> DslDocument:
    """
    Parse a Lexpedite/Blawx YAML export (`blawx.ruledoc`, `blawx.workspace`,
    `blawx.blawxtest`) or standalone s(CASP) file into a DslDocument.
    """
    if source.lstrip().startswith("- model: blawx.") or "model: blawx." in source[:400]:
        records = yaml.safe_load(source)
        if not isinstance(records, list):
            raise DslParseError("Expected list of Django fixture objects in Blawx YAML.")
    else:
        records = [
            {
                "model": "blawx.workspace",
                "fields": {"workspace_name": "main", "scasp_encoding": source, "xml_content": ""},
            }
        ]

    doc_title = title
    declarations: List[DslDeclaration] = []
    rules: List[DslRule] = []
    articles: List[Dict[str, Any]] = []
    tests: List[Dict[str, Any]] = []
    scasp_clauses_all: List[Dict[str, str]] = []
    directive_texts: List[str] = []
    pred_templates: Dict[str, Tuple[Tuple[str, ...], str]] = {}
    rule_idx = 0

    for rec in records:
        if not isinstance(rec, dict):
            continue
        model = rec.get("model", "")
        fields = rec.get("fields", {}) or {}
        if model == "blawx.ruledoc":
            doc_title = fields.get("ruledoc_name", doc_title) or doc_title
            rule_text = fields.get("rule_text", "")
            for line in rule_text.splitlines():
                s = line.strip()
                if s:
                    articles.append({"text": s})
        elif model == "blawx.workspace":
            ws_name = fields.get("workspace_name", "workspace")
            xml_info = _parse_blockly_xml_summary(fields.get("xml_content", ""))
            for cat in xml_info["categories"]:
                declarations.append(DslDeclaration(name=cat, kind="category"))
            for attr in xml_info["attributes"]:
                declarations.append(DslDeclaration(name=attr, kind="attribute"))
            is_defeasible_ws = any(r["defeasible"] for r in xml_info["attributed_rules"])

            scasp = fields.get("scasp_encoding", "") or ""
            raw_clauses = _split_prolog_clauses(scasp)
            pred_templates.update(parse_pred_templates(raw_clauses))
            for clause in raw_clauses:
                # Directives are meta syntax (`#show`, `#const`, `#abducible`, `#minimize`).
                # Storing them as clauses turns them into derivable facts and corrupts
                # every Answer Set; they belong in `metadata["directives"]`.
                if classify_directive(clause) is not None:
                    directive_texts.append(clause)
                    continue
                if clause.startswith("blawx_category(") and clause.endswith(")"):
                    cat = clause[len("blawx_category(") : -1].strip()
                    declarations.append(DslDeclaration(name=cat, kind="blawx_category"))
                    continue
                if clause.startswith("blawx_attribute(") and clause.endswith(")"):
                    declarations.append(
                        DslDeclaration(
                            name=clause[len("blawx_attribute(") : -1].strip(),
                            kind="blawx_attribute",
                        )
                    )
                    continue
                if clause.startswith(("blawx_category_nlg(", "blawx_attribute_nlg(", "blawx_relationship_nlg(")):
                    continue
                if clause.startswith("blawx_defeated("):
                    pass

                if ":-" in clause:
                    head, body = [p.strip() for p in clause.split(":-", 1)]
                else:
                    head, body = clause.strip(), "true"

                scasp_clauses_all.append({"workspace": ws_name, "head": head, "body": body})
                rule_idx += 1
                kind = "defeasible_clause"
                exc_of = ""
                if head.startswith("blawx_defeated("):
                    kind = "defeater"
                    m_sec = re.match(r"blawx_defeated\(\s*([^,]+),", head)
                    if m_sec:
                        exc_of = m_sec.group(1).strip()
                elif head.startswith("according_to("):
                    kind = "according_to"
                elif head.startswith("holds("):
                    kind = "holds"

                rules.append(
                    DslRule(
                        rule_id=f"{ws_name}_{rule_idx}",
                        kind=kind,
                        scope_or_pkg=ws_name,
                        target=head,
                        condition=body,
                        body=head,
                        exception_of=exc_of,
                        defeasible=is_defeasible_ws or ("blawx_defeated" in body) or bool(exc_of),
                        source_ref=ws_name,
                    )
                )
        elif model == "blawx.blawxtest":
            tests.append(
                {
                    "test_name": fields.get("test_name", ""),
                    "scasp_encoding": fields.get("scasp_encoding", ""),
                }
            )

    if not declarations and not rules and not articles:
        raise DslParseError("Empty Blawx document.")

    directives = extract_directives(directive_texts)
    abducibles = parse_abducible_directives(directives.get("abducible", []))
    consts = parse_const_directives(directives.get("const", []))

    return DslDocument(
        dsl="blawx",
        title=doc_title,
        package_or_module=doc_title,
        declarations=declarations,
        rules=rules,
        articles=articles,
        tests=tests,
        metadata={
            "scasp_clauses": scasp_clauses_all,
            "pred_templates": pred_templates,
            "directives": directives,
            "abducibles": sorted(abducibles),
            "consts": consts,
        },
    )


def _parse_atom(atom_str: str) -> Tuple[bool, str, Tuple[str, ...]]:
    """Parse `not pred(a,b)` or `pred(a, -b, c)` -> (negated_naf, name, args)."""
    s = atom_str.strip()
    naf = False
    if s.startswith("not "):
        naf = True
        s = s[4:].strip()
    m = re.match(r"^(-?[A-Za-z\u00C0-\u024F_][A-Za-z0-9\u00C0-\u024F_-]*)\((.*)\)$", s)
    if not m:
        return naf, s, ()
    name = m.group(1)
    args = tuple(a.strip() for a in _split_top_level_commas(m.group(2)))
    return naf, name, args


def _unify_args(pattern: Tuple[str, ...], candidate: Tuple[str, ...], subst: Dict[str, str]) -> Dict[str, str] | None:
    if len(pattern) != len(candidate):
        return None
    new_s = dict(subst)
    for p, c in zip(pattern, candidate):
        if p and p[0].isupper():
            if p in new_s:
                if new_s[p] != c:
                    return None
            else:
                new_s[p] = c
        elif p != c:
            return None
    return new_s


def evaluate_blawx_defeasible(
    doc: DslDocument,
    ground_facts: List[Tuple[str, Tuple[str, ...]]],
    max_steps: int = 24,
) -> Dict[str, Any]:
    """
    Bounded fixpoint evaluator for Blawx s(CASP) defeasible Horn clauses.

    Evaluates positive & classically negated predicates (`flies(pingu)`, `-flies(opus)`)
    through `according_to` -> `not blawx_defeated` -> `holds` strata, and detects any
    undefeated contradiction (`P(x)` and `-P(x)` simultaneously derived).
    """
    clauses = [
        (_parse_atom(c["head"]), [_parse_atom(b) for b in _split_top_level_commas(c["body"]) if c["body"] != "true"])
        for c in doc.metadata.get("scasp_clauses", [])
    ]

    derived: Set[Tuple[str, Tuple[str, ...]]] = set(ground_facts)
    # Stratified rounds: derive positive rules first, then propagate defeats until fixpoint
    for _ in range(max_steps):
        changed = False
        # Evaluate positive/defeasible bodies against current derived set
        for (h_naf, h_name, h_args), body_atoms in clauses:
            if h_naf:
                continue
            # Backtracking search over substitutions satisfying positive literals first
            pos_atoms = [b for b in body_atoms if not b[0]]
            neg_atoms = [b for b in body_atoms if b[0]]

            substs: List[Dict[str, str]] = [{}]
            for _, p_name, p_args in pos_atoms:
                next_substs: List[Dict[str, str]] = []
                for s in substs:
                    for d_name, d_args in derived:
                        if d_name == p_name:
                            u = _unify_args(p_args, d_args, s)
                            if u is not None:
                                next_substs.append(u)
                substs = next_substs
                if not substs:
                    break

            for s in substs:
                naf_blocked = False
                for _, n_name, n_args in neg_atoms:
                    inst_n = tuple(s.get(a, a) for a in n_args)
                    if (n_name, inst_n) in derived:
                        naf_blocked = True
                        break
                if naf_blocked:
                    continue
                inst_h = tuple(s.get(a, a) for a in h_args)
                if any(arg and arg[0].isupper() for arg in inst_h):
                    continue
                fact = (h_name, inst_h)
                if fact not in derived:
                    # Handle defeaters removing prematurely derived defeasible conclusions in next pass
                    derived.add(fact)
                    changed = True

        # Enforce NAF consistency: drop any holds(S, P, ...) if blawx_defeated(S, P, ...) became true
        defeated_holds = {
            ("holds", args)
            for (name, args) in list(derived)
            if name == "blawx_defeated"
        }
        pruned_holds = False
        for dh in defeated_holds:
            if dh in derived:
                derived.remove(dh)
                pruned_holds = True
                changed = True

        # Re-prune predicates derived directly from defeated `holds` whenever a defeat fires
        if pruned_holds or defeated_holds:
            for (h_naf, h_name, h_args), body_atoms in clauses:
                if h_name.startswith(("according_to", "holds", "blawx_defeated")) or len(body_atoms) != 1:
                    continue
                _, b_name, b_args = body_atoms[0]
                if b_name != "holds":
                    continue
                for d_name, d_args in list(derived):
                    if d_name != h_name:
                        continue
                    # Re-check whether ANY rule for h_name currently has all its body literals satisfied in `derived`
                    still_supported = False
                    for c_h, c_b in clauses:
                        if c_h[1] != h_name:
                            continue
                        s2 = _unify_args(c_h[2], d_args, {})
                        if s2 is None:
                            continue
                        if all(
                            (not ba[0] and (ba[1], tuple(s2.get(a, a) for a in ba[2])) in derived)
                            or (ba[0] and (ba[1], tuple(s2.get(a, a) for a in ba[2])) not in derived)
                            for ba in c_b
                        ):
                            still_supported = True
                            break
                    if not still_supported:
                        derived.remove((d_name, d_args))
                        changed = True

        if not changed:
            break

    # Detect contradictions: both pred(args) and -pred(args) derived
    contradictions: List[Dict[str, Any]] = []
    for name, args in sorted(derived):
        if name.startswith("-"):
            pos = name[1:]
            if (pos, args) in derived:
                contradictions.append({"predicate": pos, "args": args})

    return {
        "derived_facts": sorted(f"{n}({','.join(a)})" for n, a in derived),
        "contradictions": contradictions,
    }


def parse_clean(source: str, title: str = "CleanStatute") -> DslDocument:
    """Parse a Lexpedite/CLEAN indented statutory text file into sections and clauses."""
    lines = source.splitlines()
    non_empty = [ln for ln in lines if ln.strip()]
    if not non_empty:
        raise DslParseError("Empty CLEAN document.")

    statute_title = non_empty[0].strip()
    articles: List[Dict[str, Any]] = []
    rules: List[DslRule] = []
    for idx, line in enumerate(non_empty[1:], start=1):
        indent = len(line) - len(line.lstrip(" "))
        text = line.strip()
        m_num = re.match(r"^(\d+\.|\([a-z0-9ivx]+\))\s*(.*)$", text)
        label = m_num.group(1) if m_num else f"line_{idx}"
        articles.append({"indent": indent, "label": label, "text": text})
        rules.append(
            DslRule(
                rule_id=f"clean_{idx}",
                kind="article",
                scope_or_pkg=statute_title,
                target=label,
                condition=f"indent={indent}",
                body=text,
            )
        )

    return DslDocument(
        dsl="clean",
        title=statute_title or title,
        package_or_module=statute_title or title,
        rules=rules,
        articles=articles,
    )
