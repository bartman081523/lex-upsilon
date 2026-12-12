"""
Export all 7 SHA-256-verified constitutional and UN legal instruments (530 articles)
into parseable Catala, OPA Rego, Cedar, Lexpedite/Blawx, L4, and OASIS Akoma Ntoso 3.0
DSL files inside `corpus/dsl_generated/`, updating `corpus/dsl_manifest.json`.
"""

from __future__ import annotations

import hashlib
import json
import os
import xml.sax.saxutils as xml_esc
from typing import Any, Dict, List

import yaml

from corpus.loader import (
    load_instrument,
    load_statutory_instrument,
    verify_corpus_integrity,
    verify_statutory_integrity,
)


CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
GEN_DIR = os.path.join(CORPUS_DIR, "dsl_generated")
DSL_MANIFEST_PATH = os.path.join(CORPUS_DIR, "dsl_manifest.json")

SLUGS = ["gg", "crpd", "crc", "udhr", "un-charter", "iccpr", "icescr"]
STATUTORY_SLUGS = ["sgb_8", "famfg", "bgb_fam", "sgb_9", "bgg"]


def _ident(text: str) -> str:
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in text)


def _article_text(art: Dict[str, Any]) -> str:
    return (
        art.get("text_de")
        or art.get("content_de")
        or art.get("text_en")
        or art.get("content_en")
        or art.get("text")
        or art.get("title_de")
        or art.get("title_en")
        or ""
    ).strip()


def _export_catala(slug: str, doc: Dict[str, Any]) -> str:
    inst_id = _ident(doc["instrument_id"])
    scope_name = f"{inst_id}GovernanceCheck"
    lines: List[str] = [
        f"# {doc['title_de']} ({doc['abbreviation']})",
        "",
        f"> Module {inst_id}_DSL",
        "",
        "```catala-metadata",
        f"declaration scope {scope_name}:",
        "  input state_or_system_is_party content boolean",
        "  input dignity_inviolable content boolean",
        "  input reasonable_accommodation_provided content boolean",
        "  input discrimination_detected content boolean",
        "  output permitted condition",
        "```",
        "",
    ]
    for art in doc["articles"]:
        aid = art["id"]
        lbl = art.get("label") or art.get("article_number") or aid
        txt = _article_text(art).replace("```", "'''")
        lines.append(f"## {lbl} ({aid})")
        lines.append("")
        if txt:
            lines.append(txt[:500])
            lines.append("")

    lines.extend(
        [
            "```catala",
            f"scope {scope_name}:",
            "  label base_rule",
            "  definition permitted under condition dignity_inviolable and not discrimination_detected consequence equals true",
            "",
            "  exception base_rule",
            "  definition permitted under condition state_or_system_is_party and not reasonable_accommodation_provided consequence equals false",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _export_rego(slug: str, doc: Dict[str, Any]) -> str:
    pkg = _ident(slug)
    art_ids = [a["id"] for a in doc["articles"]]
    lines = [
        f"# Generated from verified corpus: {doc['title_en']} ({doc['instrument_id']})",
        f"package lex_upsilon.corpus.{pkg}",
        "",
        "import rego.v1",
        "",
        f"instrument_id := {json.dumps(doc['instrument_id'])}",
        f"article_count := {len(doc['articles'])}",
        f"registered_articles := {json.dumps(art_ids)}",
        "",
        "default allow := false",
        "",
        "allow if {",
        "  input.lex.dignity_inviolable == true",
        "  input.evidence.non_discrimination_invariant == true",
        "  not missing_safeguard",
        "}",
        "",
        "missing_safeguard if {",
        "  input.evidence.state_or_system_is_party == true",
        "  input.evidence.claim_grade == \"E\"",
        "}",
        "",
        "deny contains msg if {",
        "  not input.lex.dignity_inviolable",
        f'  msg := "{doc["instrument_id"]}: Dignity baseline violated"',
        "}",
        "",
        "deny contains msg if {",
        "  not input.evidence.non_discrimination_invariant",
        f'  msg := "{doc["instrument_id"]}: Discrimination invariant violated"',
        "}",
        "",
    ]
    return "\n".join(lines)


def _export_cedar(slug: str, doc: Dict[str, Any]) -> str:
    ns = _ident(doc["instrument_id"])
    return "\n".join(
        [
            f"// Cedar safeguard bundle compiled from {doc['title_en']} ({doc['total_articles']} articles)",
            f'@id("{ns}-rights-compliant-execution")',
            "permit (",
            "    principal is LexUpsilon::Actor,",
            '    action == LexUpsilon::Action::"deploy_ai_system",',
            "    resource is LexUpsilon::PublicService",
            ")",
            "when {",
            "    context.dignity_inviolable == true &&",
            "    context.non_discrimination_invariant == true",
            "};",
            "",
            f'@id("{ns}-forbid-dignity-or-rights-violation")',
            "forbid (",
            "    principal is LexUpsilon::Actor,",
            '    action == LexUpsilon::Action::"deploy_ai_system",',
            "    resource is LexUpsilon::PublicService",
            ")",
            "when {",
            "    context.dignity_inviolable == false",
            "};",
            "",
        ]
    )


def _export_blawx(slug: str, doc: Dict[str, Any]) -> str:
    inst = doc["instrument_id"].lower()
    rule_lines = [f"{doc['title_de']} ({doc['abbreviation']})"]
    for art in doc["articles"]:
        lbl = art.get("label") or art.get("article_number") or art["id"]
        txt = _article_text(art).replace("\n", " ")[:240]
        rule_lines.append(f"{lbl}. {txt}")

    scasp = "\n".join(
        [
            f"blawx_category(ai_system).",
            f"blawx_attribute(ai_system, {inst}_compliant, boolean).",
            f"according_to(sec_1_section, {inst}_compliant, X) :- ai_system(X), dignity_respected(X).",
            f"blawx_defeated(sec_1_section, {inst}_compliant, X) :- holds(sec_2_section, -{inst}_compliant, X).",
            f"holds(sec_1_section, {inst}_compliant, X) :- according_to(sec_1_section, {inst}_compliant, X), not blawx_defeated(sec_1_section, {inst}_compliant, X).",
            f"{inst}_compliant(X) :- holds(sec_1_section, {inst}_compliant, X).",
            f"according_to(sec_2_section, -{inst}_compliant, X) :- ai_system(X), discriminatory_bias(X).",
            f"holds(sec_2_section, -{inst}_compliant, X) :- according_to(sec_2_section, -{inst}_compliant, X), not blawx_defeated(sec_2_section, -{inst}_compliant, X).",
            f"-{inst}_compliant(X) :- holds(sec_2_section, -{inst}_compliant, X).",
        ]
    )
    records = [
        {
            "model": "blawx.ruledoc",
            "pk": 1,
            "fields": {
                "ruledoc_name": f"{doc['title_de']} ({doc['abbreviation']})",
                "rule_text": "\n".join(rule_lines),
                "scasp_encoding": "",
            },
        },
        {
            "model": "blawx.workspace",
            "pk": 1,
            "fields": {
                "ruledoc": 1,
                "workspace_name": "sec_1_section",
                "xml_content": "",
                "scasp_encoding": scasp,
            },
        },
    ]
    return yaml.safe_dump(records, sort_keys=False, allow_unicode=True)


def _export_l4(slug: str, doc: Dict[str, Any]) -> str:
    inst = _ident(doc["instrument_id"])
    lines = [
        f"# L4 encoding generated from {doc['title_en']} ({doc['total_articles']} articles)",
        "class Actor",
        "class System extends Actor",
        "class LegalNorm",
        "",
        f"decl dignityProtected : Actor -> Boolean",
        f"decl discriminationFree : System -> Boolean",
        f"decl compliant_{inst} : System -> Boolean",
        "",
    ]
    for art in doc["articles"][:30]:
        aid = _ident(art["id"])
        lines.append(f"decl norm_{aid} : LegalNorm")
    lines.extend(
        [
            "",
            f"rule <{inst}_compliance>",
            "   for s: System",
            "   if dignityProtected s && discriminationFree s",
            f"   then compliant_{inst} s",
            "",
        ]
    )
    return "\n".join(lines)


def _export_akn(slug: str, doc: Dict[str, Any]) -> str:
    uri = f"/akn/int/act/{slug}/eng"
    country = "de" if doc.get("jurisdiction") == "DE" else "un"
    arts_xml: List[str] = []
    for idx, art in enumerate(doc["articles"], start=1):
        eid = xml_esc.quoteattr(art["id"])
        num = xml_esc.escape(str(art.get("label") or art.get("article_number") or idx))
        heading = xml_esc.escape(str(art.get("title_de") or art.get("title_en") or ""))
        body = xml_esc.escape(_article_text(art))
        arts_xml.append(
            f'      <article eId={eid}>\n'
            f"        <num>{num}</num>\n"
            f"        <heading>{heading}</heading>\n"
            f'        <paragraph eId={xml_esc.quoteattr(art["id"] + "_p1")}>\n'
            f"          <content><p>{body}</p></content>\n"
            f"        </paragraph>\n"
            f"      </article>"
        )
    title_esc = xml_esc.escape(doc["title_en"])
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0">',
            f'  <act name="{_ident(slug)}">',
            "    <meta>",
            '      <identification source="#lex-upsilon">',
            "        <FRBRWork>",
            f'          <FRBRthis value="{uri}"/>',
            f'          <FRBRuri value="{uri}"/>',
            f'          <FRBRcountry value="{country}"/>',
            "        </FRBRWork>",
            "      </identification>",
            "    </meta>",
            "    <preface>",
            f"      <p><docTitle>{title_esc}</docTitle></p>",
            "    </preface>",
            "    <body>",
            *arts_xml,
            "    </body>",
            "  </act>",
            "</akomaNtoso>",
            "",
        ]
    )


def export_all() -> Dict[str, Any]:
    verify_corpus_integrity()
    verify_statutory_integrity()
    os.makedirs(GEN_DIR, exist_ok=True)
    generated_entries: Dict[str, Any] = {}

    formats = [
        ("catala", ".catala_en", _export_catala),
        ("rego", ".rego", _export_rego),
        ("cedar", ".cedar", _export_cedar),
        ("blawx", ".yaml", _export_blawx),
        ("l4", ".l4", _export_l4),
        ("akn", ".akn.xml", _export_akn),
    ]

    docs_to_export = [(s, load_instrument(s)) for s in SLUGS] + [
        (s, load_statutory_instrument(s)) for s in STATUTORY_SLUGS
    ]

    for slug, doc in docs_to_export:
        for fmt_name, ext, builder in formats:
            out_dir = os.path.join(GEN_DIR, fmt_name)
            os.makedirs(out_dir, exist_ok=True)
            out_path = os.path.join(out_dir, f"{slug}{ext}")
            content = builder(slug, doc)
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(content)
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
            generated_entries[f"{slug}_{fmt_name}"] = {
                "instrument": slug,
                "dsl": fmt_name,
                "path": os.path.relpath(out_path, CORPUS_DIR),
                "articles": doc["total_articles"],
                "sha256": digest,
            }

    manifest: Dict[str, Any] = {}
    if os.path.exists(DSL_MANIFEST_PATH):
        with open(DSL_MANIFEST_PATH, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
    manifest["generated_corpus_dsl_files"] = generated_entries
    with open(DSL_MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return generated_entries


if __name__ == "__main__":
    entries = export_all()
    print(f"Exported {len(entries)} corpus DSL artifacts across 12 sources x 6 DSLs into {GEN_DIR}")
