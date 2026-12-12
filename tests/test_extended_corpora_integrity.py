"""Integritäts-Regressionstests für die erweiterten Korpora.

Diese Tests prüfen ausschließlich, was tatsächlich im Arbeitsverzeichnis liegt:
die Manifeste und die daraus geladenen Artikelzahlen. Sie behaupten keine
Vollständigkeit gegenüber den amtlichen Quellen — nur Konsistenz zwischen
Manifest, Dateien und Loader.

Die Zahlen sind bewusst als untere Schranken formuliert, damit ein legitimer
Korpus-Ausbau die Suite nicht rot macht, ein stiller Datenverlust aber schon.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.loader import (  # noqa: E402
    build_full_legal_context,
    load_de_social_instrument,
    load_echr_bucket,
    load_eu_instrument,
    load_fobbe_artifact,
    load_un_expanded_instrument,
    verify_de_social_integrity,
    verify_echr_integrity,
    verify_eu_integrity,
    verify_fobbe_integrity,
    verify_un_expanded_integrity,
)


class ExtendedCorporaIntegrityTest(unittest.TestCase):
    def test_eu_corpus_loads(self) -> None:
        verified = verify_eu_integrity()
        self.assertGreaterEqual(len(verified), 8, "EU-Instrumente fehlen")

        count = 0
        for slug in verified:
            doc = load_eu_instrument(slug)
            self.assertTrue(doc["articles"], f"{slug} ohne Artikel")
            count += len(doc["articles"])
        self.assertGreaterEqual(count, 800, f"nur {count} EU-Artikel geladen")

    def test_eu_fundamental_norms_present(self) -> None:
        for slug, norm in (
            ("eu_grch", "GRCH_Art_8"),
            ("eu_grch", "GRCH_Art_21"),
            ("dsgvo", "DSGVO_Art_22"),
            ("dsgvo", "DSGVO_Art_9"),
            ("eu_ai_act_2024_1689", "EU_AI_ACT_Art_5"),
        ):
            doc = load_eu_instrument(slug)
            ids = {a.get("id") for a in doc["articles"]}
            self.assertIn(norm, ids, f"{norm} fehlt in {slug}")

    def test_un_expanded_corpus_loads(self) -> None:
        verified = verify_un_expanded_integrity()
        self.assertGreaterEqual(len(verified), 9, "UN-Instrumente fehlen")

        count = sum(len(load_un_expanded_instrument(s)["articles"]) for s in verified)
        self.assertGreaterEqual(count, 300, f"nur {count} UN-Artikel geladen")

    def test_un_texts_are_english_only(self) -> None:
        """Die Quelle liefert kein Deutsch. Der Loader darf das nicht verschweigen."""
        doc = load_un_expanded_instrument("iccpr-op1")
        self.assertEqual(doc.get("language"), "en")

    def test_de_social_privacy_corpus_loads(self) -> None:
        verified = verify_de_social_integrity()
        self.assertGreaterEqual(len(verified), 16, "DE-Sozial-/Datenschutzgesetze fehlen")

        count = sum(len(load_de_social_instrument(s)["articles"]) for s in verified)
        self.assertGreaterEqual(count, 3000, f"nur {count} Paragraphen geladen")

    def test_de_social_key_norms_present(self) -> None:
        for slug, norm in (
            ("sgb_2", "SGB_II_Sec_31"),
            ("sgb_2", "SGB_II_Sec_32"),
            ("sgb_10", "SGB_X_Sec_69"),
            ("bdsg_2018", "BDSG_Sec_28"),
            ("ttdsg", "TDDDG_Sec_25"),
        ):
            doc = load_de_social_instrument(slug)
            ids = {a.get("id") for a in doc["articles"]}
            self.assertIn(norm, ids, f"{norm} fehlt in {slug}")

    def test_fobbe_artifacts_load(self) -> None:
        verified = verify_fobbe_integrity()
        self.assertGreaterEqual(len(verified), 5, "Fobbe-Artefakte fehlen")

        index = load_fobbe_artifact("ce_bverfg_normindex")
        self.assertGreaterEqual(index["total_documents"], 9000)
        self.assertGreaterEqual(index["total_distinct_norms"], 2000)
        self.assertIn("norm_index", index)

        # Ein Normindex ohne die Kernnormen wäre ein stiller Parse-Fehler.
        for norm in ("GG_Art_1", "GG_Art_2", "GG_Art_3", "GG_Art_19", "GG_Art_20", "BVERFGG_Sec_93a"):
            self.assertIn(norm, index["norm_index"], f"{norm} fehlt im Normindex")
            self.assertTrue(index["norm_index"][norm], f"{norm} ohne Dokumente")

    def test_fobbe_normindex_sgb_prefixed_norms(self) -> None:
        """SGB II darf nicht als SGB I indiziert werden (Alternation-Reihenfolge)."""
        index = load_fobbe_artifact("ce_bverfg_normindex")
        norms = index["norm_index"]
        self.assertTrue(any(n.startswith("SGB_II_Sec_") for n in norms))
        self.assertTrue(any(n.startswith("SGB_XII_Sec_") for n in norms))
        # Der spezifischere Schlüssel muss existieren, der Fehlschlüssel darf nicht
        # die Nummer des spezifischen Artikels tragen.
        if "SGB_II_Sec_31" in norms:
            sgb1 = set(norms.get("SGB_I_Sec_31", []))
            sgb2 = set(norms.get("SGB_II_Sec_31", []))
            self.assertNotEqual(sgb1, sgb2, "SGB I/II teilen denselben Dokumentvektor")

    def test_echr_buckets_load(self) -> None:
        verified = verify_echr_integrity()
        self.assertGreaterEqual(len(verified), 2, "EGMR-Buckets fehlen")

        for bucket in verified:
            doc = load_echr_bucket(bucket)
            self.assertTrue(doc["cases"], f"{bucket} ohne Fälle")

    def test_echr_cases_are_deduplicated(self) -> None:
        doc = load_echr_bucket("echr_art8_datenschutz")
        appnos = [c.get("appno") for c in doc["cases"] if c.get("appno")]
        self.assertEqual(len(appnos), len(set(appnos)), "EGMR-Fälle nicht dedupliziert")

    def test_full_context_counts(self) -> None:
        ctx = build_full_legal_context()
        self.assertGreaterEqual(len(ctx["instruments"]), 50)
        self.assertGreaterEqual(ctx["total_articles"], 7400)
        # 24 legacy rulings plus the higher-court buckets actually loaded. If a
        # bucket is added or removed, the total follows; the floor guards against
        # an accidental empty corpus, not against a curated selection.
        self.assertGreaterEqual(ctx["total_decisions_including_appellate"], 24)
        self.assertIn("articles_by_id", ctx)

    def test_full_context_contains_extended_corpus(self) -> None:
        ctx = build_full_legal_context()
        by_id = ctx["articles_by_id"]
        for norm in ("GG_Art_1", "GRCH_Art_8", "DSGVO_Art_22", "SGB_II_Sec_31", "SGB_X_Sec_69"):
            self.assertIn(norm, by_id, f"{norm} fehlt im Gesamtkontext")


if __name__ == "__main__":
    unittest.main()
