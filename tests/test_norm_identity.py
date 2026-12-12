"""Regressionstests für die Norm-ID-Normalisierung und das Abdeckungsregister.

Diese Tests sichern die Fehler ab, die im Korpus tatsächlich steckten und ohne
Test jederzeit wieder entstehen können:

1. **Whitespace in Norm-IDs.** Der Zitationsscanner ist absichtlich tolerant; ein
   Zeilenumbruch mitten im Gesetzeskürzel erzeugte `SGB\\nVI_Sec_63` neben
   `SGB_VI_Sec_63`. 60 solcher IDs, 53 davon Dubletten einer korrekt
   geschriebenen Norm.
2. **`GG_Sec_*`.** Das Grundgesetz hat Artikel, keine Paragraphen. „§ 103 GG"
   erzeugte eine zweite Kennung für dasselbe Zitat.
3. **Präfix-Verwechslung.** `§ 9 Abs. 4 GGBefG` wurde als Art. 9 GG gelesen — 17
   von 18 Treffern dieses Musters waren falsch.
4. **Unmögliche Artikel.** Das GG endet bei Art. 146.
5. **Namensdivergenz statt Lücke.** `BGB_Sec_1666` liegt als `BGB_FAM_Sec_1666`
   vor; das Register muss das auflösen, ohne eine Lücke zu behaupten.
6. **Sprachfelder lügen nicht.** Englischer Text gehört nicht in `text_de`.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus import build_bverfg_norm_index as normindex  # noqa: E402
from corpus import build_norm_coverage_ledger as ledger  # noqa: E402
from corpus import loader  # noqa: E402


class CanonicalNormIdTest(unittest.TestCase):
    def test_inner_whitespace_is_collapsed(self) -> None:
        self.assertEqual(normindex.canonical_norm_id("SGB\nVI_Sec_63"), "SGB_VI_Sec_63")
        self.assertEqual(normindex.canonical_norm_id("SGB  VI_Sec_1"), "SGB_VI_Sec_1")
        self.assertEqual(normindex.canonical_norm_id("SGB\tXII_Sec_21"), "SGB_XII_Sec_21")

    def test_stray_underscores_are_collapsed(self) -> None:
        self.assertEqual(normindex.canonical_norm_id("SGB ___VIII_Sec_51"), "SGB_VIII_Sec_51")
        self.assertEqual(normindex.canonical_norm_id("SGB__V_Sec_10"), "SGB_V_Sec_10")

    def test_clean_ids_are_left_alone(self) -> None:
        for clean in ("GG_Art_3", "SGB_V_Sec_10", "BGB_Sec_1666", "BVERFGG_Sec_93a"):
            self.assertEqual(normindex.canonical_norm_id(clean), clean)

    def test_no_canonical_id_contains_whitespace(self) -> None:
        for raw in ("SGB\nVI_Sec_63", "SGB ___VIII_Sec_51", "GG Art 3"):
            self.assertNotIn("\n", normindex.canonical_norm_id(raw))
            self.assertNotIn("  ", normindex.canonical_norm_id(raw))


class CitationScanTest(unittest.TestCase):
    def test_paragraph_form_of_the_basic_law_becomes_an_article(self) -> None:
        """„§ 103 GG" ist Art. 103 GG — das GG kennt keine Paragraphen."""
        self.assertEqual(normindex._scan_text("§ 103 Abs. 2 GG"), {"GG_Art_103"})
        self.assertEqual(normindex._scan_text("Art. 103 GG"), {"GG_Art_103"})

    def test_no_gg_section_ids_are_produced(self) -> None:
        for text in ("§ 3 GG", "§ 92 GG", "§ 93c GG", "§ 87a GG"):
            ids = normindex._scan_text(text)
            for norm in ids:
                self.assertFalse(norm.startswith("GG_Sec"), norm)

    def test_statutory_paragraphs_keep_their_section_form(self) -> None:
        self.assertEqual(normindex._scan_text("§ 22 SGB II"), {"SGB_II_Sec_22"})
        self.assertEqual(normindex._scan_text("§ 28 SGB XII"), {"SGB_XII_Sec_28"})
        self.assertEqual(normindex._scan_text("§ 102 StPO"), {"STPO_Sec_102"})

    def test_longer_acronym_is_not_read_as_gg(self) -> None:
        """`GGBefG` beginnt mit `GG`; ohne Wortgrenze wird daraus Art. 9 GG."""
        self.assertEqual(normindex._scan_text("§ 9 Abs. 4 GGBefG"), set())

    def test_bverfgg_is_not_gg(self) -> None:
        self.assertEqual(normindex._scan_text("§ 93c BVerfGG"), {"BVERFGG_Sec_93c"})

    def test_sgg_is_not_gg(self) -> None:
        self.assertEqual(normindex._scan_text("§ 193 Abs. 4 SGG"), {"SGG_Sec_193"})

    def test_impossible_article_numbers_are_rejected(self) -> None:
        """Das GG endet bei Art. 146; höhere Nummern sind Quell- oder Parserfehler."""
        self.assertEqual(normindex._scan_text("§ 349 Abs. 2 GG"), set())
        self.assertEqual(normindex._scan_text("§ 253 Abs. 4 GG"), set())
        self.assertEqual(normindex._scan_text("Art. 147 GG"), set())
        self.assertEqual(normindex._scan_text("Art. 146 GG"), {"GG_Art_146"})

    def test_wrapped_citation_is_still_found(self) -> None:
        text = "Verstoß gegen § 63 SGB\nVI und § 28 SGB XII."
        self.assertEqual(
            normindex._scan_text(text), {"SGB_VI_Sec_63", "SGB_XII_Sec_28"}
        )


class PersistedNormIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        path = os.path.join(
            ROOT_DIR, "corpus", "fobbe_json", "ce_bverfg_normindex.json"
        )
        with open(path, encoding="utf-8") as fh:
            cls.index = json.load(fh)
        cls.norms = cls.index["norm_index"]

    def test_no_defective_ids_remain(self) -> None:
        bad = [n for n in self.norms if "\n" in n or n.startswith("GG_Sec")]
        self.assertEqual(bad, [], f"{len(bad)} defekte Norm-IDs")

    def test_no_gg_section_ids_remain(self) -> None:
        self.assertEqual([n for n in self.norms if n.startswith("GG_Sec")], [])

    def test_duplicate_norm_spellings_are_gone(self) -> None:
        """Gab es eine ID doppelt, darf die Normalform nicht zweimal existieren."""
        canonical = {normindex.canonical_norm_id(n) for n in self.norms}
        self.assertEqual(
            len(canonical), len(self.norms),
            "zwei Norm-IDs fallen auf dieselbe Normalform",
        )

    def test_impossible_article_numbers_are_gone(self) -> None:
        impossible = []
        for norm in self.norms:
            if not norm.startswith("GG_Art_"):
                continue
            suffix = norm.rsplit("_", 1)[-1]
            digits = "".join(ch for ch in suffix if ch.isdigit())
            if digits and int(digits) > normindex._MAX_ARTICLE["GG"]:
                impossible.append(norm)
        self.assertEqual(impossible, [], f"unmögliche GG-Artikel: {impossible}")


class ResolutionTest(unittest.TestCase):
    def test_exact_id_resolves_to_itself(self) -> None:
        present = {"GG_Art_3"}
        self.assertEqual(ledger.resolve("GG_Art_3", present), "GG_Art_3")

    def test_alias_resolves_family_mismatch(self) -> None:
        """BGB Buch 4 liegt als eigenes Instrument vor, nicht als volles BGB."""
        present = {"BGB_FAM_Sec_1666"}
        self.assertEqual(ledger.resolve("BGB_Sec_1666", present), "BGB_FAM_Sec_1666")

    def test_alias_never_invents_a_paragraph(self) -> None:
        present = {"BGB_FAM_Sec_1666"}
        self.assertIsNone(ledger.resolve("BGB_Sec_9999", present))

    def test_alias_does_not_cover_paragraphs_outside_book_four(self) -> None:
        """§ 823 BGB ist Schuldrecht und liegt nicht im Familienrechts-Auszug."""
        present = {"BGB_FAM_Sec_1666"}
        self.assertIsNone(ledger.resolve("BGB_Sec_823", present))

    def test_unknown_family_has_no_alias(self) -> None:
        self.assertIsNone(ledger.resolve("XYZ_Sec_1", {"GG_Art_3"}))


class LanguageFieldTest(unittest.TestCase):
    """Ein Feldname darf nicht über die Sprache lügen."""

    def test_english_treaties_do_not_carry_text_de(self) -> None:
        directory = os.path.join(ROOT_DIR, "corpus", "un_expanded_json")
        for name in sorted(os.listdir(directory)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(directory, name), encoding="utf-8") as fh:
                doc = json.load(fh)
            if doc.get("language") == "de":
                continue
            for article in doc.get("articles", []):
                self.assertNotIn(
                    "text_de", article,
                    f"{name}/{article.get('id')}: englischer Text in text_de",
                )

    def test_german_instruments_declare_their_language(self) -> None:
        path = os.path.join(
            ROOT_DIR, "corpus", "appellate_statutory_json", "emrk.json"
        )
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        self.assertEqual(doc.get("language"), "de")

    def test_language_is_declared_on_every_primary_instrument(self) -> None:
        missing = []
        for directory in ledger.PRIMARY_DIRS:
            if not os.path.isdir(directory):
                continue
            for name in sorted(os.listdir(directory)):
                if not name.endswith(".json") or name == "index.json":
                    continue
                with open(os.path.join(directory, name), encoding="utf-8") as fh:
                    doc = json.load(fh)
                if not isinstance(doc, dict) or "articles" not in doc:
                    continue
                if not doc.get("language"):
                    missing.append(name)
        self.assertEqual(missing, [], f"Instrumente ohne Sprachangabe: {missing}")


class CoverageLedgerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(ledger.OUT_PATH, encoding="utf-8") as fh:
            cls.report = json.load(fh)

    def test_missing_share_is_below_three_percent_of_citations(self) -> None:
        """Vor der Korrektur zeigten 11,3 % aller Zitatstellen ins Leere."""
        self.assertLess(
            self.report["coverage"]["citations_missing_share"], 0.03,
            "zu viele Zitatstellen ohne Volltext",
        )

    def test_ledger_separates_alias_from_missing(self) -> None:
        cov = self.report["coverage"]
        self.assertGreater(cov["resolved_via_alias"], 0)
        self.assertEqual(
            cov["resolved_exact_or_canonical"] + cov["resolved_via_alias"]
            + cov["missing_norms"],
            cov["cited_norms"],
        )

    def test_aliases_are_declared_with_the_direction_cited_to_stored(self) -> None:
        """`BGB` wird zitiert, `BGB_FAM` ist gespeichert — nicht umgekehrt."""
        self.assertEqual(self.report["method"]["aliases"].get("BGB"), "BGB_FAM")

    def test_ledger_does_not_claim_legal_completeness(self) -> None:
        note = self.report["method"]["note"]
        self.assertIn("keine Rechtslage", note)


class SupplementalStatutesTest(unittest.TestCase):
    """StPO, RVG und GKG kamen als separates Manifest hinzu, damit die 16 bereits
    veröffentlichten Instrumente ihre Digests behalten. Der Loader muss sie trotzdem
    verifizieren — sonst wären 844 Paragraphen ungeprüft im Gesamtkontext."""

    EXPECTED = {"stpo": 680, "rvg": 79, "gkg_2004": 85}

    def test_manifest_lists_all_supplemental_instruments(self) -> None:
        verified = loader.verify_supplemental_integrity()
        self.assertEqual(set(verified), set(self.EXPECTED))
        for slug, expected in self.EXPECTED.items():
            self.assertEqual(verified[slug]["total_articles"], expected, f"{slug} Artikelzahl")

    def test_digests_match_without_touching_other_manifests(self) -> None:
        """Die Ergänzung darf die Digests der 16 bestehenden Instrumente nicht ändern."""
        with open(loader.SUPPLEMENTAL_MANIFEST_PATH, encoding="utf-8") as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["total_articles"], sum(self.EXPECTED.values()))
        with open(loader.MANIFEST_PATH, encoding="utf-8") as fh:
            core_manifest = json.load(fh)
        for slug in self.EXPECTED:
            entry = manifest["normalized_json"][slug]
            self.assertEqual(entry["path"], f"supplemental_json/{slug}.json")
            self.assertNotIn(slug, core_manifest["normalized_json"])

    def test_instrument_is_loadable_through_loader(self) -> None:
        doc = loader.load_supplemental_instrument("stpo")
        self.assertEqual(doc["instrument_id"], "STPO")
        self.assertEqual(doc["total_articles"], len(doc["articles"]))

    def test_full_context_contains_supplemental_articles(self) -> None:
        ctx = loader.build_full_legal_context()
        for norm in ("STPO_Sec_152", "RVG_Sec_1", "GKG_Sec_1"):
            self.assertIn(norm, ctx["articles_by_id"], f"{norm} fehlt im Gesamtkontext")
        self.assertEqual(ctx["instruments"]["STPO"]["total_articles"], 680)

    def test_full_context_total_equals_sum_of_verified_manifests(self) -> None:
        """Der Gesamtkontext darf keine Manifest-Quelle stillschweigend auslassen."""
        ctx = loader.build_full_legal_context()
        expected = sum(v["total_articles"] for v in loader.verify_all_statutory_integrity().values())
        self.assertEqual(ctx["total_articles"], expected)

    def test_supplemental_ids_do_not_collide_with_existing_articles(self) -> None:
        ctx = loader.build_full_legal_context()
        supplemental_only = sum(
            doc["total_articles"] for doc in (loader.load_supplemental_instrument(s) for s in self.EXPECTED)
        )
        # 8127 core sections + 501 AO sections added as a general fiscal source.
        self.assertEqual(ctx["total_articles"] - supplemental_only, 8628)


class GrundgesetzArticleSetTest(unittest.TestCase):
    """Das GG kennt keine Paragraphen, und aufgehobene Artikel sind keine Lücke."""

    @classmethod
    def setUpClass(cls) -> None:
        from corpus import fetch_legal_corpus

        cls.gg = fetch_legal_corpus.parse_gg_xml(
            os.path.join(ROOT_DIR, "corpus", "raw", "gg_xml.zip"),
            {"source": "test"},
            {},
        )

    def test_every_article_uses_the_art_convention(self) -> None:
        bad = [a["id"] for a in self.gg["articles"] if "_Art_" not in a["id"]]
        self.assertEqual(bad, [], "GG-Artikel müssen als GG_Art_<n> indexiert sein")

    def test_no_article_number_exceeds_the_last_article(self) -> None:
        over = [a["id"] for a in self.gg["articles"] if int(a["article_number"].rstrip("abcdefghijklmnopqrstuvwxyz") or 0) > 146]
        self.assertEqual(over, [], "Artikel oberhalb 146 existieren im GG nicht")

    def test_repealed_articles_are_kept_empty_not_invented(self) -> None:
        """Art. 49, 59a, 142a sind aufgehoben; sie bleiben leer, ohne Text zu erfinden."""
        by_id = {a["id"]: a for a in self.gg["articles"]}
        for norm in ("GG_Art_49", "GG_Art_59a", "GG_Art_142a"):
            self.assertIn(norm, by_id, f"{norm} fehlt")
            self.assertEqual(by_id[norm]["text"], "", f"{norm} darf keinen Text tragen")

    def test_bundled_repealed_node_is_dropped(self) -> None:
        """`(XXXX) Art 74a und 75` hat keinen Text und wird bewusst nicht indexiert."""
        ids = {a["id"] for a in self.gg["articles"]}
        self.assertNotIn("GG_Art_74a", ids)
        self.assertNotIn("GG_Art_75", ids)
        self.assertEqual(self.gg["total_articles"], 201)


class NormIndexDeterminismTest(unittest.TestCase):
    """Ein Index, der bei jedem Lauf anders aussieht, ist nicht überprüfbar.

    `_scan_text` liefert ein Set; wurde es unsortiert in die Invertierung
    geschrieben, permutierten die Dokumentlisten pro Norm und jede Neuerzeugung
    erzeugte einen Diff ohne Inhaltsänderung. Aufgefallen ist es, weil zwischen
    zwei Läufen ein Eintrag scheinbar verschwand.
    """

    @classmethod
    def setUpClass(cls) -> None:
        with open(
            os.path.join(ROOT_DIR, "corpus", "fobbe_json", "ce_bverfg_normindex.json"),
            encoding="utf-8",
        ) as fh:
            cls.index = json.load(fh)

    def test_document_lists_are_sorted(self) -> None:
        unsorted = [n for n, docs in self.index["norm_index"].items() if docs != sorted(docs)]
        self.assertEqual(unsorted[:5], [], "Dokumentlisten im Normindex sind nicht sortiert")

    def test_norm_index_is_ordered_by_count_then_name(self) -> None:
        items = list(self.index["norm_index"].items())
        expected = sorted(items, key=lambda kv: (-len(kv[1]), kv[0]))
        self.assertEqual([n for n, _ in items], [n for n, _ in expected])

    def test_scan_is_repeatable_and_order_independent(self) -> None:
        text = "§ 103 Abs. 1 GG und § 349 StPO und Art. 8 EMRK und § 9 Abs. 4 GGBefG"
        first = normindex._scan_text(text)
        for _ in range(5):
            self.assertEqual(normindex._scan_text(text), first)


if __name__ == "__main__":
    unittest.main()
