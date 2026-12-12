"""Tests fuer `corpus.geltungsanordnungen`.

Der Anlass: `statute_epochs.json` kennt fuenf Instrumente, und die Luecke wurde
als „Daten nicht vorhanden" berichtet. Das ist zu pauschal — ein Teil steht im
Korpus: Art. 99 DSGVO („Sie gilt ab dem 25. Mai 2018"), Art. 93 DSA, § 15 IFG.

Vier Fehler sind hier festgehalten, weil jeder den Befund verzerrt haette:

1. **Ordinalzahl als Satzende.** `25. Mai` wurde zu `25.` + `Mai 2018`
   zerschnitten; der Datumstreffer fiel weg.
2. **Praefix als Satz.** `_GANZ` endet mit dem Jahr, also fehlte „in Kraft"
   im Treffer und § 15 IFG galt als `efficacy` statt `inforce`.
3. **Pronomen ohne Kontext.** „Sie gilt ab …" ist nur dann eine Anordnung,
   wenn der vorige Satz das Instrument benennt.
4. **Relativ als Fund.** „tritt am zwanzigsten Tag nach der Veroeffentlichung
   in Kraft" ist ein Beleg — aber kein Datum. Wer ihn als Datum ausgibt,
   erfindet eines.
"""

from __future__ import annotations

import unittest

from corpus.geltungsanordnungen import anordnungen, pruefe


class EinzelsatzTest(unittest.TestCase):
    def test_absolutes_datum_mit_subjekt(self) -> None:
        text = "Diese Verordnung gilt ab dem 17. Februar 2024."
        funde = anordnungen(text, "DSA_Art_93")
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0]["datum"], "2024-02-17")
        self.assertEqual(funde[0]["art"], "efficacy")
        self.assertTrue(funde[0]["sicher"])

    def test_ordinalzahl_wird_nicht_als_satzende_gelesen(self) -> None:
        """`25. Mai` ist eine Ordinalzahl. Ein Segmentierer, der am Punkt
        trennt, verliert das Datum — genau das passierte bei der DSGVO."""
        text = (
            "Es wird eine Verordnung erlassen. Sie gilt ab dem 25. Mai 2018. "
            "Danach ist Schluss."
        )
        funde = anordnungen(text, "DSGVO_Art_99")
        self.assertEqual([f["datum"] for f in funde if f["datum"]], ["2018-05-25"])

    def test_ordinalzahl_bleibt_im_satz(self) -> None:
        """Die Segmentierung selbst: `2018.` beendet den Satz, `25.` nicht.

        Das ist der Kern — beide sehen fuer einen reinen Lookbehind gleich aus
        (Ziffer + Punkt). Unterschieden wird am naechsten Wort.
        """
        from corpus.geltungsanordnungen import _segmente

        teile = _segmente("Sie gilt ab dem 25. Mai 2018. Danach ist Schluss.")
        self.assertEqual(len(teile), 2)
        self.assertEqual(teile[0], "Sie gilt ab dem 25. Mai 2018")

    def test_inforce_kommt_aus_dem_ganzen_satz(self) -> None:
        """`tritt am 1. Januar 2006 in Kraft` — das Wort steht hinter dem Jahr.

        Ein Treffer, der mit dem Jahr endet, enthaelt „in Kraft" nicht. Die
        Art muss deshalb aus dem Satz kommen, nicht aus dem Treffer.
        """
        funde = anordnungen("Dieses Gesetz tritt am 1. Januar 2006 in Kraft.", "IFG_Sec_15")
        self.assertEqual(funde[0]["art"], "inforce")

    def test_relativ_hat_kein_datum(self) -> None:
        text = "Diese Verordnung tritt am zwanzigsten Tag nach ihrer Veroeffentlichung in Kraft."
        funde = anordnungen(text, "DSGVO_Art_99")
        self.assertTrue(funde)
        self.assertTrue(all(f["datum"] is None for f in funde))
        self.assertIn("relativ", {f["art"] for f in funde})

    def test_pronomen_ohne_kontext_zaehlt_nicht(self) -> None:
        """„Sie gilt ab dem 1. Januar 2020" ohne Instrument davor ist kein
        Beleg — „Sie" kann alles sein."""
        funde = anordnungen("Sie gilt ab dem 1. Januar 2020.", "X_Sec_1")
        self.assertEqual([f for f in funde if f["datum"]], [])

    def test_pronomen_mit_kontext_zaehlt(self) -> None:
        text = "Es wird eine Verordnung erlassen. Sie gilt ab dem 25. Mai 2018."
        funde = anordnungen(text, "DSGVO_Art_99")
        daten = [f["datum"] for f in funde if f["datum"]]
        self.assertEqual(daten, ["2018-05-25"])
        self.assertFalse(funde[0]["sicher"], "Pronomen ist kein benanntes Subjekt")

    def test_gestaffelte_geltung_wird_getrennt_erfasst(self) -> None:
        text = (
            "Diese Verordnung gilt ab dem 2. August 2026. "
            "Die Kapitel I und II gelten ab dem 2. Februar 2025."
        )
        funde = anordnungen(text, "EU_AI_ACT_Art_113")
        arten = {f["art"] for f in funde}
        self.assertIn("gestaffelt", arten)
        gestaffelt = [f for f in funde if f["art"] == "gestaffelt"]
        self.assertEqual(gestaffelt[0]["datum"], "2025-02-02")
        self.assertIn("Kapitel", gestaffelt[0]["umfang"])

    def test_fremdbezug_wird_erkannt(self) -> None:
        text = (
            "Dieser Vertrag tritt am Tag des Inkrafttretens des Vertrags von "
            "Lissabon in Kraft."
        )
        funde = anordnungen(text, "EUV_Art_55")
        self.assertIn("fremdbezug", {f["art"] for f in funde})

    def test_unbekannter_monat_ergibt_kein_datum(self) -> None:
        funde = anordnungen("Dieses Gesetz tritt am 1. Quark 2006 in Kraft.", "X_Sec_1")
        self.assertTrue(all(f["datum"] is None for f in funde))


class KorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.e = pruefe()

    def test_dsgvo_und_dsa_sind_eindeutig(self) -> None:
        """Beide tragen ihr Anwendungsdatum woertlich im Text."""
        self.assertIn("DSGVO", self.e["eindeutig"])
        self.assertEqual(self.e["eindeutig"]["DSGVO"]["daten"], ["2018-05-25"])
        self.assertIn("DSA", self.e["eindeutig"])
        self.assertEqual(self.e["eindeutig"]["DSA"]["daten"], ["2024-02-17"])

    def test_ai_act_ist_mehrdeutig_und_das_ist_der_befund(self) -> None:
        """Ein Datum waere hier eine Auswahl aus vier."""
        mehrdeutig = {m["instrument"]: m for m in self.e["mehrdeutig"]}
        self.assertIn("EU_AI_ACT", mehrdeutig)
        info = mehrdeutig["EU_AI_ACT"]
        self.assertGreaterEqual(len(info["gestaffelt"]), 2)

    def test_euv_ist_mehrdeutig_wegen_fremdbezug(self) -> None:
        mehrdeutig = {m["instrument"]: m for m in self.e["mehrdeutig"]}
        self.assertIn("EUV", mehrdeutig)
        self.assertTrue(mehrdeutig["EUV"]["fremdbezug"])

    def test_eindeutig_und_mehrdeutig_ueberschneiden_sich_nicht(self) -> None:
        a = set(self.e["eindeutig"])
        b = {m["instrument"] for m in self.e["mehrdeutig"]}
        self.assertEqual(a & b, set())

    def test_jeder_eindeutige_fund_hat_einen_beleg(self) -> None:
        for instrument, info in self.e["eindeutig"].items():
            with self.subTest(instrument=instrument):
                self.assertTrue(info["belege"])
                for f in info["belege"]:
                    self.assertTrue(f["norm"])
                    self.assertEqual(f["umfang"], "instrument")

    def test_zahlen_sind_nicht_erfunden_hoch(self) -> None:
        """Der Befund ist klein. Steigt er stark, ist der Parser zu grosszuegig."""
        self.assertLessEqual(len(self.e["eindeutig"]), 10)
        self.assertLessEqual(
            self.e["mit_anordnung"] + len(self.e["ohne_anordnung"]),
            self.e["instrumente"],
        )


if __name__ == "__main__":
    unittest.main()
