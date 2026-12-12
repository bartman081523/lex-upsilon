"""Zweite Erweiterung: Finanzverfassung, Bund-Länder-Verhaeltnis, Gerichts-
verfassung, Gesetzgebungsabschluss, Verteidigungsfall, Gemeinschaftsaufgaben.

Auswahlregel
------------
Aufgenommen wird, was eine *Entscheidung traegt*: eine Voraussetzung, die fehlen
kann, mit einem Abbruchgrund, der den Mangel benennt. Nicht aufgenommen wird,
was nur Verfahrensdetail ohne Entscheidungscharakter ist — etwa die
Geschaeftsordnung des Bundestages (Art. 40) oder die Wahlpruefung im Detail.
Diese Artikel bleiben Volltext und sind im Abdeckungsbericht als `NUR_TEXT`
ausgewiesen; das ist eine dokumentierte Grenze, kein stilles Loch.

Die Uebergangs- und Schlussbestimmungen (Art. 116-146) bleiben bewusst
ausgenommen: sie regeln den Uebergang von 1949, nicht laufende Staatsgewalt.
"""

from __future__ import annotations

import json
import os

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "norm_rule_schema.json")


def _s(name, stage, ask, norm, ev, bottom, detail):
    return {"name": name, "stage": stage, "ask": ask, "norm": norm,
            "evidence": ev, "bottom": bottom, "bottom_detail": detail}


NEW = {
    # ---------------------------------------------------------- Finanzverfassung
    "finanzverfassung": {
        "title": "Finanzverfassung: Steuergesetzgebung, Ertragshoheit, Finanzausgleich (Art. 104a-108, 106, 107, 111, 113 GG)",
        "target_norms": ["GG_Art_104a", "GG_Art_105", "GG_Art_106", "GG_Art_107", "GG_Art_108", "GG_Art_111", "GG_Art_113"],
        "stages": [
            _s("ausgabenlast", 0,
               "Die Ausgabenlast folgt der Aufgabenverteilung",
               "GG_Art_104a", "ausgabenlast_folgt_aufgaben",
               "AUSGABENLAST_FALSCH_ZUGEORDNET",
               "Art. 104a Abs. 1 GG: Bund und Laender tragen gesondert die Ausgaben fuer ihre Aufgaben"),
            _s("steuergesetzgebungskompetenz", 1,
               "Der Bund hat die Steuergesetzgebungskompetenz oder sie liegt bei den Laendern",
               "GG_Art_105", "steuerkompetenz_beachtet",
               "STEUERKOMPETENZ_VERLETZT",
               "Art. 105 GG: ausschliessliche, konkurrierende und Landeskompetenz sind getrennt"),
            _s("ertragshoheit", 2,
               "Die Ertragshoheit ist der gesetzlichen Zuordnung entsprechend verteilt",
               "GG_Art_106", "ertragshoheit_beachtet",
               "ERTRAGSHOHEIT_FALSCH",
               "Art. 106 GG: Zuordnung der Steuerertraege auf Bund, Laender und Gemeinden"),
            _s("finanzausgleich", 3,
               "Beim Laenderfinanzausgleich ist das Nivellierungsziel beachtet",
               "GG_Art_107", "finanzausgleich_beachtet",
               "FINANZAUSGLEICH_VERFEHLT",
               "Art. 107 Abs. 2 GG: angemessener Ausgleich der unterschiedlichen Finanzkraft"),
            _s("verwaltungskompetenz_steuern", 4,
               "Die Finanzverwaltung ist zustaendig oder die Auftragsverwaltung begruendet",
               "GG_Art_108", "finanzverwaltung_zustaendig",
               "FINANZVERWALTUNG_UNZUSTAENDIG",
               "Art. 108 GG: Bundesfinanzbehoerden, Landessfinanzbehoerden, Auftragsverwaltung"),
            _s("vorlaeufige_haushaltsfuehrung", 5,
               "Ohne beschlossenen Haushalt ist die vorlaeufige Fuehrung gedeckt",
               "GG_Art_111", "vorlaeufige_fuehrung_gedeckt",
               "KEINE_HAUSHALTSGRUNDLAGE",
               "Art. 111 GG: bis zum Haushaltsgesetz sind die notwendigen Ausgaben zulaessig"),
            _s("zustimmungsbeduerftige_ausgaben", 6,
               "Bei ausgabenerhoehenden Gesetzen ist die Zustimmung des Bundesrates beachtet",
               "GG_Art_113", "bundesrat_zustimmung_beachtet",
               "ZUSTIMMUNG_DES_BUNDESRATES_FEHLT",
               "Art. 113 GG: Gesetze mit Ausgabenwirkung beduerfen der Zustimmung des Bundesrates"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------- Bund-Laender
    "bund_laender_verhaeltnis": {
        "title": "Bund-Laender-Verhaeltnis: Parteien, Europa, Streitigkeiten, Amtshilfe (Art. 21-37 GG)",
        "target_norms": ["GG_Art_21", "GG_Art_23", "GG_Art_29", "GG_Art_32", "GG_Art_33", "GG_Art_35", "GG_Art_37"],
        "stages": [
            _s("parteienfreiheit", 0,
               "Die Gruendung und Betaetigung der Partei ist frei und die Parteien sind gleich behandelt",
               "GG_Art_21", "parteienfreiheit_und_gleichbehandlung",
               "PARTEIENUNRECHT",
               "Art. 21 Abs. 1 GG: Gruendung frei, gleiche Behandlung; Verbot nur durch das BVerfG"),
            _s("europaartikel", 1,
               "Bei Uebertragung von Hoheitsrechten ist die Struktursicherung beachtet",
               "GG_Art_23", "struktursicherung_beachtet",
               "INTEGRATIONSGRENZE_UEBERSCHRITTEN",
               "Art. 23 Abs. 1 S. 3 GG: nur bei Wahrung der Grundsatzstrukturen, Subsidiaritaet"),
            _s("neuordnung_des_bundesgebiets", 2,
               "Bei Gebietsaenderung ist das Verfahren nach Art. 29 GG gewahrt",
               "GG_Art_29", "gebietsaenderung_verfahren_gewahrt",
               "GEBIETSAENDERUNG_VERFAHRENSFEHLER",
               "Art. 29 GG: Volksabstimmung, Bundesgesetz mit Zustimmung des Bundesrates"),
            _s("amtshilfe", 3,
               "Die Amtshilfe ist rechtmaessig ersucht und geleistet",
               "GG_Art_35", "amtshilfe_rechtmaessig",
               "AMTSHILFE_RECHTSWIDRIG",
               "Art. 35 GG: Amtshilfe nur im Rahmen der Gesetze, Grenzen bei besonderen Gewaltverhaeltnissen"),
            _s("bundestreue", 4,
               "Beide Ebenen haben die Bundestreue beachtet",
               "GG_Art_37", "bundestreue_beachtet",
               "VERSTOSS_GEGEN_BUNDESTREUE",
               "Art. 37 GG: Bundeszwang als letztes Mittel, Treuepflicht zuerst"),
            _s("berufsbeamtentum", 5,
               "Die hergebrachten Grundsaetze des Berufsbeamtentums sind beachtet",
               "GG_Art_33", "hergebrachte_grundsaetze_beachtet",
               "BERUFSBEAMTENTUM_VERLETZT",
               "Art. 33 Abs. 5 GG: hergebrachte Grundsaetze des Berufsbeamtentums sind zu beruecksichtigen"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------- Gerichtsverfassung
    "gerichtsverfassung": {
        "title": "Gerichtsverfassung: Zustaendigkeiten, Rechtswege, Instanzen (Art. 94-102 GG)",
        "target_norms": ["GG_Art_94", "GG_Art_95", "GG_Art_96", "GG_Art_98", "GG_Art_99", "GG_Art_102"],
        "stages": [
            _s("verfassungsgericht_organstreit", 0,
               "Bei Verfassungsstreit ist die Zustaendigkeit des BVerfG gegeben",
               "GG_Art_93", "bverfg_zustaendig",
               "BVERFG_NICHT_ZUSTAENDIG",
               "Art. 93 GG: Zustaendigkeitskatalog, abschliessend zu lesen"),
            _s("oberste_gerichthoefe", 1,
               "Die Zustaendigkeit der obersten Gerichtshoefe ist nicht umgangen",
               "GG_Art_95", "oberste_gerichte_beachtet",
               "ZUSTAENDIGKEIT_UMGANGEN",
               "Art. 95 Abs. 1 GG: oberste Gerichtshoefe fuer ordentliche, Verwaltungs-, Finanz-, Arbeits- und Sozialgerichtsbarkeit"),
            _s("andere_gerichte", 2,
               "Bei Gerichten kraft Bundesrecht ist die Errichtung formell gedeckt",
               "GG_Art_96", "errichtung_formell_gedeckt",
               "GERICHT NICHT_VORGESEHEN",
               "Art. 96 GG: Errichtung durch Bundesgesetz, nur mit Zustimmung des Bundesrates"),
            _s("richterrechtliche_stellung", 3,
               "Die rechtliche Stellung der Richter ist nicht verschlechtert",
               "GG_Art_98", "richterstellung_gewahrt",
               "RICHTERSTELLUNG_VERSCHLECHTERT",
               "Art. 98 GG: Rechtsstellung der Richter, Versetzung nur durch richterliche Entscheidung"),
            _s("verfassungsstreitigkeit_laender", 4,
               "Bei Verfassungsstreit innerhalb eines Landes ist der Rechtsweg beachtet",
               "GG_Art_99", "landesstreit_rechtsweg_beachtet",
               "LANDESVERFASSUNGSSTREIT_FEHLGELEITET",
               "Art. 99 GG: Streitigkeiten koennen dem BVerfG oder einem anderen obersten Gericht zugewiesen werden"),
            _s("abschaffung_todesstrafe", 5,
               "Die Todesstrafe wird nicht verhaengt",
               "GG_Art_102", "keine_todesstrafe",
               "TODESSTRAFE_VERHAENGT",
               "Art. 102 GG: die Todesstrafe ist abgeschafft"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------- Gesetzgebungsabschluss
    "gesetzgebungsabschluss": {
        "title": "Gesetzgebungsabschluss: Verkuendung, Aenderungssperre, Gesetzgebungsnotstand (Art. 79, 81, 82 GG)",
        "target_norms": ["GG_Art_79", "GG_Art_81", "GG_Art_82"],
        "stages": [
            _s("verkuendung", 0,
               "Das Gesetz ist ordnungsgemaess ausgefertigt und verkuendet",
               "GG_Art_82", "verkuendung_ordnungsgemaess",
               "VERKUENDUNG_FEHLERHAFT",
               "Art. 82 GG: Ausfertigung, Verkuendung im Bundesgesetzblatt, Inkrafttreten"),
            _s("verfassungsaenderung_erschwert", 1,
               "Bei Verfassungsaenderung ist die Zweidrittelmehrheit und die Textaenderung beachtet",
               "GG_Art_79", "verfassungsaenderung_foermlich",
               "VERFASSUNGSAENDERUNG_UNZULAESSIG",
               "Art. 79 Abs. 1/2 GG: ausdrueckliche Textaenderung, 2/3-Mehrheit; Abs. 3 unanta stbar"),
            _s("ewigkeitsgarantie", 2,
               "Die Aenderung tastet die Grundprinzipien des Art. 79 Abs. 3 GG nicht an",
               "GG_Art_79", "ewigkeitsgarantie_beachtet",
               "EWIGKEITSGARANTIE_VERLETZT",
               "Art. 79 Abs. 3 GG: Gliederung in Laender, Mitwirkung der Laender, Art. 1 und 20 unveraenderbar"),
            _s("gesetzgebungsnotstand", 3,
               "Bei Gesetzgebungsnotstand sind die Voraussetzungen des Art. 81 GG erfuellt",
               "GG_Art_81", "gesetzgebungsnotstand_voraussetzungen",
               "GESETZGEBUNGSNOTSTAND_UNZULAESSIG",
               "Art. 81 GG: Antrag, Ablehnung, Fristen, Befristung des Zustands"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------- Verteidigungsfall
    "verteidigungsfall": {
        "title": "Verteidigungsfall: Feststellung, Befugnisse, Friedensschluss (Art. 115a-115l GG)",
        "target_norms": ["GG_Art_115a", "GG_Art_115b", "GG_Art_115c", "GG_Art_115d", "GG_Art_115e",
                          "GG_Art_115f", "GG_Art_115g", "GG_Art_115h", "GG_Art_115i", "GG_Art_115k", "GG_Art_115l"],
        "stages": [
            _s("feststellung", 0,
               "Der Verteidigungsfall ist foermlich festgestellt",
               "GG_Art_115a", "verteidigungsfall_festgestellt",
               "VERTEIDIGUNGSFALL_NICHT_FESTGESTELLT",
               "Art. 115a Abs. 1 GG: Feststellung durch Bundestag und Bundesrat mit 2/3-Mehrheit"),
            _s("verkuendung_feststellung", 1,
               "Die Feststellung ist verkuendet und der Tag bestimmt",
               "GG_Art_115a", "feststellung_verkuendet",
               "FESTSTELLUNG_NICHT_VERKUENDET",
               "Art. 115a Abs. 3 GG: Verkuendung im Bundesgesetzblatt, Eintritt mit Verkuendung"),
            _s("kommandogewalt", 2,
               "Die Befehls- und Kommandogewalt ist beim Bundeskanzler oder dem Verteidigungsminister",
               "GG_Art_115b", "kommandogewalt_beim_kanzler",
               "KOMMANDOGEWALT_FEHLGELEITET",
               "Art. 115b GG: Uebergang der Befehls- und Kommandogewalt auf den Bundeskanzler"),
            _s("gesetzgebungsbefugnis", 3,
               "Bei Eilgesetzgebung sind die Befugnisse des gemeinsamen Ausschusses beachtet",
               "GG_Art_115c", "eilgesetzgebung_beachtet",
               "EILGESETZGEBUNG_UNZULAESSIG",
               "Art. 115c GG: konkurrierende Gesetzgebung auch fuer Laendergebiete, befristete Geltung"),
            _s("wahlperiode", 4,
               "Die Wahlperiode ist verlaengert oder neu gewaehlt worden",
               "GG_Art_115h", "wahlperiode_geregelt",
               "WAHLPERIODE_UNGEKLAERT",
               "Art. 115h GG: Wahlperiode des Bundestages und Amtsdauer des Praesidenten"),
            _s("friedensschluss", 5,
               "Der Friedensschluss ist durch Gesetz geregelt",
               "GG_Art_115l", "friedensschluss_durch_gesetz",
               "FRIEDENSSCHLUSS_OHNE_GESETZ",
               "Art. 115l GG: Aufhebung des Verteidigungsfalls, Friedensschluss durch Bundesgesetz"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------- Gemeinschaftsaufgaben
    "gemeinschaftsaufgaben": {
        "title": "Gemeinschaftsaufgaben und Verwaltungszusammenarbeit (Art. 91a-91e GG)",
        "target_norms": ["GG_Art_91a", "GG_Art_91b", "GG_Art_91c", "GG_Art_91d", "GG_Art_91e"],
        "stages": [
            _s("gemeinschaftsaufgabe", 0,
               "Die Aufgabe faellt unter einen der gesetzlich bestimmten Bereiche",
               "GG_Art_91a", "aufgabe_im_katalog",
               "KEINE_GEMEINSCHAFTSAUFGABE",
               "Art. 91a Abs. 1 GG: Katalog (Hochschulen, regionale Wirtschaftsstruktur, Agrarstruktur, Kuestenschutz)"),
            _s("finanzierungsanteil", 1,
               "Die Kostenanteile von Bund und Laendern sind bestimmt",
               "GG_Art_91a", "kostenanteile_bestimmt",
               "KOSTENANTEIL_UNBESTIMMT",
               "Art. 91a Abs. 2 GG: Kostenaufteilung im Bundesgesetz angelegt"),
            _s("it_zusammenarbeit", 2,
               "Bei IT-Zusammenarbeit ist der Zweck gebunden",
               "GG_Art_91c", "it_zweck_gebunden",
               "IT_ZUSAMMENARBEIT_NICHT_GEDECKT",
               "Art. 91c GG: Zusammenarbeit bei informationstechnischen Systemen, Verbundsysteme"),
            _s("vergleichbarkeit", 3,
               "Bei Leistungsvergleichen ist die Vergleichbarkeit methodisch gesichert",
               "GG_Art_91d", "vergleichbarkeit_gesichert",
               "LEISTUNGSVERGLEICH_UNVERGLEICHBAR",
               "Art. 91d GG: Leistungsvergleich zwischen Bund und Laendern auf Grundlage von Erhebungsverfahren"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------- Verwaltungsorganisation
    "bundesverwaltung": {
        "title": "Bundesverwaltung: Behoerdenaufbau, Bundeswehr, Luftverkehr, Bahn (Art. 86-89 GG)",
        "target_norms": ["GG_Art_86", "GG_Art_87", "GG_Art_87a", "GG_Art_87d", "GG_Art_88", "GG_Art_89"],
        "stages": [
            _s("behoerdenaufbau", 0,
               "Der Behoerdenaufbau folgt der kompetenziellen Zuweisung",
               "GG_Art_86", "behoerdenaufbau_kompetenzkonform",
               "BEHOERDENAUFBAU_KOMPETENZWIDRIG",
               "Art. 86 GG: Bundesregierung fuehrt, soweit nichts anderes bestimmt ist, eigene Verwaltung"),
            _s("bundesunmittelbare_verwaltung", 1,
               "Bei bundesunmittelbarer Verwaltung ist die gesetzliche Errichtung gedeckt",
               "GG_Art_87", "bundesverwaltung_gesetzlich_errichtet",
               "BUNDESVERWALTUNG_OHNE_GRUNDLAGE",
               "Art. 87 Abs. 1/3 GG: Errichtung durch Bundesgesetz, Ausnahmen abschliessend"),
            _s("streitkraefte", 2,
               "Die Streitkraefte sind gesetzlich und im Haushalt begrenzt",
               "GG_Art_87a", "streitkraefte_gesetzlich_begrenzt",
               "STREITKRAEFTE_OHNE_GRUNDLAGE",
               "Art. 87a GG: Aufstellung nur zur Verteidigung, zahlenmaessig begrenzt, Haushaltsplan"),
            _s("sozialversicherungstraeger", 3,
               "Bei bundesunmittelbaren Sozialversicherungstraegern ist die Rechtsaufsicht beachtet",
               "GG_Art_87", "rechtsaufsicht_beachtet",
               "SOZIALVERSICHERUNG_UNTER_FEHLENDER_AUFSICHT",
               "Art. 87 Abs. 2 GG: bundesunmittelbare Traeger unterliegen der Rechtsaufsicht"),
            _s("notenbank_weisungsfreiheit", 4,
               "Die Notenbank ist weisungsfrei und ihre Aufgabe bestimmt",
               "GG_Art_88", "notenbank_weisungsfrei",
               "NOTENBANK_NICHT_WEISUNGSFREI",
               "Art. 88 GG: Bundesbank als Waehrungs- und Notenbank, Unabhaengigkeit gesetzlich ausgestaltet"),
        ],
        "priorities": [],
    },
}


def main() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    added = []
    for slug, spec in NEW.items():
        if slug in schema["modules"]:
            raise SystemExit(f"Modul existiert bereits: {slug}")
        schema["modules"][slug] = spec
        added.append(slug)
    with open(SCHEMA_PATH, "w", encoding="utf-8") as fh:
        json.dump(schema, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps(
        {"added_modules": len(added), "added_stages": sum(len(s["stages"]) for s in NEW.values()),
         "total_modules": len(schema["modules"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
