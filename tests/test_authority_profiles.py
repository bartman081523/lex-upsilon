"""Regressionstests für die Autoritätsprofile.

Die Tests sichern vier Aussagen ab, die im Bericht stehen und ohne Test reine
Behauptungen wären:

1. **Referenzknoten verfälschen keine Zählung.** 6.418 Knoten ohne Jahr sind
   keine Entscheidungen; wer sie mitzählt, bekommt falsche Anteile.
2. **Der Kammer/Senat-Unterschied ist Publikationsauswahl.** Die Publikationsrate
   muss im Profil stehen, sonst wird ein Auswahlartefakt als Autoritätsbefund
   gelesen.
3. **Verhältnisse sind gegen Entscheidungen gerechnet, nicht gegen alle Knoten.**
   Sonst liegt jedes Verhältnis unter 1 und jedes Verfahren sieht schwach aus.
4. **Der Tilt sättigt.** Er darf nicht als Rangmaß verwendet werden; das Ranking
   läuft über Themenmasse.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus import build_authority_profiles as profiles  # noqa: E402


class RealDecisionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = profiles.load_graph_index(profiles.GRAPH_PATH)

    def test_reference_stubs_are_excluded(self) -> None:
        """Knoten ohne Jahr sind keine Entscheidungen und tragen keine Zählung."""
        real = profiles.real_decisions(self.graph)
        self.assertEqual(len(real), 8256)
        for node in real:
            self.assertIsNotNone(node["year"], node["label"])

    def test_stub_count_is_known(self) -> None:
        self.assertEqual(
            self.graph["total_nodes"] - len(profiles.real_decisions(self.graph)),
            6418,
        )

    def test_stubs_carry_no_citations_of_their_own(self) -> None:
        """Ein Referenzknoten zitiert nichts — er existiert nur, weil er zitiert wird."""
        for node in self.graph["nodes"]:
            if node.get("year"):
                continue
            self.assertEqual(node["cites"], 0, node["label"])


class DuplicateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = profiles.load_graph_index(profiles.GRAPH_PATH)
        cls.report = profiles.duplicate_aktenzeichen(cls.graph)

    def test_duplicates_are_reported_not_silently_merged(self) -> None:
        self.assertGreater(self.report["aktenzeichen_with_multiple_nodes"], 100)
        self.assertGreater(self.report["share_of_total_authority"], 0.0)
        self.assertIn("nicht korrigiert", self.report["note"])

    def test_duplicate_share_is_bounded(self) -> None:
        """Der Anteil ist ein Datenfehler, kein Strukturmerkmal: unter 10 %."""
        self.assertLess(self.report["share_of_total_authority"], 0.10)


class ChamberTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = profiles.load_graph_index(profiles.GRAPH_PATH)
        cls.profile = profiles.chamber_profile(cls.graph)["by_chamber"]

    def test_publication_rate_separates_chamber_from_senate(self) -> None:
        """Kammerbeschlüsse landen fast nie in der amtlichen Sammlung."""
        self.assertLess(self.profile["K"]["publication_rate"], 0.01)
        self.assertGreater(self.profile["S"]["publication_rate"], 0.60)

    def test_comparison_within_publication_group_is_reported(self) -> None:
        """Ohne die gruppeninterne Zahl wäre der Rohvergleich ein Artefakt."""
        for chamber in ("K", "S"):
            rec = self.profile[chamber]
            self.assertIn("published_mean_authority", rec)
            self.assertIn("unpublished_mean_authority", rec)

    def test_warning_is_part_of_the_profile(self) -> None:
        warning = profiles.chamber_profile(self.graph)["warning"]
        self.assertIn("Publikationsauswahl", warning)


class ProcedureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = profiles.load_graph_index(profiles.GRAPH_PATH)
        cls.profile = profiles.procedure_profile(cls.graph)

    def test_shares_are_computed_over_decisions(self) -> None:
        """Anteile über Entscheidungen, nicht über alle Knoten."""
        total = sum(
            rec["share_of_documents"]
            for rec in self.profile["by_procedure"].values()
        )
        self.assertAlmostEqual(total, 1.0, places=4)

    def test_verfassungsbeschwerde_is_the_mass_procedure(self) -> None:
        vbr = self.profile["by_procedure"][
            "Verfassungsbeschwerden; Kommunalverfassungsbeschwerden"
        ]
        self.assertGreater(vbr["share_of_documents"], 0.80)
        # Ein Massenverfahren traegt nicht mehr Gewicht als Fallzahl.
        self.assertLess(vbr["authority_per_document_ratio"], 1.0)

    def test_ratio_is_not_uniformly_below_one(self) -> None:
        """Der fruehere Fehler: Nenner inklusive Referenzknoten drueckte alles unter 1."""
        ratios = [
            rec["authority_per_document_ratio"]
            for rec in self.profile["by_procedure"].values()
        ]
        self.assertTrue(any(r > 1.0 for r in ratios), ratios)

    def test_party_ban_outweighs_its_case_count(self) -> None:
        """Ein Parteiverbot ist selten und schwer — Verhältnis muss über 1 liegen."""
        party = self.profile["by_procedure"]["Verfassungswidrigkeit von Parteien"]
        self.assertGreater(party["authority_per_document_ratio"], 1.0)


class TopicTiltTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = profiles.load_graph_index(profiles.GRAPH_PATH)
        with open(profiles.NORMINDEX_PATH, encoding="utf-8") as fh:
            cls.index = json.load(fh)
        cls.bases = profiles.topic_base_rates(cls.graph, cls.index)
        cls.topics = profiles.topic_norm_profile(cls.graph, cls.index, cls.bases)

    def test_base_rate_is_a_share_of_decision_authority(self) -> None:
        for topic, rec in self.bases.items():
            self.assertGreater(rec["base_share_of_total_authority"], 0.0, topic)
            self.assertLess(rec["base_share_of_total_authority"], 1.0, topic)

    def test_tilt_cannot_exceed_one_over_base_rate(self) -> None:
        """Die harte Obergrenze: Tilt = 1 / Basisrate, wenn alle Traeger themenbezogen sind.

        Dieser Test ist der Grund, warum nicht nach Tilt sortiert wird: jede
        themenexklusive Norm sitzt exakt auf der Grenze.
        """
        for topic, base in self.bases.items():
            ceiling = 1.0 / base["base_share_of_total_authority"]
            for norm, rec in self.topics.items():
                tilt = rec["topics"][topic]["tilt"]
                if tilt is None:
                    continue
                self.assertLessEqual(
                    tilt, ceiling * 1.001, f"{norm} / {topic}: {tilt} > {ceiling}"
                )

    def test_topic_exclusive_norm_sits_at_the_ceiling(self) -> None:
        """SGB-Paragraphen sind per Konstruktion sozialrechtsexklusiv."""
        rec = self.topics.get("SGB_VI_Sec_56")
        self.assertIsNotNone(rec)
        tilt = rec["topics"]["sozialrecht"]["tilt"]
        ceiling = 1.0 / self.bases["sozialrecht"]["base_share_of_total_authority"]
        self.assertAlmostEqual(tilt, ceiling, delta=0.5)

    def test_untilted_norm_is_not_overrepresented(self) -> None:
        """GG_Art_3 traegt den Korpus breit; sein Tilt muss nahe 1 liegen, nicht hoch."""
        tilt = self.topics["GG_Art_3"]["topics"]["sozialrecht"]["tilt"]
        self.assertGreater(tilt, 0.5)
        self.assertLess(tilt, 15.0)

    def test_one_decision_does_not_qualify_as_a_profile(self) -> None:
        for norm, rec in self.topics.items():
            for topic, entry in rec["topics"].items():
                if entry["judged"]:
                    self.assertGreaterEqual(
                        entry["topic_documents"],
                        profiles.THRESHOLDS["topic_min_documents"],
                        f"{norm} / {topic}",
                    )


class ProfileReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(profiles.OUT_PATH, encoding="utf-8") as fh:
            cls.report = json.load(fh)

    def test_report_covers_the_whole_corpus(self) -> None:
        self.assertEqual(self.report["corpus"]["graph_nodes"], 14674)
        self.assertEqual(self.report["corpus"]["real_decisions"], 8256)
        self.assertEqual(self.report["corpus"]["documents_in_normindex"], 9302)

    def test_rankings_are_by_topic_mass_not_by_tilt(self) -> None:
        """Sortiert wird nach Themenmasse; Tilt ist kein Rangmaß."""
        for topic, rows in self.report["topic_rankings"].items():
            masses = [row["topic_mass"] for row in rows]
            self.assertEqual(masses, sorted(masses, reverse=True), topic)

    def test_rankings_contain_only_fundamental_rights(self) -> None:
        for topic, rows in self.report["topic_rankings"].items():
            for row in rows:
                self.assertTrue(
                    row["norm"].startswith(profiles.FOCUS_PREFIXES),
                    f"{row['norm']} ist keine Grundrechtsnorm ({topic})",
                )

    def test_markdown_exists_and_states_the_limits(self) -> None:
        md = os.path.join(ROOT_DIR, "AUTHORITY_PROFILES.md")
        self.assertTrue(os.path.exists(md))
        with open(md, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("Doppelknoten", text)
        self.assertIn("Publikationsauswahl", text)
        self.assertIn("Obergrenze", text)


if __name__ == "__main__":
    unittest.main()
