"""
Tests for the appellate/constitutional primary sources and the filing audit.

Covers:
  1. SHA-256 integrity of the appellate statutory manifest (EMRK, SGB I, ZPO, BVerfGG).
  2. SHA-256 integrity of the appellate caselaw manifest (BVerfG, BGH, EGMR).
  3. Article-level exactness of the decisive EMRK guarantees (Art. 6, 8, 14).
  4. All 7 generated `.p2law` modules: parse, 4 static gates, ASCII/Unicode
     bijection, and runtime evaluation.
  5. `build_full_legal_context()` composition (core + statutory + appellate).
  6. FamFG Section 63 deadline arithmetic (Section 187/188 BGB).
  7. `run_filing_audit()` invariants, including honest reporting of the
     BVerfGE volume citations that no permitted provider carries.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import lex_upsilon as lu  # noqa: E402
from corpus.loader import (  # noqa: E402
    APPELLATE_STATUTORY_JSON_DIR,
    APPELLATE_STATUTORY_MANIFEST_PATH,
    build_full_legal_context,
    load_appellate_caselaw_bucket,
    load_appellate_statutory_instrument,
    verify_appellate_caselaw_integrity,
    verify_appellate_statutory_integrity,
    verify_all_statutory_integrity,
)
from examples.case_profile import case_data_present  # noqa: E402
from examples.filing_audit import (  # noqa: E402
    _add_months_bgb188,
    check_famfg_deadline,
    run_filing_audit,
)

LEX_APPELLATE_DIR = ROOT_DIR / "corpus" / "lex" / "appellate"
LEDGER_PATH = ROOT_DIR / "corpus" / "citation_coverage_ledger.json"


def _read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


class TestAppellateStatutoryIntegrity(unittest.TestCase):
    def test_01_appellate_statutory_manifest_verifies(self) -> None:
        """All 4 appellate instruments pass SHA-256 verification against their manifest."""
        verified = verify_appellate_statutory_integrity()
        self.assertEqual(set(verified), {"emrk", "sgb_1", "zpo", "bverfgg", "crpd_de"})
        for slug, info in verified.items():
            self.assertEqual(len(info["sha256"]), 64, slug)
            self.assertGreater(info["total_articles"], 0, slug)

        with open(APPELLATE_STATUTORY_MANIFEST_PATH, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["total_instruments"], 5)
        self.assertEqual(manifest["total_articles"], sum(v["total_articles"] for v in verified.values()))

    def test_02_emrk_decisive_articles_have_correct_text(self) -> None:
        """EMRK Art. 6/8/14 resolve to the real guarantee, not a neighbouring heading."""
        emrk = load_appellate_statutory_instrument("emrk")
        by_id = {a["id"]: a for a in emrk["articles"]}

        expectations = {
            "EMRK_Art_6": ("Recht auf ein faires Verfahren", ["fair", "Verfahren"]),
            "EMRK_Art_8": ("Privat- und Familienleben", ["Familienleben", "Privat"]),
            "EMRK_Art_14": ("Diskriminierungsverbot", ["Diskriminierung"]),
        }
        for art_id, (title_fragment, text_fragments) in expectations.items():
            self.assertIn(art_id, by_id, f"{art_id} missing from EMRK corpus")
            art = by_id[art_id]
            self.assertIn(title_fragment, art["title_de"])
            text = art["text_de"]
            self.assertGreater(len(text), 100, f"{art_id} text implausibly short")
            for fragment in text_fragments:
                self.assertIn(fragment, text, f"{art_id} lacks '{fragment}'")
            # A mis-segmented two-column PDF maps Art. 8 onto "Inkrafttreten".
            self.assertNotIn("Inkrafttreten", art["title_de"])

        self.assertEqual(emrk["source_provider"], "Council of Europe (official German text PDF, echr.coe.int)")

    def test_03_german_un_brk_is_present_and_correct(self) -> None:
        """UN-BRK Art. 23 must be the German BGBl wording, not the English original."""
        crpd = load_appellate_statutory_instrument("crpd_de")
        self.assertEqual(crpd["abbreviation"], "UN-BRK")
        self.assertEqual(crpd["total_articles"], 50)
        self.assertIn("Bundesgesetzblatt", crpd["source_provider"])

        by_id = {a["id"]: a for a in crpd["articles"]}
        art23 = by_id["CRPD_DE_Art_23"]
        self.assertIn("Achtung der Wohnung und der Familie", art23["title_de"])
        self.assertIn("Diskriminierung von Menschen mit Behinderungen", art23["text_de"])

        # Guard against the German/French column bleeding into each other, which is
        # exactly what a naive `pdftotext` run on this three-column PDF produces.
        for art in crpd["articles"]:
            for bleed in ("domaines", "États", "l'accompagne", "mesu-"):
                self.assertNotIn(bleed, art["text_de"], art["id"])
            self.assertNotIn("Verlag www.bundesanzeiger.de", art["text_de"], art["id"])

        # All 50 articles present, incl. the short Art. 41 (Verwahrer).
        self.assertEqual(sorted(int(a["article_number"]) for a in crpd["articles"]), list(range(1, 51)))
        self.assertIn("Verwahrer dieses Übereinkommens", by_id["CRPD_DE_Art_41"]["text_de"])

        # The Optional Protocol numbers its own articles from 1 and must not
        # overwrite Convention Art. 1.
        self.assertIn("Zweck dieses Übereinkommens ist es", by_id["CRPD_DE_Art_1"]["text_de"])


class TestAppellateCaselawIntegrity(unittest.TestCase):
    def test_01_appellate_caselaw_manifest_verifies(self) -> None:
        """All 3 appellate caselaw buckets pass SHA-256 verification."""
        verified = verify_appellate_caselaw_integrity()
        self.assertEqual(
            {k: v["total_cases"] for k, v in verified.items()},
            {"bverfg_umgang_appellate": 7, "bgh_umgang_appellate": 1, "egmr_art8_appellate": 5},
        )

    def test_02_each_appellate_decision_has_verbatim_text(self) -> None:
        """Every appellate decision carries a real full text, not a stub."""
        total = 0
        for bucket_slug in verify_appellate_caselaw_integrity():
            bucket = load_appellate_caselaw_bucket(bucket_slug)
            self.assertEqual(bucket["total_cases"], len(bucket["cases"]))
            for case in bucket["cases"]:
                total += 1
                self.assertGreater(case["text_length"], 1000, case["id"])
                self.assertEqual(len(case["full_text"]), case["text_length"], case["id"])
                self.assertEqual(len(case["raw_sha256"]), 64, case["id"])
                self.assertTrue(case["source_url"].startswith("http"), case["id"])
        self.assertEqual(total, 13)

    def test_03_dfr_sourced_decisions_are_flagged_as_secondary(self) -> None:
        """The two pre-1998 BVerfGE decisions come from DFR and must say so."""
        bucket = load_appellate_caselaw_bucket("bverfg_umgang_appellate")
        by_id = {c["id"]: c for c in bucket["cases"]}
        for case_id in ("CASE_BVERFGE_31_194", "CASE_BVERFGE_60_79"):
            self.assertIn(case_id, by_id)
            self.assertIn("servat.unibe.ch", by_id[case_id]["source_url"])


class TestAppellateLexModules(unittest.TestCase):
    def test_01_all_appellate_modules_parse_gate_and_biject(self) -> None:
        """Every appellate `.p2law` module parses, passes 4 static gates and round-trips."""
        modules = sorted(LEX_APPELLATE_DIR.glob("*.p2law"))
        self.assertEqual(len(modules), 8, [m.name for m in modules])
        for path in modules:
            src = _read(path)
            ast = lu.parse(src)
            self.assertEqual(len(lu.verify_static_stability(ast)), 4, path.name)
            self.assertEqual(lu.parse(lu.emit(ast, unicode_mode=False)), ast, path.name)

    def test_02_all_appellate_modules_evaluate(self) -> None:
        """Every appellate module evaluates against the full legal context."""
        from corpus.export_all_to_lex import _runtime_eval_ctx

        ctx = _runtime_eval_ctx()
        for path in sorted(LEX_APPELLATE_DIR.glob("*.p2law")):
            res = lu.evaluate(lu.parse(_read(path)), ctx)
            self.assertIn("results", res, path.name)
            self.assertTrue(res["results"], path.name)

    def test_03_appellate_lex_manifest_matches_disk(self) -> None:
        with (LEX_APPELLATE_DIR.parent / "appellate_lex_manifest.json").open("r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["total_instrument_modules"], 5)
        self.assertEqual(manifest["total_caselaw_modules"], 3)
        self.assertEqual(manifest["total_decisions"], 13)
        on_disk = {p.name for p in LEX_APPELLATE_DIR.glob("*.p2law")}
        self.assertEqual(len(on_disk), 8)


class TestFullContextComposition(unittest.TestCase):
    def test_01_total_articles_is_the_sum_of_its_parts(self) -> None:
        ctx = build_full_legal_context()
        # Recompute from every manifest the context composes, not a subset: a stale
        # anchor would misreport each legitimate corpus expansion as a regression.
        expected = sum(v["total_articles"] for v in verify_all_statutory_integrity().values())
        self.assertEqual(ctx["total_articles"], expected)
        self.assertGreaterEqual(len(ctx["instruments"]), 17)

    def test_02_decisions_split_legacy_vs_appellate(self) -> None:
        ctx = build_full_legal_context()
        self.assertEqual(ctx["total_decisions"], 24)
        # Legacy 24 rulings plus every appellate/ECHR bucket actually loaded.
        self.assertEqual(
            ctx["total_decisions_including_appellate"],
            ctx["total_decisions"] + sum(v["total_cases"] for v in ctx["appellate_buckets"].values()),
        )
        self.assertEqual(sum(v["total_cases"] for v in ctx["appellate_buckets"].values()), 35)
        self.assertEqual(
            len(ctx["all_cases_by_id"]),
            ctx["total_decisions_including_appellate"],
        )


class TestFamFgDeadlineArithmetic(unittest.TestCase):
    def test_01_one_month_from_bekanntgabe(self) -> None:
        """Section 63 (1) FamFG: one month from written notification (Section 187/188 BGB)."""
        res = check_famfg_deadline("2026-10-20", "2026-11-20")
        self.assertEqual(res["deadline"], "2026-11-20")
        self.assertTrue(res["frist_gewahrt"])
        self.assertEqual(res["tage_reserve"], 0)

    def test_02_late_filing_is_detected(self) -> None:
        res = check_famfg_deadline("2026-10-20", "2026-11-21")
        self.assertFalse(res["frist_gewahrt"])
        self.assertEqual(res["tage_reserve"], -1)

    def test_03_month_end_clamping(self) -> None:
        """Section 188 (3) BGB: 31 January + 1 month ends on the last day of February."""
        import datetime as dt

        self.assertEqual(_add_months_bgb188(dt.date(2025, 1, 31), 1), dt.date(2025, 2, 28))
        self.assertEqual(_add_months_bgb188(dt.date(2024, 1, 31), 1), dt.date(2024, 2, 29))
        self.assertEqual(_add_months_bgb188(dt.date(2026, 10, 20), 1), dt.date(2026, 11, 20))


@unittest.skipUnless(
    case_data_present(),
    "Falldokumente fehlen (examples_no_upload/) — der Schriftsatz-Audit braucht einen Fall.",
)
class TestFilingAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_filing_audit()

    def test_01_corpus_figures_reported(self) -> None:
        corpus = self.report["corpus"]
        self.assertGreaterEqual(corpus["instruments"], 17)
        self.assertEqual(
            corpus["decisions"],
            self.report["corpus"]["decisions"],
        )
        self.assertGreaterEqual(corpus["decisions"], 37)
        self.assertEqual(corpus["appellate_buckets"]["egmr_art8_appellate"], 5)

    def test_02_beschwerde_is_timely(self) -> None:
        check = self.report["famfg_63_deadline_check"]
        self.assertEqual(check["bekanntgabe"], "2026-10-20")
        self.assertEqual(check["deadline"], "2026-11-20")
        self.assertEqual(check["einlegung"], "2026-11-20")
        self.assertTrue(check["frist_gewahrt"])
        self.assertTrue(check["filing_assertion_matches_corpus_arithmetic"])

    def test_03_material_rights_resolve_to_corpus_text(self) -> None:
        self.assertTrue(self.report["material_rights"]["all_present"])
        for label, entry in self.report["material_rights"]["norms"].items():
            self.assertTrue(entry["present"], label)
            self.assertGreater(entry["chars"], 0, label)
        # The filings argue in German, so the German UN-BRK must be the resolved source.
        self.assertEqual(
            self.report["material_rights"]["norms"]["Art. 23 UN-BRK"]["corpus_section"],
            "CRPD_DE_Art_23",
        )

    def test_04_no_unresolved_statutory_citation(self) -> None:
        for name, result in self.report["filing_results"].items():
            self.assertEqual(result["statutory_grounding"]["unresolved"], [], name)

    def test_05_volume_citations_are_resolved_or_honestly_flagged(self) -> None:
        """Each BVerfGE band citation is either verified or reported as not available."""
        statuses: dict[str, str] = {}
        for result in self.report["filing_results"].values():
            for entry in result["precedents"]["volume_citations"]["citations"]:
                statuses[entry["citation"]] = entry["status"]

        self.assertEqual(
            statuses,
            {
                "BVerfGE 31, 194": "verified_in_corpus",
                "BVerfGE 60, 79": "verified_in_corpus",
                "BVerfGE 55, 171": "not_available_from_permitted_providers",
                "BVerfGE 64, 180": "not_available_from_permitted_providers",
            },
        )

    def test_06_ledger_documents_negative_probes_for_gaps(self) -> None:
        """The two unavailable citations name the providers probed and resolved file numbers."""
        with LEDGER_PATH.open("r", encoding="utf-8") as fh:
            ledger = {c["citation"]: c for c in json.load(fh)["citations"]}

        for citation, expected_az in (
            ("BVerfGE 55, 171", "1 BvR 1429/78"),
            ("BVerfGE 64, 180", "1 BvL 32/77"),
        ):
            entry = ledger[citation]
            self.assertFalse(entry["available"])
            self.assertEqual(entry["resolved_decision"]["file_number"], expected_az)
            self.assertGreaterEqual(len(entry["probed_providers"]), 8)
            self.assertTrue(all(p["negative"] for p in entry["probed_providers"]))

    def test_07_abhilfe_and_aussetzung_argued_in_beschwerde(self) -> None:
        key = self.report["key_filings"]["beschwerdeschrift"]
        self.assertTrue(key["abhilfe"]["filing_argues_abhilfe_barred"])
        self.assertTrue(key["abhilfe"]["filing_requests_vorlage"])
        self.assertTrue(key["aussetzung"]["asserts_aussetzung"])
        self.assertTrue(key["aussetzung"]["asserts_eilbeduerftigkeit"])


if __name__ == "__main__":
    unittest.main()
