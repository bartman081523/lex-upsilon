"""
Parsers for L4 (`smucclaw/baby-l4`), OASIS Akoma Ntoso 3.0 XML, LegalRuleML XML,
and German Federal `gii-norm` XML (`gesetze-im-internet.de`).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

from dsl_adapters.ir import DslDeclaration, DslDocument, DslParseError, DslRule


def parse_l4(source: str, title: str = "L4Module") -> DslDocument:
    """Parse an L4 (.l4) computational-law specification into declarations, facts, rules, assertions."""
    lines = source.splitlines()
    declarations: List[DslDeclaration] = []
    rules: List[DslRule] = []

    i = 0
    rule_idx = 0
    while i < len(lines):
        raw = lines[i]
        # Strip inline # or -- comments
        clean = re.sub(r"(#|--).*$", "", raw).strip()
        if not clean:
            i += 1
            continue

        m_class = re.match(r"^class\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+extends\s+([A-Za-z_][A-Za-z0-9_]*))?", clean)
        if m_class:
            declarations.append(
                DslDeclaration(
                    name=m_class.group(1),
                    kind="class",
                    fields=[{"extends": m_class.group(2)}] if m_class.group(2) else [],
                    raw=clean,
                )
            )
            i += 1
            continue

        m_decl = re.match(r"^decl\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+)$", clean)
        if m_decl:
            declarations.append(
                DslDeclaration(
                    name=m_decl.group(1),
                    kind="decl",
                    fields=[{"signature": m_decl.group(2).strip()}],
                    raw=clean,
                )
            )
            i += 1
            continue

        m_stmt = re.match(r"^(rule|fact|assert)\s*(?:<([^>]+)>)?(.*)$", clean)
        if m_stmt:
            s_kind = m_stmt.group(1)
            s_label = (m_stmt.group(2) or f"{s_kind}_{rule_idx + 1}").strip()
            buf = [m_stmt.group(3).strip()]
            j = i + 1
            while j < len(lines):
                nxt = re.sub(r"(#|--).*$", "", lines[j])
                nxt_s = nxt.strip()
                if not nxt_s:
                    j += 1
                    continue
                if not nxt.startswith((" ", "\t")) and re.match(
                    r"^(class|decl|rule|fact|assert|lexicon|pragma)\b", nxt_s
                ):
                    break
                buf.append(nxt_s)
                j += 1

            full_body = " ".join(p for p in buf if p).strip()
            cond = "true"
            then_part = full_body
            m_ifthen = re.search(r"\bif\s+(.+?)\s+then\s+(.+)$", full_body)
            if m_ifthen:
                cond = m_ifthen.group(1).strip()
                then_part = m_ifthen.group(2).strip()

            rule_idx += 1
            rules.append(
                DslRule(
                    rule_id=s_label,
                    kind=s_kind,
                    scope_or_pkg=title,
                    target=s_label,
                    condition=cond,
                    body=then_part,
                    label=s_label,
                )
            )
            i = j
            continue

        i += 1

    if not declarations and not rules:
        raise DslParseError("No L4 class, decl, rule, fact, or assert constructs found.")

    return DslDocument(
        dsl="l4",
        title=title,
        package_or_module=title,
        declarations=declarations,
        rules=rules,
    )


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _elem_text(elem: ET.Element) -> str:
    return " ".join(" ".join(elem.itertext()).split())


def parse_xml_legal_dsl(source: str, title: str = "LegalXML") -> DslDocument:
    """
    Parse OASIS Akoma Ntoso 3.0 XML (`<akomaNtoso>`), LegalRuleML XML (`<LegalRuleML>`),
    or German Federal `gii-norm` XML (`<dokumente>`) using safe ElementTree parsing.
    """
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise DslParseError(f"Malformed legal XML: {exc}") from exc

    root_tag = _local_tag(root.tag)
    declarations: List[DslDeclaration] = []
    rules: List[DslRule] = []
    articles: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {"root_tag": root_tag}

    if root_tag == "akomaNtoso":
        uri = ""
        for elem in root.iter():
            t = _local_tag(elem.tag)
            if t == "FRBRuri" and "value" in elem.attrib:
                uri = elem.attrib["value"]
            elif t == "FRBRcountry" and "value" in elem.attrib:
                metadata["country"] = elem.attrib["value"]
            elif t in ("article", "section"):
                eid = elem.attrib.get("eId") or elem.attrib.get("id") or f"{t}_{len(articles)+1}"
                num_el = next((c for c in elem if _local_tag(c.tag) == "num"), None)
                head_el = next((c for c in elem if _local_tag(c.tag) == "heading"), None)
                num_txt = _elem_text(num_el) if num_el is not None else eid
                head_txt = _elem_text(head_el) if head_el is not None else ""
                full_txt = _elem_text(elem)
                articles.append({"id": eid, "num": num_txt, "heading": head_txt, "text": full_txt})
                rules.append(
                    DslRule(
                        rule_id=eid,
                        kind="article",
                        scope_or_pkg=uri or title,
                        target=num_txt,
                        body=full_txt[:400],
                    )
                )
        # Some AKN documents (like EU COM proposals) use doc collections/component articles or recitals
        if not articles:
            for idx, elem in enumerate(root.iter(), start=1):
                t = _local_tag(elem.tag)
                if t in ("recital", "paragraph", "division", "point"):
                    eid = elem.attrib.get("eId") or f"{t}_{idx}"
                    txt = _elem_text(elem)
                    if txt:
                        articles.append({"id": eid, "num": t, "heading": "", "text": txt})
                        rules.append(
                            DslRule(
                                rule_id=eid,
                                kind="article",
                                scope_or_pkg=uri or title,
                                target=eid,
                                body=txt[:400],
                            )
                        )
        return DslDocument(
            dsl="akoma_ntoso",
            title=title,
            package_or_module=uri or title,
            declarations=declarations,
            rules=rules,
            articles=articles,
            metadata=metadata,
        )

    if root_tag == "LegalRuleML":
        prefixes: Dict[str, str] = {}
        legal_refs: List[Dict[str, str]] = []
        rule_count = 0
        for elem in root.iter():
            t = _local_tag(elem.tag)
            if t == "Prefix":
                prefixes[elem.attrib.get("pre", "")] = elem.attrib.get("refID", "")
            elif t == "LegalReference":
                legal_refs.append(dict(elem.attrib))
                declarations.append(
                    DslDeclaration(
                        name=elem.attrib.get("refersTo", "ref"),
                        kind="legal_reference",
                        fields=[dict(elem.attrib)],
                    )
                )
            elif t in ("ConstitutiveStatement", "PrescriptiveStatement", "OverrideStatement", "FactualStatement"):
                rule_count += 1
                key = elem.attrib.get("key", f"{t}_{rule_count}")
                rules.append(
                    DslRule(
                        rule_id=key,
                        kind="legal_rule",
                        scope_or_pkg=title,
                        target=t,
                        body=_elem_text(elem)[:300],
                        defeasible=(t == "OverrideStatement"),
                    )
                )
        metadata["prefixes"] = prefixes
        metadata["legal_references_count"] = len(legal_refs)
        return DslDocument(
            dsl="legalruleml",
            title=title,
            package_or_module=prefixes.get("GDPR", title),
            declarations=declarations,
            rules=rules,
            metadata=metadata,
        )

    if root_tag == "dokumente":
        # German Federal Ministry of Justice gii-norm schema
        for idx, norm in enumerate(root.findall(".//norm"), start=1):
            meta = norm.find("metadaten")
            enbez = (meta.findtext("enbez") or "").strip() if meta is not None else ""
            if not enbez:
                continue
            titel = (meta.findtext("titel") or "").strip() if meta is not None else ""
            text_nodes = norm.findall(".//textdaten//Content//P")
            body = "\n".join(_elem_text(p) for p in text_nodes if _elem_text(p))
            art_id = f"norm_{idx}_{enbez.replace(' ', '_')}"
            articles.append({"id": art_id, "num": enbez, "heading": titel, "text": body})
            rules.append(
                DslRule(
                    rule_id=art_id,
                    kind="article",
                    scope_or_pkg="DE_GII_NORM",
                    target=enbez,
                    body=body[:400],
                )
            )
        return DslDocument(
            dsl="gii_norm",
            title=title,
            package_or_module="DE_GII_NORM",
            rules=rules,
            articles=articles,
            metadata=metadata,
        )

    raise DslParseError(f"Unsupported legal XML root element <{root_tag}>.")
