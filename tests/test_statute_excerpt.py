"""Literate-Form: jeder Zielnorm muss ein Auszug beiliegen.

Der Anlass ist ein echter Fehler: `excerpt()` las nur das Feld `text`, waehrend
8110 von 8971 Korpusnormen ihren Volltext in `text_de` fuehren. 38 von 191
Zielnormen (DSGVO, EMRK, GRCh, AI Act, VwVfG, VwGO, Paragraf 31 BVerfGG) wurden
deshalb stillschweigend nicht zitiert — 153 statt 191 Anker, ohne dass ein Test
anschlug.

Die Tests hier halten drei Eigenschaften fest:

1. Jede Zielnorm des Schemas hat einen Auszug. Kein stiller Verlust.
2. Fehlt der Text in allen Feldern, gibt `excerpt()` `None` zurueck statt eines
   leeren Zitats. Ein leeres Zitat waere eine Luege ueber die Korpusdeckung.
3. Die erzeugten Module tragen die Anker im AST, nicht nur im Generator.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import lex_upsilon as lu  # noqa: E402
from corpus.statute_excerpt import (  # noqa: E402
    MAX_EXCERPT_CHARS,
    _citation_ref,
    _corpus,
    _shorten,
    excerpt,
    volltext,
)

SCHEMA_PATH = os.path.join(ROOT_DIR, "corpus", "norm_rule_schema.json")
GENERATED_DIR = pathlib.Path(ROOT_DIR) / "corpus" / "lex" / "generated"


def _target_norms() -> set[str]:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    found: set[str] = set()
    for spec in schema["modules"].values():
        found.update(spec.get("target_norms", []))
    return found


class ExcerptFieldTest(unittest.TestCase):
    """Der Feldfall: `text` oder `text_de`, je nach Quelle."""

    def test_german_text_field_is_read(self) -> None:
        """Ein Eintrag nur mit `text_de` darf nicht als fehlend gelten."""
        corpus = _corpus()
        only_de = [k for k, v in corpus.items()
                   if "text" not in v and (v.get("text_de") or "").strip()]
        self.assertGreater(len(only_de), 0, "Testaufbau: kein Eintrag mit nur text_de")
        for norm_id in only_de[:200]:
            with self.subTest(norm=norm_id):
                self.assertIsNotNone(excerpt(norm_id), f"{norm_id} hat text_de, liefert aber None")

    def test_both_field_names_agree_on_known_norm(self) -> None:
        """Fuer eine Norm mit beiden Feldern gewinnt `text` (die aeltere Quelle)."""
        entry = _corpus().get("GG_Art_1") or {}
        self.assertIn("text", entry)
        ref, text = excerpt("GG_Art_1")
        self.assertEqual(ref, "Art. 1 GG")
        self.assertTrue(text.startswith("[Auszug] "))


class TargetNormCoverageTest(unittest.TestCase):
    """Kein Zielnorm ohne Auszug — die Luecke, die 38 Zitate verschluckte."""

    def test_every_target_norm_has_an_excerpt(self) -> None:
        missing = sorted(n for n in _target_norms() if excerpt(n) is None)
        self.assertEqual(
            missing, [],
            f"{len(missing)} Zielnormen ohne Auszug: {missing[:10]}",
        )

    def test_every_target_norm_exists_in_the_corpus(self) -> None:
        corpus = _corpus()
        missing = sorted(n for n in _target_norms() if n not in corpus)
        self.assertEqual(missing, [], f"nicht im Korpus: {missing}")

    def test_unknown_norm_yields_none_not_empty_citation(self) -> None:
        self.assertIsNone(excerpt("GG_Art_999999"))
        self.assertIsNone(excerpt("GIBTESNICHT_Sec_1"))


class GeneratedAnchorTest(unittest.TestCase):
    """Die Anker muessen im erzeugten AST stehen, nicht nur im Generator."""

    def test_anchor_count_matches_target_norms(self) -> None:
        anchors: set[str] = set()
        for path in GENERATED_DIR.glob("*.p2law"):
            ast = lu.parse(path.read_text(encoding="utf-8"))
            for law in ast.laws:
                anchors.add(law.ref)
        targets = {_citation_ref(n) for n in _target_norms()}
        self.assertEqual(
            sorted(targets - anchors), [],
            "Zielnormen ohne law-Anker im AST",
        )

    def test_anchor_texts_are_marked_as_excerpts(self) -> None:
        for path in GENERATED_DIR.glob("*.p2law"):
            ast = lu.parse(path.read_text(encoding="utf-8"))
            for law in ast.laws:
                with self.subTest(module=path.stem, ref=law.ref):
                    self.assertTrue(
                        law.text.startswith("[Auszug] "),
                        f"{law.ref}: Volltext als Auszug ausgegeben oder Marker fehlt",
                    )


class ShortenTest(unittest.TestCase):
    """Ein Auszug darf nie mitten im Wort enden."""

    def test_short_text_is_returned_unchanged(self) -> None:
        self.assertEqual(_shorten("Kurzer Satz."), "Kurzer Satz.")

    def test_long_text_cuts_at_a_boundary_and_marks_the_cut(self) -> None:
        text = "Erster Satz ist hier. " * 40
        out = _shorten(text)
        self.assertLessEqual(len(out), 200)
        self.assertTrue(out.endswith("…"))
        self.assertTrue(out[:-2].rstrip().endswith("."))

    def test_no_cut_inside_a_word(self) -> None:
        text = "Wort " * 100
        out = _shorten(text)
        body = out[:-2].rstrip()
        self.assertFalse(body.endswith("Wor"), repr(body[-12:]))


class CitationRefTest(unittest.TestCase):
    def test_article_and_section_forms(self) -> None:
        self.assertEqual(_citation_ref("GG_Art_76"), "Art. 76 GG")
        self.assertEqual(_citation_ref("VWVFG_Sec_35"), "§ 35 VwVfG")
        self.assertEqual(_citation_ref("DSGVO_Art_6"), "Art. 6 DSGVO")
        self.assertEqual(_citation_ref("EU_AI_ACT_Art_5"), "Art. 5 AI Act")

    def test_unknown_family_keeps_its_own_name(self) -> None:
        self.assertEqual(_citation_ref("XYZG_Sec_7"), "§ 7 XYZG")


class TextFieldTest(unittest.TestCase):
    """Fuenf Textfelder, vier Fetcher — und keiner darf fuer das Ganze gelten.

    Der Fehler wiederholte sich zweimal: erst wurde nur `text` gelesen (8110
    Normen unsichtbar), dann nur `text`/`text_de`/`text_en` (329 unsichtbar).
    Beide Male war die Ursache ein Feldname, der fuer das Ganze gehalten wurde.
    """

    def test_content_en_is_read(self) -> None:
        """open-treaties legt den Text in `content_en` ab, nicht in `text_en`."""
        self.assertIsNotNone(excerpt("UN_CHARTER_Art_1"))

    def test_english_text_is_marked_as_english(self) -> None:
        """Ein englisches Zitat darf nicht als deutscher Gesetzestext gelten."""
        ref, text = excerpt("UN_CHARTER_Art_1")
        self.assertTrue(text.startswith("[Auszug, engl.] "), text[:40])

    def test_german_text_is_not_marked_as_english(self) -> None:
        ref, text = excerpt("VWVFG_Sec_35")
        self.assertTrue(text.startswith("[Auszug] "), text[:40])

    def test_eu_treaty_falls_back_to_title_field(self) -> None:
        """Die EU-XHTML-Quelle legt den Fliesstext in `title_de` ab."""
        ref, text = excerpt("EUV_Art_47")
        self.assertIn("Rechtspersönlichkeit", text)

    def test_heading_is_not_used_when_real_text_exists(self) -> None:
        """`title_de` einer BMJ-Norm ist eine Ueberschrift, kein Gesetzestext."""
        entry = _corpus()["SGB_III_Sec_1"]
        self.assertEqual(entry["title_de"], "Ziele der Arbeitsförderung")
        ref, text = excerpt("SGB_III_Sec_1")
        self.assertIn("Arbeitsförderung soll", text)
        self.assertNotEqual(text, "[Auszug] Ziele der Arbeitsförderung")

    def test_repealed_norms_yield_none(self) -> None:
        """Art. 49, 59a, 142a GG sind aufgehoben und haben keinen Text."""
        for norm_id in ("GG_Art_49", "GG_Art_59a", "GG_Art_142a"):
            with self.subTest(norm=norm_id):
                self.assertIsNone(excerpt(norm_id))

    def test_corpus_coverage_is_measured_not_assumed(self) -> None:
        """Die Luecke ist klein und benannt — nicht behauptet."""
        corpus = _corpus()
        empty = [k for k in corpus if excerpt(k) is None]
        self.assertEqual(sorted(empty), ["GG_Art_142a", "GG_Art_49", "GG_Art_59a"])


class VolltextTest(unittest.TestCase):
    """`volltext()` ist die Messgrundlage — nicht der gekuerzte Auszug.

    Der Anlass: `belegnaehe` maß gegen den Auszug und meldete 16,7 %; im
    Volltext sind es 32,3 %. Der Unterschied war der Zuschnitt, nicht der Text.
    """

    def test_volltext_ist_laenger_als_der_auszug(self) -> None:
        ref, auszug = excerpt("GG_Art_76")
        text = volltext("GG_Art_76")
        self.assertIsNotNone(text)
        self.assertGreater(len(text), len(auszug))
        self.assertNotIn("[Auszug]", text, "der Volltext traegt keinen Marker")

    def test_kurze_norm_bleibt_gleich(self) -> None:
        # Art. 31 GG passt in 190 Zeichen; Volltext und Auszug sind gleich lang
        # bis auf den Marker. Wuerde `volltext` hier kuerzen, kuerzte es falsch.
        text = volltext("GG_Art_31")
        self.assertIn("Bundesrecht bricht Landesrecht", text)
        self.assertLessEqual(len(text), MAX_EXCERPT_CHARS)

    def test_unbekannte_norm_ist_none(self) -> None:
        self.assertIsNone(volltext("GG_Art_9999"))

    def test_aufgehobene_norm_ist_none(self) -> None:
        for norm_id in ("GG_Art_49", "GG_Art_59a", "GG_Art_142a"):
            with self.subTest(norm=norm_id):
                self.assertIsNone(volltext(norm_id))

    def test_volltext_enthaelt_den_auszug_als_praefix(self) -> None:
        """Der Auszug ist ein Praefix des Volltexts — sonst ist er kein Auszug."""
        for norm_id in ("GG_Art_76", "VWVFG_Sec_35", "BGB_FAM_Sec_1666a"):
            with self.subTest(norm=norm_id):
                ref, auszug = excerpt(norm_id)
                text = volltext(norm_id)
                kern = auszug.replace("[Auszug] ", "").rstrip(" …").rstrip()
                self.assertTrue(
                    text.replace("\n", " ").startswith(kern[:60]),
                    f"{norm_id}: Auszug beginnt nicht am Textanfang",
                )


if __name__ == "__main__":
    unittest.main()
