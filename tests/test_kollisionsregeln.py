"""Kollisionsregeln: lex superior, lex specialis, lex posterior.

Der Anlass: `default_scope` loest Prioritaeten auf, aber keine juristischen
Kollisionen. Es kennt keine Rangordnung, keine Spezialitaet und keine Zeitfolge.

Der Anspruch dieser Tests ist nicht "die Regeln greifen", sondern die
schwierigere Haelfte:

1. Wo eine Regel **nicht** greifen darf, greift sie nicht. EMRK gegen
   Bundesgesetz ist gleichrangig — kein Vorrang. Zwei Praezedenzien sind keine
   Normen — kein Rangvergleich.
2. Wo Spezialitaet behauptet wird, muss die Merkmalsmenge sie belegen. Eine
   hoehere Merkmalszahl allein ist kein Spezialitaetsverhaeltnis.
3. Unbekannter Rang wird gemeldet, nicht geraten.
"""

from __future__ import annotations

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from corpus.kollisionsregeln import (  # noqa: E402
    REGEL_POSTERIOR,
    REGEL_SPECIALIS,
    REGEL_SUPERIOR,
    REGEL_UNRESOLVED,
    NormRef,
    canonical_rank,
    is_norm_rank,
    offene,
    rank_value,
    render_markdown,
    resolve,
)


class RangordnungTest(unittest.TestCase):
    def test_verfassung_steht_ueber_einfachem_bundesrecht(self) -> None:
        self.assertGreater(rank_value("constitutional"), rank_value("federal_statute"))

    def test_unionsrecht_steht_ueber_verfassungsrechtlichem_verfahrensrecht(self) -> None:
        self.assertGreater(rank_value("eu_regulation"), rank_value("FEDERAL_CONSTITUTIONAL_PROC"))

    def test_bverfgg_ist_einfaches_bundesrecht(self) -> None:
        """Art. 94 Abs. 2 GG: das Naehere bestimmt ein *Bundesgesetz*.

        Keine Norm ordnet das BVerfGG ueber andere Bundesgesetze. Eine fruehere
        Fassung setzte 75 und liess es 57-mal gegen gleichrangige Normen
        gewinnen — eine erfundene Rangstufe.
        """
        self.assertEqual(
            rank_value("FEDERAL_CONSTITUTIONAL_PROC"), rank_value("federal_statute")
        )

    def test_bverfgg_gewinnt_nicht_gegen_emrk(self) -> None:
        """Beide sind gleichrangig; `lex superior` darf nicht entscheiden."""
        a = NormRef(norm_id="BVERFGG_Sec_31", norm_rank="FEDERAL_CONSTITUTIONAL_PROC")
        b = NormRef(norm_id="EMRK_Art_8", norm_rank="international_human_rights")
        k = resolve(a, b)
        self.assertNotEqual(k.regel, "lex superior")

    def test_emrk_ist_gleichrangig_mit_bundesgesetz(self) -> None:
        """h.M.: Voelkervertrag gilt im Rang des Zustimmungsgesetzes (BVerfGE 111, 307)."""
        self.assertEqual(rank_value("international_human_rights"), rank_value("federal_statute"))

    def test_schreibvarianten_werden_zusammengefuehrt(self) -> None:
        self.assertEqual(rank_value("FEDERAL_STATUTORY_LAW"), rank_value("federal_statute"))
        self.assertEqual(canonical_rank("FEDERAL_STATUTORY_LAW"), "federal_statute")

    def test_unbekannter_rang_wird_nicht_geraten(self) -> None:
        self.assertIsNone(rank_value("voellig_neu"))
        self.assertEqual(canonical_rank("voellig_neu"), "UNBEKANNT")
        self.assertEqual(canonical_rank(""), "UNBEKANNT")

    def test_praezedenzien_sind_keine_normen(self) -> None:
        self.assertFalse(is_norm_rank("judicial_precedent"))
        self.assertFalse(is_norm_rank("international_court"))
        self.assertTrue(is_norm_rank("federal_statute"))


class LexSuperiorTest(unittest.TestCase):
    def test_hoeherrangiges_gewinnt(self) -> None:
        k = resolve(NormRef("GG_Art_31", "constitutional"),
                    NormRef("BGB_FAM_Sec_1666a", "federal_statute"))
        self.assertEqual(k.regel, REGEL_SUPERIOR)
        self.assertEqual(k.gewinner, "GG_Art_31")

    def test_rangfolge_ist_richtungssymmetrisch(self) -> None:
        a = NormRef("GG_Art_31", "constitutional")
        b = NormRef("BGB_FAM_Sec_1666a", "federal_statute")
        self.assertEqual(resolve(a, b).gewinner, resolve(b, a).gewinner)

    def test_gleicher_rang_ist_kein_superior_fall(self) -> None:
        k = resolve(NormRef("EMRK_Art_8", "international_human_rights"),
                    NormRef("BDSG_Sec_1", "federal_statute"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIsNone(k.gewinner)
        self.assertIn("gleicher Rang", k.begruendung)

    def test_praezedenzien_liefern_keinen_rangvergleich(self) -> None:
        k = resolve(NormRef("BGH_A", "judicial_precedent"),
                    NormRef("BGH_B", "judicial_precedent"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIn("keine Normen", k.begruendung)

    def test_unbekannter_rang_wird_gemeldet(self) -> None:
        k = resolve(NormRef("X", "voellig_neu"), NormRef("Y", "federal_statute"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIn("nicht bestimmbar", k.begruendung)


class LexSpecialisTest(unittest.TestCase):
    def test_obermenge_belegt_spezialitaet(self) -> None:
        k = resolve(
            NormRef("A", "federal_statute",
                    features=("verwaltungsakt", "schriftform", "begruendung")),
            NormRef("B", "federal_statute", features=("verwaltungsakt", "schriftform")),
        )
        self.assertEqual(k.regel, REGEL_SPECIALIS)
        self.assertEqual(k.gewinner, "A")
        self.assertIn("begruendung", k.begruendung)

    def test_hoehere_merkmalszahl_ohne_obermenge_ist_keine_spezialitaet(self) -> None:
        """Art. 5 Abs. 3 GG und Art. 8 GG sind verschieden, nicht enger/weiter."""
        k = resolve(
            NormRef("GG_Art_5_3", "constitutional",
                    features=("wissenschaft", "freiheit", "schrankenlos")),
            NormRef("GG_Art_8", "constitutional",
                    features=("versammlung", "friedlich", "ohne_waffen")),
        )
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIn("keine Obermenge", k.begruendung)

    def test_ungleiche_merkmalszahl_ohne_obermenge_ist_keine_spezialitaet(self) -> None:
        """Der Fall, den eine blosse Zahlenregel falsch entscheidet.

        Art. 5 Abs. 3 GG (3 Merkmale) gegen Art. 8 GG (2 Merkmale): die
        Wissenschaftsfreiheit ist nicht die engere Fassung der
        Versammlungsfreiheit. Ein `specificity >`-Vergleich wuerde sie
        trotzdem ueberordnen — und damit eine Aehnlichkeit behaupten, die
        nicht besteht.
        """
        k = resolve(
            NormRef("GG_Art_5_3", "constitutional",
                    features=("wissenschaft", "freiheit", "schrankenlos")),
            NormRef("GG_Art_8", "constitutional", features=("versammlung", "friedlich")),
        )
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIsNone(k.gewinner)
        self.assertIn("keine Merkmals-Obermenge", k.begruendung)

    def test_unbenannte_merkmale_verhindern_die_entscheidung(self) -> None:
        k = resolve(NormRef("A", "federal_statute"), NormRef("B", "federal_statute"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIn("Merkmale nicht benannt", k.begruendung)

    def test_spezialitaet_durchbricht_keinen_rang(self) -> None:
        """Die speziellere Norm verliert, wenn sie niederrangig ist."""
        k = resolve(
            NormRef("Spezial", "federal_statute",
                    features=("a", "b", "c", "d")),
            NormRef("Allgemein", "constitutional", features=("a",)),
        )
        self.assertEqual(k.regel, REGEL_SUPERIOR)
        self.assertEqual(k.gewinner, "Allgemein")


class LexPosteriorTest(unittest.TestCase):
    def test_juengere_norm_gewinnt(self) -> None:
        k = resolve(
            NormRef("alt", "federal_statute", valid_from="2005-10-01"),
            NormRef("neu", "federal_statute", valid_from="2021-06-10"),
        )
        self.assertEqual(k.regel, REGEL_POSTERIOR)
        self.assertEqual(k.gewinner, "neu")

    def test_ohne_belegtes_datum_keine_entscheidung(self) -> None:
        k = resolve(NormRef("a", "federal_statute"), NormRef("b", "federal_statute"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)
        self.assertIn("kein belegtes Inkrafttreten", k.begruendung)

    def test_gleiches_datum_entscheidet_nichts(self) -> None:
        k = resolve(NormRef("a", "federal_statute", valid_from="2020-01-01"),
                    NormRef("b", "federal_statute", valid_from="2020-01-01"))
        self.assertEqual(k.regel, REGEL_UNRESOLVED)


class ReihenfolgeTest(unittest.TestCase):
    def test_superior_geht_vor_specialis(self) -> None:
        """Wer Spezialitaet vor Rang stellt, laesst einfaches Recht Verfassungsrecht brechen."""
        k = resolve(
            NormRef("Spezial", "federal_statute", features=("a", "b", "c")),
            NormRef("Verfassung", "constitutional", features=("a",)),
        )
        self.assertEqual(k.regel, REGEL_SUPERIOR)

    def test_specialis_geht_vor_posterior(self) -> None:
        k = resolve(
            NormRef("spezial_alt", "federal_statute",
                    valid_from="2000-01-01", features=("a", "b")),
            NormRef("allgemein_neu", "federal_statute",
                    valid_from="2020-01-01", features=("a",)),
        )
        self.assertEqual(k.regel, REGEL_SPECIALIS)
        self.assertEqual(k.gewinner, "spezial_alt")

    def test_genau_eine_regel_wird_genannt(self) -> None:
        k = resolve(NormRef("a", "constitutional"), NormRef("b", "federal_statute"))
        self.assertIn(k.regel, {REGEL_SUPERIOR, REGEL_SPECIALIS, REGEL_POSTERIOR, REGEL_UNRESOLVED})


class AusgabeTest(unittest.TestCase):
    def test_offene_werden_getrennt_gezaehlt(self) -> None:
        ks = [
            resolve(NormRef("a", "constitutional"), NormRef("b", "federal_statute")),
            resolve(NormRef("c", "federal_statute"), NormRef("d", "federal_statute")),
        ]
        self.assertEqual(len(offene(ks)), 1)
        md = render_markdown(ks)
        self.assertIn("2 Paare: **1 entschieden**, **1 offen**", md)
        self.assertIn("## Offen", md)

    def test_offene_ausgabe_nennt_die_geprueften_regeln(self) -> None:
        md = render_markdown([resolve(NormRef("a", "federal_statute"),
                                      NormRef("b", "federal_statute"))])
        self.assertIn("Keine Regel greift", md)

    def test_as_dict_ist_vollstaendig(self) -> None:
        k = resolve(NormRef("a", "constitutional"), NormRef("b", "federal_statute"))
        d = k.as_dict()
        self.assertEqual(set(d), {"a", "b", "regel", "gewinner", "begruendung",
                                  "alternativen", "offen"})
        self.assertEqual(d["gewinner"], "a")


class GueltigkeitTest(unittest.TestCase):
    def test_norm_gilt_nur_im_intervall(self) -> None:
        import datetime as dt

        n = NormRef("x", "federal_statute", valid_from="2000-01-01", valid_until="2010-01-01")
        self.assertFalse(n.gilt_am(dt.date(1999, 12, 31)))
        self.assertTrue(n.gilt_am(dt.date(2000, 1, 1)))
        self.assertTrue(n.gilt_am(dt.date(2009, 12, 31)))
        self.assertFalse(n.gilt_am(dt.date(2010, 1, 1)))


if __name__ == "__main__":
    unittest.main()
