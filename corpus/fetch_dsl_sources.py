"""
Download authentic upstream DSL files from official/established GitHub repositories
across Catala, OPA Rego (EU AI Act & AI governance), Cedar, L4, Akoma Ntoso,
and LegalRuleML, and record SHA-256 provenance in corpus/dsl_manifest.json.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import urllib.request
from typing import Any, Dict, List


CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
DSL_RAW_DIR = os.path.join(CORPUS_DIR, "dsl_raw")
DSL_MANIFEST_PATH = os.path.join(CORPUS_DIR, "dsl_manifest.json")


UPSTREAM_DSL_SOURCES: List[Dict[str, str]] = [
    # --- Catala (.catala_en / .catala_fr) ---
    {
        "id": "catala_us_tax_132",
        "dsl": "catala",
        "repo": "CatalaLang/catala-examples",
        "url": "https://raw.githubusercontent.com/CatalaLang/catala-examples/master/us_tax_code/section_132.catala_en",
        "dest": "catala/section_132.catala_en",
        "domain": "Statutory employee fringe benefits (US IRC §132)",
    },
    {
        "id": "catala_us_tax_121",
        "dsl": "catala",
        "repo": "CatalaLang/catala-examples",
        "url": "https://raw.githubusercontent.com/CatalaLang/catala-examples/master/us_tax_code/section_121.catala_en",
        "dest": "catala/section_121.catala_en",
        "domain": "Statutory exclusion of gain from principal residence (US IRC §121)",
    },
    {
        "id": "catala_nsw_art_union",
        "dsl": "catala",
        "repo": "CatalaLang/catala-examples",
        "url": "https://raw.githubusercontent.com/CatalaLang/catala-examples/master/NSW_community_gaming/nsw_art_union.catala_en",
        "dest": "catala/nsw_art_union.catala_en",
        "domain": "NSW Community Gaming Act regulation",
    },
    {
        "id": "catala_fr_alloc_L",
        "dsl": "catala",
        "repo": "CatalaLang/catala-examples",
        "url": "https://raw.githubusercontent.com/CatalaLang/catala-examples/master/allocations_familiales/securite_sociale_L.catala_fr",
        "dest": "catala/securite_sociale_L.catala_fr",
        "domain": "Code de la sécurité sociale (French family allowances)",
    },
    {
        "id": "catala_fr_logement_L",
        "dsl": "catala",
        "repo": "CatalaLang/catala-examples",
        "url": "https://raw.githubusercontent.com/CatalaLang/catala-examples/master/aides_logement/code_construction_legislatif.catala_fr",
        "dest": "catala/code_construction_legislatif.catala_fr",
        "domain": "Code de la construction et de l'habitation (French housing aid)",
    },
    # --- OPA Rego (.rego) for AI Governance & EU AI Act ---
    {
        "id": "rego_gopal_eu_fairness",
        "dsl": "rego",
        "repo": "Principled-Evolution/gopal",
        "url": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/international/eu_ai_act/v1/eu_fairness/eu_fairness.rego",
        "dest": "rego/gopal_eu_fairness.rego",
        "domain": "EU AI Act fairness (Art. 10 & 15)",
    },
    {
        "id": "rego_gopal_training_data",
        "dsl": "rego",
        "repo": "Principled-Evolution/gopal",
        "url": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/international/eu_ai_act/v1/data_governance/training_data.rego",
        "dest": "rego/gopal_training_data.rego",
        "domain": "EU AI Act training data governance (Art. 10)",
    },
    {
        "id": "rego_gopal_record_keeping",
        "dsl": "rego",
        "repo": "Principled-Evolution/gopal",
        "url": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/international/eu_ai_act/v1/documentation/record_keeping.rego",
        "dest": "rego/gopal_record_keeping.rego",
        "domain": "EU AI Act record keeping (Art. 12)",
    },
    {
        "id": "rego_gopal_accountability",
        "dsl": "rego",
        "repo": "Principled-Evolution/gopal",
        "url": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/global/v1/accountability/accountability.rego",
        "dest": "rego/gopal_accountability.rego",
        "domain": "Global AI accountability policy",
    },
    {
        "id": "rego_gopal_transparency",
        "dsl": "rego",
        "repo": "Principled-Evolution/gopal",
        "url": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/global/v1/transparency/transparency.rego",
        "dest": "rego/gopal_transparency.rego",
        "domain": "Global AI transparency policy",
    },
    {
        "id": "rego_gopal_hitl_grading",
        "dsl": "rego",
        "repo": "Principled-Evolution/gopal",
        "url": "https://raw.githubusercontent.com/Principled-Evolution/gopal/main/industry_specific/education/v1/assessment_and_evaluation/human_in_the_loop_grading.rego",
        "dest": "rego/gopal_hitl_grading.rego",
        "domain": "Education human-in-the-loop AI assessment",
    },
    {
        "id": "rego_euaiact_classification",
        "dsl": "rego",
        "repo": "organicmom/eu-ai-act-rego",
        "url": "https://raw.githubusercontent.com/organicmom/eu-ai-act-rego/main/policies/eu_ai_act/classification.rego",
        "dest": "rego/euaiact_classification.rego",
        "domain": "EU AI Act risk classification (Title II/III)",
    },
    {
        "id": "rego_euaiact_art9",
        "dsl": "rego",
        "repo": "organicmom/eu-ai-act-rego",
        "url": "https://raw.githubusercontent.com/organicmom/eu-ai-act-rego/main/policies/eu_ai_act/article9_risk_management.rego",
        "dest": "rego/euaiact_article9_risk_management.rego",
        "domain": "EU AI Act Art. 9 risk management",
    },
    {
        "id": "rego_euaiact_art10",
        "dsl": "rego",
        "repo": "organicmom/eu-ai-act-rego",
        "url": "https://raw.githubusercontent.com/organicmom/eu-ai-act-rego/main/policies/eu_ai_act/article10_data_governance.rego",
        "dest": "rego/euaiact_article10_data_governance.rego",
        "domain": "EU AI Act Art. 10 data governance",
    },
    {
        "id": "rego_euaiact_art13_50",
        "dsl": "rego",
        "repo": "organicmom/eu-ai-act-rego",
        "url": "https://raw.githubusercontent.com/organicmom/eu-ai-act-rego/main/policies/eu_ai_act/article13_50_transparency.rego",
        "dest": "rego/euaiact_article13_50_transparency.rego",
        "domain": "EU AI Act Art. 13 & 50 transparency",
    },
    {
        "id": "rego_euaiact_art14",
        "dsl": "rego",
        "repo": "organicmom/eu-ai-act-rego",
        "url": "https://raw.githubusercontent.com/organicmom/eu-ai-act-rego/main/policies/eu_ai_act/article14_human_oversight.rego",
        "dest": "rego/euaiact_article14_human_oversight.rego",
        "domain": "EU AI Act Art. 14 human oversight",
    },
    # --- Cedar (.cedar) for Agent Authorization ---
    {
        "id": "cedar_forbid_alice",
        "dsl": "cedar",
        "repo": "cedar-policy/cedar-for-agents",
        "url": "https://raw.githubusercontent.com/cedar-policy/cedar-for-agents/main/js/cedar-analysis-mcp-server/mcp/src/sample/forbid_alice.cedar",
        "dest": "cedar/forbid_alice.cedar",
        "domain": "Cedar deny-overrides policy sample",
    },
    {
        "id": "cedar_current_policies",
        "dsl": "cedar",
        "repo": "cedar-policy/cedar-for-agents",
        "url": "https://raw.githubusercontent.com/cedar-policy/cedar-for-agents/main/js/cedar-analysis-mcp-server/mcp/src/sample/current_policies.cedar",
        "dest": "cedar/current_policies.cedar",
        "domain": "Cedar agent authorization policy bundle",
    },
    {
        "id": "cedar_new_policy",
        "dsl": "cedar",
        "repo": "cedar-policy/cedar-for-agents",
        "url": "https://raw.githubusercontent.com/cedar-policy/cedar-for-agents/main/js/cedar-analysis-mcp-server/mcp/src/sample/new_policy.cedar",
        "dest": "cedar/new_policy.cedar",
        "domain": "Cedar candidate agent policy",
    },
    # --- L4 (.l4) Computational Law ---
    {
        "id": "l4_child_residence",
        "dsl": "l4",
        "repo": "smucclaw/baby-l4",
        "url": "https://raw.githubusercontent.com/smucclaw/baby-l4/main/l4/child_residence.l4",
        "dest": "l4/child_residence.l4",
        "domain": "Child residence & parental care formalization in L4",
    },
    {
        "id": "l4_prelude",
        "dsl": "l4",
        "repo": "smucclaw/baby-l4",
        "url": "https://raw.githubusercontent.com/smucclaw/baby-l4/main/l4/Prelude.l4",
        "dest": "l4/Prelude.l4",
        "domain": "Baby-L4 standard prelude",
    },
    # --- OASIS Akoma Ntoso 3.0 XML ---
    {
        "id": "akn_eu_com_2013_0619",
        "dsl": "akn",
        "repo": "oasis-open/legaldocml-akomantoso",
        "url": "https://raw.githubusercontent.com/oasis-open/legaldocml-akomantoso/master/csprd02-part2-specs/csprd02-part2-specs-examples/eu_COM(2013)0619_EN-8.xml",
        "dest": "akn/eu_COM_2013_0619.xml",
        "domain": "EU Commission COM(2013)0619 in Akoma Ntoso 3.0",
    },
    {
        "id": "akn_uk_pga_2014_27",
        "dsl": "akn",
        "repo": "oasis-open/legaldocml-akomantoso",
        "url": "https://raw.githubusercontent.com/oasis-open/legaldocml-akomantoso/master/csprd02-part2-specs/csprd02-part2-specs-examples/uk_pga-2014-27-enacted-data.xml",
        "dest": "akn/uk_pga_2014_27.xml",
        "domain": "UK Public General Act 2014 c. 27 in Akoma Ntoso 3.0",
    },
    # --- LegalRuleML XML (GDPR) ---
    {
        "id": "lrml_gdpr_dapreco",
        "dsl": "legalruleml",
        "repo": "dapreco/daprecokb",
        "url": "https://raw.githubusercontent.com/dapreco/daprecokb/master/gdpr/rioKB_GDPR.xml",
        "dest": "legalruleml/rioKB_GDPR.xml",
        "domain": "EU GDPR LegalRuleML knowledge base (DAPRECO)",
    },
    # --- Lexpedite/blawx (.yaml with Blockly XML + s(CASP) defeasible logic) ---
    {
        "id": "blawx_bird",
        "dsl": "blawx",
        "repo": "Lexpedite/blawx",
        "url": "https://raw.githubusercontent.com/Lexpedite/blawx/main/blawx/static/blawx/examples/bird.yaml",
        "dest": "blawx/bird.yaml",
        "domain": "Blawx defeasible reasoning & exception override benchmark (New Bird Act)",
    },
    {
        "id": "blawx_beard_tax",
        "dsl": "blawx",
        "repo": "Lexpedite/blawx",
        "url": "https://raw.githubusercontent.com/Lexpedite/blawx/main/blawx/static/blawx/examples/beard_tax.yaml",
        "dest": "blawx/beard_tax.yaml",
        "domain": "Blawx Beard Tax Act defeasible rules + test cases",
    },
    {
        "id": "blawx_oasa",
        "dsl": "blawx",
        "repo": "Lexpedite/blawx",
        "url": "https://raw.githubusercontent.com/Lexpedite/blawx/main/blawx/static/blawx/examples/oasa.yaml",
        "dest": "blawx/oasa.yaml",
        "domain": "Old Age Security Act (OASA) eligibility in Blawx/s(CASP)",
    },
    {
        "id": "blawx_r34",
        "dsl": "blawx",
        "repo": "Lexpedite/blawx",
        "url": "https://raw.githubusercontent.com/Lexpedite/blawx/main/blawx/static/blawx/examples/r34.yaml",
        "dest": "blawx/r34.yaml",
        "domain": "Singapore Legal Profession Rule 34 in Blawx",
    },
    {
        "id": "blawx_logical_constraints",
        "dsl": "blawx",
        "repo": "Lexpedite/blawx",
        "url": "https://raw.githubusercontent.com/Lexpedite/blawx/main/blawx/static/blawx/examples/logical_constraints.yaml",
        "dest": "blawx/logical_constraints.yaml",
        "domain": "Blawx s(CASP) logical constraints & contradiction guards",
    },
    # --- Lexpedite/clean (.clean Akoma Ntoso source syntax) ---
    {
        "id": "clean_r34",
        "dsl": "clean",
        "repo": "Lexpedite/clean",
        "url": "https://raw.githubusercontent.com/Lexpedite/clean/main/clean/tests/r34.clean",
        "dest": "clean/r34.clean",
        "domain": "CLEAN legal statute markup for Rule 34",
    },
    {
        "id": "clean_rps",
        "dsl": "clean",
        "repo": "Lexpedite/clean",
        "url": "https://raw.githubusercontent.com/Lexpedite/clean/main/clean/tests/rps.clean",
        "dest": "clean/rps.clean",
        "domain": "CLEAN statutory rules benchmark (Rock Paper Scissors)",
    },
]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_all() -> Dict[str, Any]:
    os.makedirs(DSL_RAW_DIR, exist_ok=True)
    manifest: Dict[str, Any] = {
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "upstream_dsl_files": {},
        "generated_corpus_dsl_files": {},
        "note": (
            "Upstream repositories do not publish Catala/Rego/Cedar/L4 encodings for "
            "GG/CRPD/CRC/UDHR/UN-Charter/ICCPR/ICESCR; therefore `dsl_raw/` holds authentic "
            "upstream DSL files across all 6 DSL families, while `dsl_generated/` holds "
            "deterministic encodings compiled from the SHA-256-verified `corpus/json/` texts."
        ),
    }

    for entry in UPSTREAM_DSL_SOURCES:
        out_path = os.path.join(DSL_RAW_DIR, entry["dest"])
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        req = urllib.request.Request(entry["url"], headers={"User-Agent": "lex-upsilon-dsl/1.0"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read()
        with open(out_path, "wb") as fh:
            fh.write(raw)
        manifest["upstream_dsl_files"][entry["id"]] = {
            "dsl": entry["dsl"],
            "repo": entry["repo"],
            "url": entry["url"],
            "path": os.path.join("dsl_raw", entry["dest"]),
            "bytes": len(raw),
            "sha256": _sha256_bytes(raw),
            "domain": entry["domain"],
        }

    with open(DSL_MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


if __name__ == "__main__":
    result = fetch_all()
    print(f"Downloaded {len(result['upstream_dsl_files'])} upstream DSL artifacts into {DSL_RAW_DIR}")
