"""
Integrity-verified loader for the normalized LEX-℧ legal corpus
(Grundgesetz + UN-BRK + UN-KRK + AEMR + UN-Charta + IPbpR + IPwskR).
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Dict


CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_DIR = os.path.join(CORPUS_DIR, "json")
MANIFEST_PATH = os.path.join(CORPUS_DIR, "manifest.json")
STATUTORY_JSON_DIR = os.path.join(CORPUS_DIR, "statutory_json")
STATUTORY_MANIFEST_PATH = os.path.join(CORPUS_DIR, "statutory_manifest.json")
CASELAW_JSON_DIR = os.path.join(CORPUS_DIR, "caselaw_json")
CASELAW_MANIFEST_PATH = os.path.join(CORPUS_DIR, "caselaw_manifest.json")
APPELLATE_STATUTORY_JSON_DIR = os.path.join(CORPUS_DIR, "appellate_statutory_json")
APPELLATE_STATUTORY_MANIFEST_PATH = os.path.join(CORPUS_DIR, "appellate_statutory_manifest.json")
APPELLATE_CASELAW_JSON_DIR = os.path.join(CORPUS_DIR, "appellate_caselaw_json")
APPELLATE_CASELAW_MANIFEST_PATH = os.path.join(CORPUS_DIR, "appellate_caselaw_manifest.json")
EU_JSON_DIR = os.path.join(CORPUS_DIR, "eu_de_json")
EU_MANIFEST_PATH = os.path.join(CORPUS_DIR, "eu_de_manifest.json")
UN_EXPANDED_JSON_DIR = os.path.join(CORPUS_DIR, "un_expanded_json")
UN_EXPANDED_MANIFEST_PATH = os.path.join(CORPUS_DIR, "un_expanded_manifest.json")
DE_SOCIAL_JSON_DIR = os.path.join(CORPUS_DIR, "de_social_privacy_json")
DE_SOCIAL_MANIFEST_PATH = os.path.join(CORPUS_DIR, "de_social_privacy_manifest.json")
FOBBE_JSON_DIR = os.path.join(CORPUS_DIR, "fobbe_json")
FOBBE_MANIFEST_PATH = os.path.join(CORPUS_DIR, "fobbe_manifest.json")
ECHR_JSON_DIR = os.path.join(CORPUS_DIR, "echr_json")
ECHR_MANIFEST_PATH = os.path.join(CORPUS_DIR, "echr_manifest.json")
SUPPLEMENTAL_JSON_DIR = os.path.join(CORPUS_DIR, "supplemental_json")
SUPPLEMENTAL_MANIFEST_PATH = os.path.join(CORPUS_DIR, "supplemental_manifest.json")

#: Optional overlay for private case material. Empty in a public checkout.
#:
#: The corpus is the law; a case is an application of it. Keeping a case's
#: curated case-law selection in the published tree would publish the selection,
#: so it lives outside it and is layered on only when present. The directory
#: mirrors `corpus/`: `<overlay>/appellate_caselaw_json/*.json` plus
#: `<overlay>/appellate_caselaw_manifest.json`.
CASE_OVERLAY_DIR = os.environ.get(
    "LEX_CASE_OVERLAY",
    os.path.join(os.path.dirname(CORPUS_DIR), "examples_no_upload", "corpus_fall"),
)


class CorpusIntegrityError(Exception):
    """Raised when a normalized JSON corpus file fails SHA-256 verification."""


def _verify_manifest(manifest_path: str, section_key: str = "normalized_json", count_key: str = "total_articles") -> Dict[str, Any]:
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    verified: Dict[str, Any] = {}
    for slug, entry in manifest[section_key].items():
        path = os.path.join(CORPUS_DIR, entry["path"])
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        if digest != entry["sha256"]:
            raise CorpusIntegrityError(
                f"SHA-256 mismatch for {slug} ({path}): expected {entry['sha256']}, got {digest}"
            )
        verified[slug] = {"sha256": digest, count_key: entry[count_key], "path": path}
    return verified


def verify_corpus_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the 7 core constitutional/UN JSON files against manifest.json."""
    return {
        slug: {"sha256": info["sha256"], "total_articles": info["total_articles"]}
        for slug, info in _verify_manifest(MANIFEST_PATH).items()
    }


def verify_statutory_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the German statutory JSON files (SGB VIII, FamFG, BGB Buch 4, SGB IX, BGG)."""
    return {
        slug: {"sha256": info["sha256"], "total_articles": info["total_articles"]}
        for slug, info in _verify_manifest(STATUTORY_MANIFEST_PATH).items()
    }


def verify_caselaw_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the normalized German/EU jurisprudence buckets."""
    if not os.path.exists(CASELAW_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_cases": info["total_cases"]}
        for slug, info in _verify_manifest(
            CASELAW_MANIFEST_PATH, section_key="normalized_caselaw_json", count_key="total_cases"
        ).items()
    }


def verify_appellate_statutory_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the appellate/constitutional statutes (EMRK, SGB I, ZPO, BVerfGG)."""
    if not os.path.exists(APPELLATE_STATUTORY_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_articles": info["total_articles"]}
        for slug, info in _verify_manifest(
            APPELLATE_STATUTORY_MANIFEST_PATH,
            section_key="normalized_json",
            count_key="total_articles",
        ).items()
    }


def _index_case_overlay() -> tuple[Dict[str, Any], Dict[str, Any]]:
    """Load the private case overlay, if this checkout has one.

    Returns `({}, {})` when the overlay is absent, so a public clone composes the
    public corpus only. When present, each bucket is SHA-256-verified against the
    overlay's own manifest before use: a tampered overlay must fail loudly, not
    silently contribute cases.
    """
    manifest_path = os.path.join(CASE_OVERLAY_DIR, "appellate_caselaw_manifest.json")
    if not os.path.exists(manifest_path):
        return {}, {}

    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    buckets: Dict[str, Any] = {}
    cases: Dict[str, Any] = {}
    for slug, entry in manifest.get("normalized_json", {}).items():
        path = os.path.join(CASE_OVERLAY_DIR, entry["path"])
        if not os.path.exists(path):
            raise CorpusIntegrityError(
                f"Case overlay manifest names {entry['path']}, but the file is missing"
            )
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        if digest != entry["sha256"]:
            raise CorpusIntegrityError(
                f"Case overlay SHA-256 mismatch for {slug} ({path}): "
                f"expected {entry['sha256']}, got {digest}"
            )
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        buckets[data["bucket"]] = {
            "total_cases": data["total_cases"],
            "sha256": digest,
            "source": "case_overlay",
        }
        for case in data["cases"]:
            cases[case["id"]] = case
    return buckets, cases


def verify_appellate_caselaw_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the appellate jurisprudence buckets (BVerfG, BGH, EGMR)."""
    if not os.path.exists(APPELLATE_CASELAW_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_cases": info["total_cases"]}
        for slug, info in _verify_manifest(
            APPELLATE_CASELAW_MANIFEST_PATH,
            section_key="normalized_json",
            count_key="total_cases",
        ).items()
    }


def load_appellate_statutory_instrument(slug: str) -> Dict[str, Any]:
    """Load one appellate statute/convention JSON after integrity verification."""
    verify_appellate_statutory_integrity()
    path = os.path.join(APPELLATE_STATUTORY_JSON_DIR, f"{slug}.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_appellate_caselaw_bucket(slug: str) -> Dict[str, Any]:
    """Load one higher-court jurisprudence bucket by slug."""
    verify_appellate_caselaw_integrity()
    path = os.path.join(APPELLATE_CASELAW_JSON_DIR, f"{slug}.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def verify_eu_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the EU fundamental-rights/data-protection acts."""
    if not os.path.exists(EU_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_articles": info["total_articles"]}
        for slug, info in _verify_manifest(EU_MANIFEST_PATH, count_key="total_articles").items()
    }


def verify_un_expanded_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the additional UN treaty instruments."""
    if not os.path.exists(UN_EXPANDED_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_articles": info["total_articles"]}
        for slug, info in _verify_manifest(UN_EXPANDED_MANIFEST_PATH, count_key="total_articles").items()
    }


def verify_de_social_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the German social/privacy/procedure statutes."""
    if not os.path.exists(DE_SOCIAL_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_articles": info["total_articles"]}
        for slug, info in _verify_manifest(DE_SOCIAL_MANIFEST_PATH, count_key="total_articles").items()
    }


def verify_fobbe_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the Sean Fobbe Zenodo indices."""
    if not os.path.exists(FOBBE_MANIFEST_PATH):
        return {}
    with open(FOBBE_MANIFEST_PATH, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    verified: Dict[str, Any] = {}
    for slug, entry in manifest["artifacts"].items():
        path = os.path.join(CORPUS_DIR, entry["path"])
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        if digest != entry["sha256"]:
            raise CorpusIntegrityError(
                f"SHA-256 mismatch for fobbe:{slug} ({path}): expected {entry['sha256']}, got {digest}"
            )
        verified[slug] = {
            "sha256": digest,
            "zenodo_record": entry["zenodo_record"],
            "total_rows": entry.get("total_rows", 0),
            "total_nodes": entry.get("total_nodes", 0),
            "total_edges": entry.get("total_edges", 0),
        }
    return verified


def verify_supplemental_integrity() -> Dict[str, Any]:
    """Verify the SHA-256 digests of the supplemental federal statutes (StPO, RVG, GKG).

    Deliberately a separate manifest: the 16 already-normalized instruments keep
    their published digests untouched, so re-downloading StPO must not re-date
    unrelated corpus files.
    """
    if not os.path.exists(SUPPLEMENTAL_MANIFEST_PATH):
        return {}
    return {
        slug: info
        for slug, info in _verify_manifest(SUPPLEMENTAL_MANIFEST_PATH, count_key="total_articles").items()
    }


def verify_echr_integrity() -> Dict[str, Any]:
    """Verify SHA-256 digests of the ECHR HUDOC caselaw buckets."""
    if not os.path.exists(ECHR_MANIFEST_PATH):
        return {}
    return {
        slug: {"sha256": info["sha256"], "total_cases": info["total_cases"]}
        for slug, info in _verify_manifest(
            ECHR_MANIFEST_PATH, section_key="normalized_caselaw_json", count_key="total_cases"
        ).items()
    }


def load_eu_instrument(slug: str) -> Dict[str, Any]:
    """Load one EU act JSON after integrity verification."""
    verify_eu_integrity()
    with open(os.path.join(EU_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_un_expanded_instrument(slug: str) -> Dict[str, Any]:
    """Load one additional UN treaty JSON after integrity verification."""
    verify_un_expanded_integrity()
    with open(os.path.join(UN_EXPANDED_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_de_social_instrument(slug: str) -> Dict[str, Any]:
    """Load one German social/privacy statute JSON after integrity verification."""
    verify_de_social_integrity()
    with open(os.path.join(DE_SOCIAL_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_fobbe_artifact(slug: str) -> Dict[str, Any]:
    """Load one normalized Sean Fobbe index after integrity verification."""
    verify_fobbe_integrity()
    with open(os.path.join(FOBBE_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_supplemental_instrument(slug: str) -> Dict[str, Any]:
    """Load one supplemental federal statute (StPO, RVG, GKG) after integrity verification."""
    verify_supplemental_integrity()
    path = os.path.join(SUPPLEMENTAL_JSON_DIR, f"{slug}.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_echr_bucket(slug: str) -> Dict[str, Any]:
    """Load one ECHR HUDOC bucket after integrity verification."""
    verify_echr_integrity()
    with open(os.path.join(ECHR_JSON_DIR, f"{slug}.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_instrument(slug: str) -> Dict[str, Any]:
    """Load one core normalized instrument JSON after integrity verification."""""
    verify_corpus_integrity()
    path = os.path.join(JSON_DIR, f"{slug}.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_statutory_instrument(slug: str) -> Dict[str, Any]:
    """Load one German statutory JSON after integrity verification."""
    verify_statutory_integrity()
    path = os.path.join(STATUTORY_JSON_DIR, f"{slug}.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_caselaw_bucket(slug: str) -> Dict[str, Any]:
    """Load one jurisprudence bucket JSON (`bverfg`, `bgh`, `bverwg_bsg`, `appellate_ai_fam`, `bmj_rii_official`)."""
    verify_caselaw_integrity()
    path = os.path.join(CASELAW_JSON_DIR, f"{slug}.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _index_caselaw() -> tuple[Dict[str, Any], Dict[str, Any]]:
    if not os.path.exists(CASELAW_MANIFEST_PATH):
        return {}, {}
    verified = _verify_manifest(
        CASELAW_MANIFEST_PATH, section_key="normalized_caselaw_json", count_key="total_cases"
    )
    buckets: Dict[str, Any] = {}
    cases_by_id: Dict[str, Any] = {}
    for slug, info in verified.items():
        with open(info["path"], "r", encoding="utf-8") as fh:
            data = json.load(fh)
        buckets[data["instrument_id"]] = {
            "abbreviation": data["abbreviation"],
            "title_de": data["title_de"],
            "norm_rank": data["norm_rank"],
            "total_cases": data["total_cases"],
            "sha256": info["sha256"],
        }
        for c in data["cases"]:
            cases_by_id[c["id"]] = c
    return buckets, cases_by_id


def _index_instruments(verified_map: Dict[str, Any]) -> tuple[Dict[str, Any], Dict[str, Any]]:
    instruments: Dict[str, Any] = {}
    articles_by_id: Dict[str, Any] = {}
    for slug, info in verified_map.items():
        with open(info["path"], "r", encoding="utf-8") as fh:
            data = json.load(fh)
        instruments[data["instrument_id"]] = {
            "abbreviation": data["abbreviation"],
            "title_de": data["title_de"],
            "title_en": data["title_en"],
            "norm_rank": data["norm_rank"],
            "total_articles": data["total_articles"],
            "sha256": info["sha256"],
        }
        for art in data["articles"]:
            articles_by_id[art["id"]] = art
    return instruments, articles_by_id


def build_lex_context() -> Dict[str, Any]:
    """Build an indexed, frozen `℧.lex` context dictionary across the 7 core instruments."""
    instruments, articles_by_id = _index_instruments(_verify_manifest(MANIFEST_PATH))
    return {
        "instruments": instruments,
        "articles_by_id": articles_by_id,
        "total_articles": len(articles_by_id),
        "reciprocity_axiom": True,
        "equilibrium_anchor": 0.0,
        "dignity_inviolable": True,
        "child_best_interests_primary": True,
        "disability_reasonable_accommodation": True,
    }


def verify_all_statutory_integrity() -> Dict[str, Any]:
    """Verify every statutory manifest that `build_full_legal_context` composes.

    `build_full_legal_context` reads seven manifests (core, statutory, appellate,
    EU, expanded UN, German social/privacy, supplemental). Tests that recompute its
    total from only three of them would drift on every corpus expansion, so the
    composition is exposed here once instead of being re-derived per test.
    """
    combined: Dict[str, Any] = {}
    combined.update(verify_corpus_integrity())
    combined.update(verify_statutory_integrity())
    combined.update(verify_appellate_statutory_integrity())
    combined.update(verify_eu_integrity())
    combined.update(verify_un_expanded_integrity())
    combined.update(verify_de_social_integrity())
    combined.update(verify_supplemental_integrity())
    return combined


def build_full_legal_context() -> Dict[str, Any]:
    """Build an extended `℧.lex` context spanning core + statutory + appellate +
    EU + expanded UN + German social/privacy + supplemental statutes and all caselaw
    (incl. ECHR)."""
    combined = {**_verify_manifest(MANIFEST_PATH), **_verify_manifest(STATUTORY_MANIFEST_PATH)}
    if os.path.exists(APPELLATE_STATUTORY_MANIFEST_PATH):
        combined.update(
            _verify_manifest(
                APPELLATE_STATUTORY_MANIFEST_PATH,
                section_key="normalized_json",
                count_key="total_articles",
            )
        )
    supplemental_paths = (
        EU_MANIFEST_PATH,
        UN_EXPANDED_MANIFEST_PATH,
        DE_SOCIAL_MANIFEST_PATH,
        SUPPLEMENTAL_MANIFEST_PATH,
    )
    for manifest_path in supplemental_paths:
        if os.path.exists(manifest_path):
            combined.update(_verify_manifest(manifest_path, count_key="total_articles"))
    instruments, articles_by_id = _index_instruments(combined)
    caselaw_buckets, cases_by_id = _index_caselaw()
    appellate_buckets: Dict[str, Any] = {}
    appellate_cases: Dict[str, Any] = {}
    if os.path.exists(APPELLATE_CASELAW_MANIFEST_PATH):
        verified_appellate = _verify_manifest(
            APPELLATE_CASELAW_MANIFEST_PATH,
            section_key="normalized_json",
            count_key="total_cases",
        )
        for slug, info in verified_appellate.items():
            with open(info["path"], "r", encoding="utf-8") as fh:
                data = json.load(fh)
            appellate_buckets[data["bucket"]] = {
                "total_cases": data["total_cases"],
                "sha256": info["sha256"],
            }
            for c in data["cases"]:
                appellate_cases[c["id"]] = c
    all_cases = {**cases_by_id, **appellate_cases}

    # Private overlay: case-curated case law, verified by its own manifest and
    # layered on top of the public corpus. Absent in a public checkout, which is
    # why every read is guarded rather than required.
    overlay_buckets, overlay_cases = _index_case_overlay()
    for slug, info in overlay_buckets.items():
        appellate_buckets.setdefault(slug, info)
    all_cases.update(overlay_cases)

    if os.path.exists(ECHR_MANIFEST_PATH):
        for slug, info in _verify_manifest(
            ECHR_MANIFEST_PATH, section_key="normalized_caselaw_json", count_key="total_cases"
        ).items():
            with open(info["path"], "r", encoding="utf-8") as fh:
                data = json.load(fh)
            appellate_buckets[data["bucket"]] = {
                "total_cases": data["total_cases"],
                "sha256": info["sha256"],
            }
            for c in data["cases"]:
                all_cases[c["id"]] = c
    return {
        "instruments": instruments,
        "articles_by_id": articles_by_id,
        "total_articles": len(articles_by_id),
        "caselaw_buckets": caselaw_buckets,
        "cases_by_id": cases_by_id,
        "all_cases_by_id": all_cases,
        "appellate_buckets": appellate_buckets,
        "total_decisions": len(cases_by_id),
        "total_decisions_including_appellate": len(all_cases),
        "reciprocity_axiom": True,
        "equilibrium_anchor": 0.0,
        "dignity_inviolable": True,
        "separation_of_powers_intact": True,
        "binding_precedent_respected": True,
        "child_best_interests_primary": True,
        "disability_reasonable_accommodation": True,
    }
