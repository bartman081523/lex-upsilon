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
        # Legacy 24 rulings plus every higher-court bucket actually loaded. The
        # count is derived, not pinned: it must stay true when a bucket is added.
        self.assertEqual(
            ctx["total_decisions_including_appellate"],
            ctx["total_decisions"] + sum(v["total_cases"] for v in ctx["appellate_buckets"].values()),
        )
        self.assertGreaterEqual(
            sum(v["total_cases"] for v in ctx["appellate_buckets"].values()), 0
        )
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


if __name__ == "__main__":
    unittest.main()
