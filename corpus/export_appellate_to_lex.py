"""
Export the appellate primary sources (EMRK, SGB I, ZPO, BVerfGG + 13 appellate
decisions from BVerfG, BGH and EGMR) into LEX-Upsilon `.p2law` modules.

Verifies every generated module with:
  - `verify_static_stability` (4 static gates)
  - ASCII/Unicode AST bijection (Gate 1)
  - Runtime evaluation against the full legal context
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict

CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CORPUS_DIR)
sys.path.insert(0, ROOT_DIR)

from corpus.export_all_to_lex import (  # noqa: E402
    LEX_DIR,
    _runtime_eval_ctx,
    _safe_ident,
    _verify_and_write,
    build_single_caselaw_bucket_p2law,
    build_single_instrument_p2law,
)
from corpus.loader import (  # noqa: E402
    APPELLATE_CASELAW_JSON_DIR,
    APPELLATE_CASELAW_MANIFEST_PATH,
    APPELLATE_STATUTORY_JSON_DIR,
    APPELLATE_STATUTORY_MANIFEST_PATH,
)

APPELLATE_LEX_DIR = os.path.join(LEX_DIR, "appellate")
APPELLATE_LEX_MANIFEST_PATH = os.path.join(LEX_DIR, "appellate_lex_manifest.json")


def _read_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def export_appellate_to_lex() -> Dict[str, Any]:
    os.makedirs(APPELLATE_LEX_DIR, exist_ok=True)
    stat_manifest = _read_json(APPELLATE_STATUTORY_MANIFEST_PATH)["normalized_json"]
    case_manifest = _read_json(APPELLATE_CASELAW_MANIFEST_PATH)["normalized_json"]
    eval_ctx = _runtime_eval_ctx()

    outputs: Dict[str, Any] = {"instruments": {}, "caselaw": {}}
    total_norms = 0
    total_cases = 0

    for slug, info in stat_manifest.items():
        data = _read_json(os.path.join(CORPUS_DIR, info["path"]))
        src = build_single_instrument_p2law(slug, data, info, is_statutory=True)
        out = os.path.join(APPELLATE_LEX_DIR, f"instrument_{slug}.p2law")
        meta = _verify_and_write(out, src, run_eval=True, eval_ctx=eval_ctx)
        meta["instrument_id"] = data["instrument_id"]
        meta["total_articles"] = data["total_articles"]
        outputs["instruments"][slug] = meta
        total_norms += data["total_articles"]

    for slug, info in case_manifest.items():
        data = _read_json(os.path.join(CORPUS_DIR, info["path"]))
        # `build_single_caselaw_bucket_p2law` expects instrument_id/abbreviation/title_de metadata
        data = {
            **data,
            "instrument_id": data["bucket"],
            "abbreviation": data["bucket"],
            "title_de": {
                "bverfg_umgang_appellate": "BVerfG Rechtsprechung Umgangsrecht & Art. 6 GG (Appellationsinstanz)",
                "bgh_umgang_appellate": "BGH Rechtsprechung Umgangsrecht (Konkretisierungsgebot)",
                "egmr_art8_appellate": "EGMR Rechtsprechung Art. 8 EMRK (Umgangs- und Familienleben)",
            }.get(data["bucket"], data["bucket"]),
        }
        src = build_single_caselaw_bucket_p2law(slug, data, info)
        out = os.path.join(APPELLATE_LEX_DIR, f"caselaw_{slug}.p2law")
        meta = _verify_and_write(out, src, run_eval=True, eval_ctx=eval_ctx)
        meta["total_cases"] = data["total_cases"]
        outputs["caselaw"][slug] = meta
        total_cases += data["total_cases"]

    manifest = {
        "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "total_instrument_modules": len(outputs["instruments"]),
        "total_caselaw_modules": len(outputs["caselaw"]),
        "total_norms": total_norms,
        "total_decisions": total_cases,
        "modules": outputs,
    }
    with open(APPELLATE_LEX_MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


def main() -> None:
    manifest = export_appellate_to_lex()
    print(
        json.dumps(
            {
                "instrument_modules": manifest["total_instrument_modules"],
                "caselaw_modules": manifest["total_caselaw_modules"],
                "total_norms": manifest["total_norms"],
                "total_decisions": manifest["total_decisions"],
                "all_runtime_ok": all(
                    m["runtime_eval_ok"] for m in manifest["modules"]["instruments"].values()
                )
                and all(m["runtime_eval_ok"] for m in manifest["modules"]["caselaw"].values()),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
