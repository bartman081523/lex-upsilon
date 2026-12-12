"""Regressionstests für Zitationsgraph, Norm-Autorität und Grundrechts-Radar.

Die Tests sichern drei Dinge ab:

1. **Der Graph ist korrekt eingelesen.** Knoten-, Kanten- und Gewichtszahlen
   stimmen mit dem Archiv überein; PageRank ist eine Verteilung.
2. **Der Join ist vollständig und eindeutig.** Jede Entscheidung der amtlichen
   Sammlung findet ihren Graphknoten; `NA`-Fundstellen finden keinen.
3. **Die Analyse behauptet nicht mehr, als die Daten tragen.** `ROUTINE` und
   `RUHEND` sind begründet, `KONFLIKT` wird nur innerhalb eines Rechtsgebiets
   vergeben, und ein `GETRAGEN`-Paar darf niemals als offen gemeldet werden.

Der letzte Punkt ist der wichtigste: Ein Radar, der eine bereits getragene
Kollision als offen ausgibt, ist schlimmer als kein Radar.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.build_citation_graph import (  # noqa: E402
    OUT_PATH as GRAPH_PATH,
    _year,
    authority_by_label,
    extract_graph,
    load_graph_index,
    pagerank,
)
from corpus.build_norm_authority import (  # noqa: E402
    OUT_PATH as AUTHORITY_PATH,
    collection_label,
)
from examples import grundrechts_radar as radar  # noqa: E402


class GraphExtractionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.nodes, cls.edges = extract_graph()

    def test_archive_yields_expected_size(self) -> None:
        self.assertGreaterEqual(len(self.nodes), 14000)
        self.assertGreaterEqual(len(self.edges), 99000)

    def test_edges_are_weighted_and_referential(self) -> None:
        for source, target, weight in self.edges[:2000]:
            self.assertIn(source, self.nodes)
            self.assertIn(target, self.nodes)
            self.assertGreaterEqual(weight, 1)

    def test_igraph_missing_year_is_not_a_year(self) -> None:
        """igraph schreibt NA als -2147483648. Das darf nie als Jahr erscheinen."""
        self.assertEqual(_year("-2147483648"), "")
        self.assertEqual(_year(""), "")
        self.assertEqual(_year("1994"), "1994")
        self.assertEqual(_year("0"), "")

    def test_no_node_carries_an_impossible_year(self) -> None:
        graph = load_graph_index()
        for node in graph["nodes"]:
            year = node["year"]
            if year is None:
                continue
            self.assertTrue(year.isdigit(), node["label"])
            self.assertGreaterEqual(int(year), 1000, node["label"])
            self.assertLessEqual(int(year), 2100, node["label"])


class PageRankTest(unittest.TestCase):
    def test_pagerank_is_a_distribution(self) -> None:
        nodes = {"a": {}, "b": {}, "c": {}}
        edges = [("a", "b", 1), ("b", "c", 2), ("a", "c", 1)]
        rank = pagerank(nodes.keys(), edges)
        self.assertAlmostEqual(sum(rank.values()), 1.0, places=9)
        for value in rank.values():
            self.assertGreater(value, 0.0)

    def test_cited_node_outranks_citing_node(self) -> None:
        nodes = {"hub": {}, "authority": {}, "noise": {}}
        edges = [("noise", "authority", 5), ("hub", "authority", 1), ("hub", "noise", 1)]
        rank = pagerank(nodes.keys(), edges)
        self.assertGreater(rank["authority"], rank["hub"])
        self.assertGreater(rank["authority"], rank["noise"])

    def test_empty_graph_is_safe(self) -> None:
        self.assertEqual(pagerank([], []), {})

    def test_persisted_graph_matches_archive(self) -> None:
        graph = load_graph_index()
        self.assertGreaterEqual(graph["total_nodes"], 14000)
        self.assertGreaterEqual(graph["total_edges"], 99000)
        self.assertEqual(len(graph["nodes"]), graph["total_nodes"])
        self.assertEqual(len(graph["edges"]), graph["total_edges"])
        self.assertAlmostEqual(sum(n["pagerank"] for n in graph["nodes"]), 1.0, places=6)

    def test_heaviest_decisions_are_plausible(self) -> None:
        """BVerfGE 90, 22 ist der meistzitierte Anker; eine reine Zählung fände ihn auch."""
        graph = load_graph_index()
        top = graph["nodes"][0]
        self.assertEqual(top["label"], "BVerfGE 90, 22")
        self.assertGreater(top["cited_by"], 1000)


class CollectionLabelTest(unittest.TestCase):
    def test_collection_ids_resolve(self) -> None:
        self.assertEqual(
            collection_label("BVerfG_1951-09-09_S_2_BvQ_0001_51_NA_Südweststaat_1_1"),
            "BVerfGE 1, 1",
        )
        self.assertEqual(
            collection_label("BVerfG_1958-01-15_S_1_BvR_0400_51_NA_Lüth_7_198"),
            "BVerfGE 7, 198",
        )

    def test_chamber_ids_do_not_resolve(self) -> None:
        self.assertIsNone(
            collection_label("BVerfG_2025-09-16_K_2_BvR_1399_25_NA_NA_NA_NA")
        )

    def test_join_is_complete(self) -> None:
        """Jede Sammlungs-Entscheidung im Index findet ihren Graphknoten."""
        with open(radar.NORMINDEX_PATH, encoding="utf-8") as fh:
            index = json.load(fh)
        graph = load_graph_index()
        labels = set(authority_by_label(graph))
        joined = sum(
            1 for d in index["documents"]
            if (lab := collection_label(d["doc_id"])) and lab in labels
        )
        self.assertGreaterEqual(joined, 900)


class NormAuthorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(AUTHORITY_PATH, encoding="utf-8") as fh:
            cls.authority = json.load(fh)

    def test_coverage_is_honest(self) -> None:
        cov = self.authority["coverage"]
        self.assertEqual(cov["joined_to_graph"] + cov["unweighted"], cov["documents"])
        self.assertLess(cov["joined_to_graph"], cov["documents"])
        self.assertGreater(cov["joined_to_graph"], 900)

    def test_authority_is_an_overlap_mass_not_a_distribution(self) -> None:
        """Eine Entscheidung trägt mehrere Normen, also summiert sich Autorität über 1.

        Wer hier 1.0 erwartet, verwechselt "Anteil der Entscheidungen" mit "Anteil
        einer Verteilung". Die Summe über alle Normen ist ein Überlappungsmaß; nur
        die Summe über die *Entscheidungen* ist 1.0.
        """
        total = sum(r["authority_share"] for r in self.authority["norms"].values())
        self.assertGreater(total, 1.0)
        self.assertLess(total, 3.0)
        graph = load_graph_index()
        self.assertAlmostEqual(sum(n["pagerank"] for n in graph["nodes"]), 1.0, places=6)

    def test_art_1_is_carried_by_canonical_decisions(self) -> None:
        """Die schwersten Träger von Art. 1 GG müssen die kanonischen sein."""
        top = self.authority["norms"]["GG_Art_1"]["top_decisions"]
        labels = {d["label"] for d in top}
        self.assertTrue(
            labels & {"BVerfGE 65, 1", "BVerfGE 7, 198", "BVerfGE 93, 266"},
            f"unerwartete Träger: {labels}",
        )

    def test_gewicht_only_where_a_collection_reference_exists(self) -> None:
        for norm, rec in self.authority["norms"].items():
            if rec["weighted_documents"] == 0:
                self.assertEqual(rec["authority_mass"], 0.0, norm)

    def test_unweighted_is_not_silently_zero_weighted(self) -> None:
        """Ein Dokument ohne Sammlungsfundstelle darf nicht als Gewicht 0 zählen."""
        cov = self.authority["coverage"]
        self.assertGreater(cov["unweighted"], 8000)


class RadarClassificationTest(unittest.TestCase):
    def test_routine_requires_relative_weakness(self) -> None:
        """Routine ist relativ definiert: häufig, aber unter einem Drittel des Medians."""
        rec = {
            "documents": 500,
            "weighted_documents": 400,
            "authority_share": 0.004,
            "authority_per_document": 0.000010,
            "epoch_mass": {"2010er": 0.5, "2020er": 0.5},
        }
        verdict = radar.classify_norm("GG_Art_99", rec, median_per_doc=0.000135)
        self.assertEqual(verdict["class"], "ROUTINE")

    def test_a_traging_norm_is_never_routine(self) -> None:
        rec = {
            "documents": 2275,
            "weighted_documents": 414,
            "authority_share": 0.0711,
            "authority_per_document": 0.0001718,
            "epoch_mass": {"1990er": 0.4, "2010er": 0.4, "2020er": 0.2},
        }
        verdict = radar.classify_norm("GG_Art_3", rec, median_per_doc=0.000135)
        self.assertEqual(verdict["class"], "KERN")

    def test_unweighted_norm_is_sparse_not_routine(self) -> None:
        rec = {
            "documents": 300,
            "weighted_documents": 0,
            "authority_share": 0.0,
            "authority_per_document": 0.0,
            "epoch_mass": {},
        }
        verdict = radar.classify_norm("GG_Art_99", rec, median_per_doc=0.000135)
        self.assertEqual(verdict["class"], "SPARSE")
        self.assertIn("amtlichen Sammlung", verdict["reason"])

    def test_no_dormancy_verdict_is_issued(self) -> None:
        """Rechtszensur macht 'ruhend' unhaltbar — die Klasse darf nicht vergeben werden."""
        rec = {
            "documents": 2275,
            "weighted_documents": 414,
            "authority_share": 0.0711,
            "authority_per_document": 0.0001718,
            "epoch_mass": {"1990er": 0.9, "2000er": 0.1},
        }
        verdict = radar.classify_norm("GG_Art_3", rec, median_per_doc=0.000135)
        self.assertNotEqual(verdict["class"], "RUHEND")


class ConflictGradingTest(unittest.TestCase):
    def test_cross_matter_pairs_are_never_conflicts(self) -> None:
        """Wahlrecht vs. rechtliches Gehör ist ein Kategorienunterschied."""
        self.assertFalse(radar.same_matter("GG_Art_103", "GG_Art_42"))

    def test_same_matter_pairs_are_detected(self) -> None:
        self.assertTrue(radar.same_matter("GG_Art_3", "GG_Art_6"))
        self.assertTrue(radar.same_matter("GG_Art_101", "GG_Art_103"))

    def test_unknown_norm_has_no_matter(self) -> None:
        self.assertIsNone(radar._field_of("GIBT_ES_NICHT_Sec_1"))


class RadarReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # The report is generated, not committed: a tracked artefact would need a
        # stable timestamp and would put the case into the published tree. Building
        # it here keeps the assertions and removes the dependency on a file that
        # only exists after someone ran the generator.
        cls.report = radar.build_radar()

    def test_classes_are_disjoint_and_complete(self) -> None:
        classes = self.report["norm_classes"]
        seen: set = set()
        for name, entries in classes.items():
            for entry in entries:
                self.assertNotIn(entry["norm"], seen, f"{entry['norm']} doppelt klassifiziert")
                seen.add(entry["norm"])
        self.assertEqual(
            len(seen), self.report["corpus"]["focus_norms"],
            "jede Grundrechtsnorm muss genau eine Klasse haben",
        )

    def test_a_gewichtet_conflict_is_never_reported_as_open(self) -> None:
        """Die zentrale Ehrlichkeitsprüfung: GETRAGEN heisst getragen, nicht offen."""
        for conflict in self.report["conflicts"]:
            if conflict["grade"] == "GETRAGEN":
                self.assertGreater(conflict["shared_weighted"], 0, conflict)
            elif conflict["grade"] == "NUR_KAMMER":
                self.assertEqual(conflict["shared_weighted"], 0, conflict)
                self.assertGreater(conflict["shared_all"], 0, conflict)
            else:
                self.assertEqual(conflict["shared_all"], 0, conflict)

    def test_conflicts_stay_inside_one_field(self) -> None:
        for conflict in self.report["conflicts"]:
            self.assertIsNotNone(conflict["field"], conflict)
            self.assertEqual(
                radar._field_of(conflict["norm_a"]),
                radar._field_of(conflict["norm_b"]),
                conflict,
            )

    def test_core_norms_are_the_expected_ones(self) -> None:
        kern = {e["norm"] for e in self.report["norm_classes"]["KERN"]}
        for expected in ("GG_Art_1", "GG_Art_2", "GG_Art_3", "GG_Art_19", "GG_Art_20"):
            self.assertIn(expected, kern, f"{expected} fehlt unter KERN")

    def test_report_and_markdown_are_written(self) -> None:
        """Der Markdown-Renderer erzeugt den Bericht -- aus dem Report, nicht aus einer Datei.

        Frueher las dieser Test eine eingecheckte Datei. Der Bericht ist eine
        Ausgabe; ob er auf der Platte liegt, sagt nichts ueber den Code. Geprueft
        wird der Renderer selbst.
        """
        text = radar._md(self.report)
        self.assertIn("Grundrechts-Radar", text)
        self.assertIn("Warum keine Ruhephase behauptet wird", text)

    def test_published_numbers_match_the_data(self) -> None:
        """Die im Bericht genannten Zahlen muessen aus den Daten folgen.

        Ohne diesen Anker ist 26/0/201 bzw. 0/2/10 nur eine Behauptung im Text:
        Aendert sich die Klassifikation, faellt es niemandem auf.
        """
        classes = self.report["classes"]
        self.assertEqual(classes["KERN"], 26)
        self.assertEqual(classes["ROUTINE"], 0)
        self.assertEqual(classes["SPARSE"], 202)
        self.assertEqual(self.report["corpus"]["distinct_norms"], 2584)
        self.assertEqual(
            sum(classes.values()), self.report["corpus"]["focus_norms"]
        )

        grades: dict = {}
        for conflict in self.report["conflicts"]:
            grades[conflict["grade"]] = grades.get(conflict["grade"], 0) + 1
        self.assertEqual(grades.get("NIE_GEMEINSAM", 0), 0)
        self.assertEqual(grades.get("NUR_KAMMER", 0), 2)
        self.assertEqual(grades.get("GETRAGEN", 0), 10)

    def test_the_two_chamber_only_conflicts_are_named(self) -> None:
        """Die zwei NUR_KAMMER-Befunde sind der eigentliche Ertrag des Radars."""
        pairs = {
            frozenset((c["norm_a"], c["norm_b"]))
            for c in self.report["conflicts"]
            if c["grade"] == "NUR_KAMMER"
        }
        self.assertIn(frozenset(("GG_Art_4", "GG_Art_16a")), pairs)
        self.assertIn(frozenset(("GG_Art_101", "EMRK_Art_6")), pairs)

    def test_no_impossible_gg_article_is_reported(self) -> None:
        """Das GG endet bei Art. 146. Artikel darüber sind Parser- oder Quellfehler.

        Zwei Fehlerquellen sind belegt und behoben: `§ 349 Abs. 2 GG` (Quellfehler,
        gemeint ist die StPO) und `§ 9 Abs. 4 GGBefG`, das als Art. 9 GG gelesen
        wurde. Die sechs verbleibenden sind echte Wegfall-Artikel (Art. 74a, 75,
        90a, 106d, 106e, 125d) — sie werden vom BVerfG historisch zitiert.
        """
        from corpus.build_bverfg_norm_index import _MAX_ARTICLE  # noqa: WPS437
        norms = {e["norm"] for c in self.report["norm_classes"].values() for e in c}
        limit = _MAX_ARTICLE["GG"]
        impossible = []
        for norm in norms:
            if not norm.startswith("GG_Art_"):
                continue
            suffix = norm.rsplit("_", 1)[-1]
            digits = "".join(ch for ch in suffix if ch.isdigit())
            if digits and int(digits) > limit:
                impossible.append(norm)
        self.assertEqual(impossible, [], f"unmögliche GG-Artikel: {impossible}")

    def test_article_guard_separates_repealed_from_invented(self) -> None:
        """Ein aufgehobener Artikel ist zulässig, ein nie existierender nicht.

        `§ 93c GG` ist BVerfGG § 93c, falsch etikettiert -- das GG hatte nie einen
        Art. 93c. `Art. 74a`/`75` dagegen galten bis zur Föderalismusreform I und
        werden in älteren Entscheidungen zu Recht zitiert. Eine Prüfung, die nur
        gegen den heutigen Artikelbestand testet, wirft beide weg und lässt
        legitime historische Zitate als „nie zitiert" erscheinen.
        """
        from corpus.build_bverfg_norm_index import (  # noqa: WPS437
            _REPEALED_ARTICLES,
            _article_is_plausible,
        )

        self.assertIn("74a", _REPEALED_ARTICLES["GG"])
        self.assertIn("75", _REPEALED_ARTICLES["GG"])
        for repealed in ("74a", "75", "90a", "106d", "106e", "125d", "49", "59a", "142a"):
            self.assertTrue(
                _article_is_plausible("GG", repealed), f"Art. {repealed} GG war gültig"
            )
        for invented in ("93c", "147", "349", "0"):
            self.assertFalse(
                _article_is_plausible("GG", invented), f"Art. {invented} GG gab es nie"
            )
        for current in ("1", "93", "146", "143a", "104c"):
            self.assertTrue(_article_is_plausible("GG", current))

    def test_normindex_drops_only_the_mislabelled_article(self) -> None:
        """Nach dem Fix fehlt genau `GG_Art_93c` -- nicht mehr und nicht weniger."""
        from corpus.loader import load_fobbe_artifact  # noqa: WPS437

        index = load_fobbe_artifact("ce_bverfg_normindex")
        self.assertEqual(index["total_distinct_norms"], 2584)
        self.assertNotIn("GG_Art_93c", index["norm_index"])
        for repealed in ("GG_Art_74a", "GG_Art_75", "GG_Art_90a", "GG_Art_106d"):
            self.assertIn(repealed, index["norm_index"])

    def test_corpus_coverage_numbers_are_reproducible(self) -> None:
        self.assertEqual(self.report["corpus"]["decisions_total"], 9302)
        self.assertEqual(self.report["corpus"]["decisions_with_authority"], 968)
        self.assertEqual(self.report["corpus"]["graph_nodes"], 14674)
        self.assertEqual(self.report["corpus"]["graph_edges"], 99323)


if __name__ == "__main__":
    unittest.main()
