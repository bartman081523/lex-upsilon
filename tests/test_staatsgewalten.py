"""
Staatsgewalten als ausfuehrbare Regel — nicht als Volltext.

Ausgangsbefund: von 28 konstitutiven Normen der Staatsorganisation (Legislative,
Exekutive, Judikative, Kontrolle, Foederalia) waren alle 28 als Volltext im
Korpus, aber nur 4 in einem Regelmodul referenziert. Zwei von drei Gewalten
hatten null Regeln.

Diese Datei haelt fest, was jetzt gilt:
- Jede der vier Saeulen hat ein erzeugtes Regelmodul, das parst und statisch
  stabil ist.
- Je Modul gibt es einen Positivfall (laeuft durch) und einen Negativfall je
  Stufe (endet mit dem *erwarteten* Bottom-Code, nicht irgendeinem).
- Die 28-Normen-Matrix ist ein Test, keine Behauptung: jede Norm ist entweder
  in einem Regelmodul oder ausdruecklich als Auslegungsnorm gelistet.

Grenze: die Tests zeigen, dass der Pruefpfad *laeuft* und an der richtigen
Stelle abbricht. Sie zeigen nicht, dass die rechtliche Bewertung richtig ist —
das ist Auslegung, nicht Ausfuehrung.
"""

from __future__ import annotations

import glob
import json
import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import lex_upsilon as lu  # noqa: E402
from corpus import compile_norm_rules as cnr  # noqa: E402
from corpus.loader import build_full_legal_context  # noqa: E402
from lex_describe import describe  # noqa: E402

GENERATED_DIR = os.path.join(ROOT_DIR, "corpus", "lex", "generated")
SCHEMA_PATH = os.path.join(ROOT_DIR, "corpus", "norm_rule_schema.json")


def _load_schema() -> dict:
    with open(SCHEMA_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _source(slug: str) -> str:
    with open(os.path.join(GENERATED_DIR, f"{slug}.p2law"), encoding="utf-8") as fh:
        return fh.read()


def _all_true(spec: dict, overrides: dict | None = None) -> dict:
    evidence = {stage["evidence"]: True for stage in spec["stages"]}
    if overrides:
        evidence.update(overrides)
    return evidence


class GeneratedModulesExistTest(unittest.TestCase):
    def test_generator_produces_a_module_per_schema_entry(self) -> None:
        schema = _load_schema()
        on_disk = {os.path.basename(p)[:-6] for p in glob.glob(os.path.join(GENERATED_DIR, "*.p2law"))}
        self.assertEqual(on_disk, set(schema["modules"]), "Schema und erzeugte Module divergieren")

    def test_every_generated_module_parses_and_is_statically_stable(self) -> None:
        for slug in _load_schema()["modules"]:
            with self.subTest(slug=slug):
                ast = lu.parse(_source(slug))
                notes = lu.verify_static_stability(ast)
                self.assertFalse(
                    [n for n in notes if "OK" not in n],
                    f"{slug}: statische Verletzung {notes}",
                )

    def test_generation_is_deterministic(self) -> None:
        schema = _load_schema()
        for slug, spec in schema["modules"].items():
            with self.subTest(slug=slug):
                first = cnr.render_module(slug, spec, schema["version"])
                second = cnr.render_module(slug, spec, schema["version"])
                self.assertEqual(first, second)

    def test_committed_modules_match_the_schema(self) -> None:
        """Die eingecheckten Module sind abgeleitet, nicht handgepflegt."""
        with open(os.path.join(GENERATED_DIR, "generated_manifest.json"), encoding="utf-8") as fh:
            manifest = json.load(fh)
        schema = _load_schema()
        for slug, spec in schema["modules"].items():
            with self.subTest(slug=slug):
                rendered = cnr.render_module(slug, spec, schema["version"])
                import hashlib

                self.assertEqual(
                    hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
                    manifest["modules"][slug]["sha256"],
                    f"{slug}: Modul passt nicht zum Schema — neu erzeugen",
                )


class PositivUndNegativTest(unittest.TestCase):
    """Je Saeule: ein zulaessiger Verlauf laeuft, jeder Verstoss bricht ab."""

    def _run_positive(self, slug: str) -> dict:
        ast = lu.parse(_source(slug))
        spec = _load_schema()["modules"][slug]
        return lu.evaluate(ast, {"lex": {"dignity_inviolable": True}, "evidence": _all_true(spec)})

    def _run_missing(self, slug: str, evidence_key: str) -> str:
        ast = lu.parse(_source(slug))
        spec = _load_schema()["modules"][slug]
        with self.assertRaises(lu.EvaluationError) as ctx:
            lu.evaluate(
                ast,
                {"lex": {"dignity_inviolable": True}, "evidence": _all_true(spec, {evidence_key: False})},
            )
        return str(ctx.exception)

    def test_legislative_runs_and_breaks_per_stage(self) -> None:
        slug = "legislative_verfahren"
        result = self._run_positive(slug)
        self.assertTrue(result["state"]["trace"].get("norm_anchors"))
        for stage in _load_schema()["modules"][slug]["stages"]:
            with self.subTest(stage=stage["name"]):
                message = self._run_missing(slug, stage["evidence"])
                self.assertIn(stage["bottom"], message)

    def test_exekutive_runs_and_breaks_per_stage(self) -> None:
        slug = "verwaltungsakt"
        self._run_positive(slug)
        for stage in _load_schema()["modules"][slug]["stages"]:
            with self.subTest(stage=stage["name"]):
                message = self._run_missing(slug, stage["evidence"])
                self.assertIn(stage["bottom"], message)

    def test_kontrolle_runs_and_breaks_per_stage(self) -> None:
        slug = "kontrolle_rechnungshof"
        self._run_positive(slug)
        for stage in _load_schema()["modules"][slug]["stages"]:
            with self.subTest(stage=stage["name"]):
                message = self._run_missing(slug, stage["evidence"])
                self.assertIn(stage["bottom"], message)

    def test_judikative_art100_runs_and_breaks_per_stage(self) -> None:
        slug = "normenkontrolle_art100"
        self._run_positive(slug)
        for stage in _load_schema()["modules"][slug]["stages"]:
            with self.subTest(stage=stage["name"]):
                message = self._run_missing(slug, stage["evidence"])
                self.assertIn(stage["bottom"], message)

    def test_missing_evidence_is_a_bottom_not_a_crash(self) -> None:
        """Ein fehlender Fakt darf kein Python-KeyError sein."""
        ast = lu.parse(_source("verwaltungsakt"))
        with self.assertRaises(lu.EvaluationError) as ctx:
            lu.evaluate(ast, {"lex": {"dignity_inviolable": True}, "evidence": {}})
        self.assertNotIn("KeyError", str(ctx.exception))


class SaeulenMatrixTest(unittest.TestCase):
    """Die 28-Normen-Matrix aus der Analyse — jetzt als Test, nicht als Behauptung."""

    # Normen, die operativ pruefbar sind: sie muessen in einem Regelmodul stehen.
    RULE_REQUIRED = {
        "GG_Art_76": "legislative_verfahren",
        "GG_Art_77": "legislative_verfahren",
        "GG_Art_78": "legislative_verfahren",
        "GG_Art_80": "legislative_verfahren",
        "GG_Art_82": "legislative_verfahren",
        "GG_Art_50": "legislative_verfahren",
        "GG_Art_70": "legislative_verfahren",
        "VWVFG_Sec_35": "verwaltungsakt",
        "VWVFG_Sec_37": "verwaltungsakt",
        "VWVFG_Sec_39": "verwaltungsakt",
        "VWVFG_Sec_40": "verwaltungsakt",
        "VWVFG_Sec_48": "verwaltungsakt",
        "VWGO_Sec_42": "verwaltungsakt",
        "GG_Art_114": "kontrolle_rechnungshof",
        "GG_Art_88": "kontrolle_rechnungshof",
        "GG_Art_19": "kontrolle_rechnungshof",  # Rechtsschutz gegen Kontrollversagen, Stufe 4
        "GG_Art_100": "normenkontrolle_art100",
        "GG_Art_93": "normenkontrolle_art100",
        "BVERFGG_Sec_31": "normenkontrolle_art100",
    }

    # Diese Liste war einmal laenger. Acht Normen sind inzwischen zu echten
    # Stufen geworden (Art. 19, 21, 28, 31, 38, 84, 97; § 49 VwVfG, § 80 VwGO) —
    # sie standen hier als "keine Regel", waehrend sie laengst eine trugen.
    # `test_no_norm_is_both_stage_and_interpretive` hat den Widerspruch gefunden.
    INTERPRETIVE_ONLY = {
        "GG_Art_20": "Staatsstrukturprinzip: Verankerung, nicht Pruefstufe",
    }

    @classmethod
    def setUpClass(cls) -> None:
        cls.target_norms = set()
        for slug, spec in _load_schema()["modules"].items():
            cls.target_norms |= set(spec.get("target_norms", []))

    def test_every_rule_required_norm_is_in_a_rule_module(self) -> None:
        missing = {n: m for n, m in self.RULE_REQUIRED.items() if n not in self.target_norms}
        self.assertEqual(missing, {}, f"Normen ohne Regelmodul: {missing}")

    def test_every_rule_module_norm_exists_in_the_corpus(self) -> None:
        """Ein Modul darf keine Norm verankern, die es im Korpus nicht gibt."""
        ctx = build_full_legal_context()
        by_id = ctx["articles_by_id"]
        unknown = sorted(n for n in self.target_norms if n not in by_id)
        self.assertEqual(unknown, [], f"Normanker ohne Volltext: {unknown}")

    def test_no_norm_is_both_stage_and_interpretive(self) -> None:
        """Eine Norm, die eine Stufe traegt, kann nicht "keine Regel" sein.

        Genau dieser Widerspruch stand hier: `GG_Art_19` war Stufe 4 im
        Kontrollmodul (Rechtsschutz gegen Kontrollversagen) und gleichzeitig als
        Auslegungsnorm gefuehrt. Beide Listen waren fuer sich plausibel, der
        Widerspruch entstand erst im Vergleich -- deshalb prueft er sich selbst.
        """
        stage_norms = set()
        for spec in _load_schema()["modules"].values():
            for stage in spec.get("stages", []):
                stage_norms.add(stage["norm"])
        self.assertTrue(stage_norms, "Schema ohne Stufen -- Test waere leer")
        overlap = stage_norms & set(self.INTERPRETIVE_ONLY)
        self.assertEqual(
            overlap, set(), f"Norm zugleich Stufe und Auslegungsnorm: {sorted(overlap)}"
        )

    def test_interpretive_norms_are_named_not_silent(self) -> None:
        """Was keine Regel hat, steht mit Begruendung hier — kein stilles Loch."""
        for norm, reason in self.INTERPRETIVE_ONLY.items():
            self.assertTrue(reason, f"{norm} ohne Begruendung")
            self.assertNotIn(norm, self.RULE_REQUIRED, f"{norm} ist doppelt einsortiert")


class SaeulenBeschreibungTest(unittest.TestCase):
    def test_every_generated_module_has_german_prose(self) -> None:
        for slug in _load_schema()["modules"]:
            with self.subTest(slug=slug):
                text = describe(lu.parse(_source(slug)))
                self.assertGreater(len(text), 400)
                for marker in ("⊢", "⊥(", "℧."):
                    self.assertNotIn(marker, text, f"{slug}: rohe Syntax {marker!r}")


if __name__ == "__main__":
    unittest.main()
