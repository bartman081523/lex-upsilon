"""Erweiterung des Norm-Regel-Schemas um die fehlenden Staatsgewalten.

Die vier urspruenglichen Module deckten Legislative (Verfahren), Verwaltungsakt,
Rechnungshof und Art. 100 GG ab. Gemessen fehlten: Staatsoberhaupt,
Bundesregierung, Parlamentsrechte, foederale Kompetenzordnung, justizielle
Garantien, Verwaltungsverfahren jenseits des VA, sowie die Aufsichtsebene
(Datenschutz, KI, Haushalt) und die europaeische/internationale Schicht.

Dieses Skript ist einmalig ausgefuehrt worden und danach in das Schema
uebergegangen. Es bleibt als Beleg, welche Normen warum gewaehlt wurden — das
Schema selbst traegt nur noch die Daten.
"""

from __future__ import annotations

import json
import os

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "norm_rule_schema.json")


def _stage(name, stage, ask, norm, evidence, bottom, detail):
    return {
        "name": name,
        "stage": stage,
        "ask": ask,
        "norm": norm,
        "evidence": evidence,
        "bottom": bottom,
        "bottom_detail": detail,
    }


NEW_MODULES = {
    # ---------------------------------------------------------------- Legislative
    "gesetzgebungskompetenz": {
        "title": "Gesetzgebungskompetenz: ausschliesslich und konkurrierend (Art. 70-74 GG)",
        "target_norms": ["GG_Art_70", "GG_Art_71", "GG_Art_72", "GG_Art_73", "GG_Art_74", "GG_Art_31"],
        "stages": [
            _stage("zuständigkeitsvermutung", 0,
                   "Fehlende Bundeskompetenz verschiebt die Gesetzgebung auf die Laender",
                   "GG_Art_70", "bundeskompetenz_nicht_vermutet",
                   "KEINE_BUNDESKOMPETENZ", "Art. 70 Abs. 1 GG: Laender haben das Recht der Gesetzgebung, soweit das GG nichts anderes bestimmt"),
            _stage("ausschliessliche_kompetenz", 1,
                   "Bei ausschliesslicher Gesetzgebung ist die Materie im Katalog gedeckt",
                   "GG_Art_71", "materie_in_ausschliesslichem_katalog",
                   "NICHT_IM_AUSSCHLIESSLICHEN_KATALOG", "Art. 71/73 GG: Materie faellt nicht unter die ausschliessliche Gesetzgebung des Bundes"),
            _stage("konkurrierende_kompetenz", 2,
                   "Bei konkurrierender Gesetzgebung ist die Sperrwirkung beachtet",
                   "GG_Art_72", "sperrwirkung_beachtet",
                   "SPERRWIRKUNG_VERLETZT", "Art. 72 Abs. 1 GG: Landesrecht ist gesperrt, solange der Bund von seiner Kompetenz Gebrauch gemacht hat"),
            _stage("erforderlichkeit_bundesrecht", 3,
                   "Bei Abweichungsgesetzgebung ist die Erforderlichkeit dargelegt",
                   "GG_Art_72", "erforderlichkeit_dargelegt",
                   "ERFORDERLICHKEIT_NICHT_DARGELEGT", "Art. 72 Abs. 2 GG: Bundesrecht nur zur Herstellung gleichwertiger Lebensverhaeltnisse oder Wahrung der Rechtseinheit"),
            _stage("kollisionsregel", 4,
                   "Bei Rangkonflikt ist der Vorrang des Bundesrechts beachtet",
                   "GG_Art_31", "bundesrecht_vorrang_beachtet",
                   "RANGKOLLISION_NICHT_AUFGELOEST", "Art. 31 GG: Bundesrecht bricht Landesrecht"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Exekutive I
    "bundesregierung": {
        "title": "Bundesregierung: Kanzlerwahl, Ressortprinzip, Vertrauensfrage (Art. 62-69 GG)",
        "target_norms": ["GG_Art_62", "GG_Art_63", "GG_Art_64", "GG_Art_65", "GG_Art_66", "GG_Art_67", "GG_Art_68"],
        "stages": [
            _stage("kanzlerwahl", 0,
                   "Der Kanzler ist mit der erforderlichen Mehrheit gewaehlt",
                   "GG_Art_63", "kanzler_mit_mehrheit_gewaehlt",
                   "KANZLERWAHL_UNGUELTIG", "Art. 63 GG: Wahl ohne Mehrheit der Mitglieder des Bundestages"),
            _stage("ministerernennung", 1,
                   "Minister sind auf Vorschlag des Kanzlers ernannt",
                   "GG_Art_64", "minister_auf_vorschlag_ernannt",
                   "ERNENNUNG_FORMFEHLERHAFT", "Art. 64 Abs. 1 GG: Ernennung nur auf Vorschlag des Bundeskanzlers"),
            _stage("ressortprinzip", 2,
                   "Ressortgrenzen sind eingehalten oder Richtlinienentscheidung liegt vor",
                   "GG_Art_65", "ressortgrenzen_eingehalten",
                   "RESSORTPRINZIP_VERLETZT", "Art. 65 S. 2 GG: Ressortfuehrung in eigener Verantwortung, Richtlinien im Streitfall"),
            _stage("vertrauensfrage", 3,
                   "Bei Vertrauensfrage ist das Verfahren nach Art. 68 GG gewahrt",
                   "GG_Art_68", "vertrauensfrage_verfahren_gewahrt",
                   "VERTRAUENSFRAGE_VERFAHRENSFEHLER", "Art. 68 GG: Antrag, Frist, Aufloesungsentscheidung"),
            _stage("ministeranklage", 4,
                   "Bei Amtsenthebung ist der Weg nach Art. 61 GG beschritten",
                   "GG_Art_61", "ministeranklage_weg_beschritten",
                   "AMTSENTHEBUNG_OHNE_VERFAHREN", "Art. 61 GG: Anklage vor dem BVerfG, nicht durch einfachen Beschluss"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Exekutive II
    "bundespraesident": {
        "title": "Bundespraesident: Wahl, Gegenzeichnung, Immunitaet (Art. 54-61 GG)",
        "target_norms": ["GG_Art_54", "GG_Art_55", "GG_Art_56", "GG_Art_58", "GG_Art_59", "GG_Art_60", "GG_Art_61"],
        "stages": [
            _stage("wahlgremium", 0,
                   "Die Wahl ist von der Bundesversammlung durchgefuehrt",
                   "GG_Art_54", "wahl_durch_bundesversammlung",
                   "WAHLGREMIUM_FALSCH", "Art. 54 Abs. 1 GG: Wahl durch die Bundesversammlung, nicht durch den Bundestag allein"),
            _stage("waehlbarkeit", 1,
                   "Der Gewaehlte erfuellt die Waehlbarkeitsvoraussetzungen",
                   "GG_Art_54", "waehlbarkeit_gegeben",
                   "NICHT_WAHLBAR", "Art. 54 Abs. 1 GG: wahlberechtigt zum Bundestag und mindestens 40 Jahre alt"),
            _stage("amtseid", 2,
                   "Der Amtseid ist geleistet",
                   "GG_Art_56", "amtseid_geleistet",
                   "AMTSEID_FEHLT", "Art. 56 GG: Eid vor Bundestag und Bundesrat"),
            _stage("gegenzeichnung", 3,
                   "Anordnungen und Verfuegungen sind gegengezeichnet",
                   "GG_Art_58", "gegenzeichnung_erfolgt",
                   "GEGENZEICHNUNG_FEHLT", "Art. 58 S. 1 GG: Anordnungen beduerfen der Gegenzeichnung des Bundeskanzlers"),
            _stage("immunitaet", 4,
                   "Bei Strafverfolgung ist die Immunitaet beachtet",
                   "GG_Art_60", "immunitaet_beachtet",
                   "IMMUNITAET_VERLETZT", "Art. 60 Abs. 4 GG: Strafverfolgung nur nach Genehmigung des Bundestages"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Parlament
    "parlamentsrechte": {
        "title": "Parlamentsrechte: freies Mandat, Immunitaet, Indemnitaet, Untersuchung (Art. 38-48 GG)",
        "target_norms": ["GG_Art_38", "GG_Art_46", "GG_Art_47", "GG_Art_48", "GG_Art_44", "GG_Art_45c", "GG_Art_41"],
        "stages": [
            _stage("freies_mandat", 0,
                   "Der Abgeordnete ist an Auftraege nicht gebunden",
                   "GG_Art_38", "mandat_frei_ausgeuebt",
                   "MANDAT_GEBUNDEN", "Art. 38 Abs. 1 S. 2 GG: Vertreter des ganzen Volkes, an Auftraege nicht gebunden"),
            _stage("indemnitaet", 1,
                   "Wegen Aeusserungen im Parlament wird nicht verfolgt",
                   "GG_Art_46", "indemnitaet_beachtet",
                   "INDEMNITAET_VERLETZT", "Art. 46 Abs. 1 GG: keine Verfolgung wegen Abstimmung oder Aeusserung im Bundestag"),
            _stage("immunitaet_abgeordneter", 2,
                   "Bei Strafverfolgung ist die Genehmigung des Bundestages eingeholt",
                   "GG_Art_46", "immunitaet_genehmigt",
                   "IMMUNITAET_OHNE_GENEHMIGUNG", "Art. 46 Abs. 2 GG: Strafverfolgung nur mit Genehmigung des Bundestages"),
            _stage("untersuchungsausschuss", 3,
                   "Der Untersuchungsausschuss ist wirksam eingesetzt",
                   "GG_Art_44", "untersuchungsausschuss_eingesetzt",
                   "UNTERSUCHUNGSAUSSCHUSS_UNWIRKSAM", "Art. 44 Abs. 1 GG: Einsetzung auf Antrag eines Viertels der Mitglieder"),
            _stage("petitionsrecht", 4,
                   "Petitionen sind an den Ausschuss nach Art. 45c GG ueberwiesen",
                   "GG_Art_45c", "petition_ueberwiesen",
                   "PETITION_NICHT_BEFASST", "Art. 45c GG: Petitionsausschuss entscheidet ueber Befassung"),
            _stage("wahlpruefung", 5,
                   "Bei Wahlpruefung ist der Weg zum Bundestag und BVerfG gewahrt",
                   "GG_Art_41", "wahlpruefung_weg_gewahrt",
                   "WAHLPRUEFUNG_VERFAHRENSFEHLER", "Art. 41 GG: Pruefung durch den Bundestag, Beschwerde zum BVerfG"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Foederal
    "bundesrat_foederation": {
        "title": "Bundesrat und foederale Kompetenzordnung (Art. 50-53, 28, 30, 83-85 GG)",
        "target_norms": ["GG_Art_50", "GG_Art_51", "GG_Art_52", "GG_Art_53", "GG_Art_28", "GG_Art_30", "GG_Art_83", "GG_Art_84", "GG_Art_85"],
        "stages": [
            _stage("laenderbeteiligung", 0,
                   "Die Laender sind durch den Bundesrat beteiligt",
                   "GG_Art_50", "laender_durch_bundesrat_beteiligt",
                   "LAENDERBETEILIGUNG_FEHLT", "Art. 50 GG: Mitwirkung der Laender bei Gesetzgebung und Verwaltung des Bundes"),
            _stage("stimmengewichtung", 1,
                   "Die Stimmen sind gewichtet und einheitlich abgegeben",
                   "GG_Art_51", "stimmen_gewichtet_und_einheitlich",
                   "STIMMENGEWICHTUNG_FALSCH", "Art. 51 Abs. 2/3 GG: mindestens drei Stimmen je Land, einheitliche Abgabe"),
            _stage("kommunale_selbstverwaltung", 2,
                   "Die kommunale Selbstverwaltung ist nicht ausgehoehlt",
                   "GG_Art_28", "selbstverwaltung_gewahrt",
                   "SELBSTVERWALTUNG_AUSGEHOEHLT", "Art. 28 Abs. 2 GG: Gemeinden haben das Recht, Angelegenheiten der oertlichen Gemeinschaft selbst zu regeln"),
            _stage("verwaltungstraeger", 3,
                   "Der handelnde Verwaltungstraeger ist zustaendig",
                   "GG_Art_30", "verwaltungstraeger_zustaendig",
                   "UNZUSTAENDIGE_VERWALTUNG", "Art. 30 GG: Ausuebung staatlicher Befugnisse ist grundsaetzlich Sache der Laender"),
            _stage("landesausfuehrung", 4,
                   "Bei Ausfuehrung von Bundesgesetzen ist die Bundesaufsicht gewahrt",
                   "GG_Art_84", "bundesaufsicht_gewahrt",
                   "BUNDESAUFSICHT_VERLETZT", "Art. 84 GG: Ausfuehrung durch die Laender, Bundesaufsicht nur bei Gesetzesverstoss"),
            _stage("auftragsverwaltung", 5,
                   "Bei Auftragsverwaltung ist die Weisungsbindung beachtet",
                   "GG_Art_85", "weisungsbindung_beachtet",
                   "WEISUNGSBINDUNG_VERLETZT", "Art. 85 GG: Auftragsverwaltung unter Weisung der zustaendigen Bundesbehoerde"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Judikative
    "rechtsprechungsgarantien": {
        "title": "Justizielle Garantien (Art. 92, 97, 101, 103, 104 GG)",
        "target_norms": ["GG_Art_92", "GG_Art_97", "GG_Art_101", "GG_Art_103", "GG_Art_104", "GG_Art_19"],
        "stages": [
            _stage("richterliche_unabhaengigkeit", 0,
                   "Der entscheidende Richter ist sachlich und persoenlich unabhaengig",
                   "GG_Art_97", "richter_unabhaengig",
                   "UNABHAENGIGKEIT_BEEINTRAECHTIGT", "Art. 97 GG: Richter sind nur dem Gesetz unterworfen; keine Weisung im Einzelfall"),
            _stage("gesetzlicher_richter", 1,
                   "Der entscheidende Spruchkoerper ist gesetzlich bestimmt",
                   "GG_Art_101", "spruchkoerper_gesetzlich_bestimmt",
                   "ENTZUG_DES_GESETZLICHEN_RICHTERS", "Art. 101 Abs. 1 S. 2 GG: niemand darf seinem gesetzlichen Richter entzogen werden"),
            _stage("rechtliches_gehoer", 2,
                   "Die Beteiligten hatten Gelegenheit zur Aeusserung",
                   "GG_Art_103", "gehoer_gewaehrt",
                   "GEHOER_VERLETZT", "Art. 103 Abs. 1 GG: vor Gericht hat jeder Anspruch auf rechtliches Gehoer"),
            _stage("gesetzlichkeitsprinzip", 3,
                   "Die Sanktion stuetzt sich auf ein hinreichend bestimmtes Gesetz",
                   "GG_Art_103", "strafgesetz_bestimmt",
                   "KEINE_STRAFBARE_HANDLUNG", "Art. 103 Abs. 2 GG: keine Strafe ohne Gesetz (nullum crimen, nulla poena)"),
            _stage("freiheitsentziehung", 4,
                   "Bei Freiheitsentziehung ist die richterliche Anordnung beachtet",
                   "GG_Art_104", "richterliche_anordnung",
                   "FREIHEITSENTZIEHUNG_RECHTSWIDRIG", "Art. 104 Abs. 2 GG: ueber Zulaessigkeit entscheidet nur der Richter"),
            _stage("rechtsweggarantie", 5,
                   "Gegen den Akt ist ein Rechtsweg eroeffnet",
                   "GG_Art_19", "rechtsweg_eroeffnet",
                   "KEIN_RECHTSWEG", "Art. 19 Abs. 4 GG: gegen jede Rechtsverletzung durch die oeffentliche Gewalt ist der Rechtsweg eroeffnet"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Verfahren
    "verwaltungsverfahren": {
        "title": "Verwaltungsverfahren: Anhoerung, Bekanntgabe, Nichtigkeit, Aufhebung (VwVfG)",
        "target_norms": ["VWVFG_Sec_28", "VWVFG_Sec_41", "VWVFG_Sec_43", "VWVFG_Sec_44", "VWVFG_Sec_48", "VWVFG_Sec_49", "VWGO_Sec_80", "VWGO_Sec_123"],
        "stages": [
            _stage("anhoerung", 0,
                   "Der Betroffene ist vor der Entscheidung angehoert worden",
                   "VWVFG_Sec_28", "anhoerung_erfolgt_oder_entbehrlich",
                   "ANHOERUNG_UNTERLASSEN", "§ 28 VwVfG: Anhoerung vor belastendem VA; Entbehrlichkeit nur aus gesetzlichem Grund"),
            _stage("bekanntgabe", 1,
                   "Der Verwaltungsakt ist wirksam bekannt gegeben",
                   "VWVFG_Sec_41", "bekanntgabe_wirksam",
                   "BEKANNTGABE_UNWIRKSAM", "§ 41 VwVfG: Wirksamkeit tritt mit Bekanntgabe ein"),
            _stage("bestimmtheit_und_form", 2,
                   "Der Verwaltungsakt ist hinreichend bestimmt und in der richtigen Form",
                   "VWVFG_Sec_37", "hinreichend_bestimmt",
                   "BESTIMMTHEIT_FEHLT", "§ 37 VwVfG: hinreichende Bestimmtheit der Regelung"),
            _stage("nichtigkeit", 3,
                   "Es liegt kein Nichtigkeitsgrund vor",
                   "VWVFG_Sec_44", "kein_nichtigkeitsgrund",
                   "VERWALTUNGSAKT_NICHTIG", "§ 44 VwVfG: Nichtigkeit bei besonders schweren Fehlern"),
            _stage("ruecknahme_ermessen", 4,
                   "Bei Ruecknahme ist Vertrauensschutz und Ermessen geprueft",
                   "VWVFG_Sec_48", "ruecknahme_ermessen_geprueft",
                   "RUECKNAHME_ERMESSENSAUSFALL", "§ 48 VwVfG: Ruecknahme im Ermessen, Vertrauensschutz zu pruefen"),
            _stage("aufhebung_gegenleistung", 5,
                   "Bei Widerruf ist die Gegenleistung abgewaegt",
                   "VWVFG_Sec_49", "gegenleistung_abgewogen",
                   "WIDERRUF_OHNE_ABWAEGUNG", "§ 49 VwVfG: Widerruf nur bei gesetzlich benannten Gruenden"),
            _stage("aufschiebende_wirkung", 6,
                   "Der Rechtsbehelf hat aufschiebende Wirkung oder ist sofort vollziehbar",
                   "VWGO_Sec_80", "aufschiebende_wirkung_beachtet",
                   "SOFORTVOLLZUG_UNGERECHTFERTIGT", "§ 80 VwGO: Widerspruch und Anfechtungsklage haben aufschiebende Wirkung"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Datenschutz
    "datenschutz_aufsicht": {
        "title": "Datenschutzaufsicht: Rechtsgrundlage, DSFA, Beschwerde, Bussgeld (DSGVO)",
        "target_norms": ["DSGVO_Art_6", "DSGVO_Art_22", "DSGVO_Art_35", "DSGVO_Art_57", "DSGVO_Art_58", "DSGVO_Art_77", "DSGVO_Art_83"],
        "stages": [
            _stage("rechtsgrundlage", 0,
                   "Die Verarbeitung stuetzt sich auf eine Rechtsgrundlage",
                   "DSGVO_Art_6", "rechtsgrundlage_vorhanden",
                   "KEINE_RECHTSGRUNDLAGE", "Art. 6 DSGVO: Verarbeitung nur auf eine der abschliessend genannten Grundlagen"),
            _stage("automatisierte_entscheidung", 1,
                   "Bei automatisierter Entscheidung ist die Ausnahme oder Schutzvorkehrung belegt",
                   "DSGVO_Art_22", "schutzvorkehrung_bei_automation",
                   "AUTOMATISIERTE_ENTSCHEIDUNG_UNZULAESSIG", "Art. 22 DSGVO: Recht auf menschliche Interaktion und Widerspruch"),
            _stage("datenschutzfolgenabschaetzung", 2,
                   "Bei hohem Risiko ist eine Folgenabschaetzung durchgefuehrt",
                   "DSGVO_Art_35", "folgenabschaetzung_durchgefuehrt",
                   "DSFA_FEHLT", "Art. 35 DSGVO: Abschaetzung vor risikoreicher Verarbeitung"),
            _stage("aufsichtsbehoerde", 3,
                   "Die Aufsichtsbehoerde ist zustaendig und hat ihre Aufgaben abgegrenzt",
                   "DSGVO_Art_57", "aufsichtsbehoerde_zustaendig",
                   "AUFSICHT_UNZUSTAENDIG", "Art. 57 DSGVO: Aufgaben der Aufsichtsbehoerde, keine Aufgabenvermischung"),
            _stage("abhilfebefugnis", 4,
                   "Die Anordnung ist von einer Abhilfebefugnis gedeckt",
                   "DSGVO_Art_58", "abhilfebefugnis_gedeckt",
                   "KEINE_ABHILFEBEFUGNIS", "Art. 58 DSGVO: Katalog der Abhilfebefugnisse, keine Erfindung von Befugnissen"),
            _stage("beschwerderecht", 5,
                   "Die Beschwerde ist angenommen und der Weg zur Justiz gewahrt",
                   "DSGVO_Art_77", "beschwerde_angenommen",
                   "BESCHWERDE_VEREITELT", "Art. 77 DSGVO: Beschwerderecht bei jeder Aufsichtsbehoerde"),
            _stage("bussgeld_bemessung", 6,
                   "Bei Bussgeld ist der Katalog und die Bemessung beachtet",
                   "DSGVO_Art_83", "bussgeld_bemessen",
                   "BUSSGELD_RECHTSWIDRIG", "Art. 83 DSGVO: Wirksamkeit, Verhaeltnismaessigkeit, Kriterienkatalog"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- KI-Aufsicht
    "ki_aufsicht": {
        "title": "KI-Aufsicht: verbotene Praktiken, Risikomanagement, Aufsicht, Marktueberwachung (EU AI Act)",
        "target_norms": ["EU_AI_ACT_Art_5", "EU_AI_ACT_Art_6", "EU_AI_ACT_Art_9", "EU_AI_ACT_Art_14", "EU_AI_ACT_Art_70", "EU_AI_ACT_Art_74"],
        "stages": [
            _stage("verbotene_praktik", 0,
                   "Das System faellt unter keine verbotene Praktik",
                   "EU_AI_ACT_Art_5", "keine_verbotene_praktik",
                   "VERBOTENE_KI_PRAKTIK", "Art. 5 AI Act: verbotene Praktiken sind nicht durch Bedingungen heilbar"),
            _stage("risikoklassifikation", 1,
                   "Die Risikoklasse ist bestimmt und begruendet",
                   "EU_AI_ACT_Art_6", "risikoklasse_bestimmt",
                   "RISIKOKLASSE_UNBESTIMMT", "Art. 6 AI Act: Hochrisiko nach Anhang III oder Sicherheitskomponente"),
            _stage("risikomanagement", 2,
                   "Fuer Hochrisiko ist ein Risikomanagementsystem betrieben",
                   "EU_AI_ACT_Art_9", "risikomanagement_betrieben",
                   "RISIKOMANAGEMENT_FEHLT", "Art. 9 AI Act: kontinuierlicher, iterativer Prozess"),
            _stage("menschliche_aufsicht", 3,
                   "Menschliche Aufsicht ist wirksam eingerichtet",
                   "EU_AI_ACT_Art_14", "menschliche_aufsicht_gewaehrleistet",
                   "AUFSICHT_NUR_FORMAL", "Art. 14 AI Act: Aufsicht muss Eingreifen und Aussetzen ermoeglichen"),
            _stage("marktueberwachung", 4,
                   "Die Marktueberwachungsbehoerde ist zustaendig und hat gehandelt",
                   "EU_AI_ACT_Art_70", "marktueberwachung_zustaendig",
                   "MARKTUeBERWACHUNG_UNZUSTAENDIG", "Art. 70 AI Act: Benennung und Befugnisse der Marktueberwachung"),
            _stage("beschwerde_und_meldung", 5,
                   "Beschwerden und Meldungen sind bearbeitet",
                   "EU_AI_ACT_Art_74", "beschwerde_bearbeitet",
                   "BESCHWERDE_NICHT_BEARBEITET", "Art. 74 AI Act: Marktueberwachung geht Hinweisen nach"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- Haushalt
    "haushalt_finanzkontrolle": {
        "title": "Haushalt und Finanzkontrolle (Art. 109, 110, 112, 114, 115 GG)",
        "target_norms": ["GG_Art_109", "GG_Art_110", "GG_Art_112", "GG_Art_114", "GG_Art_115"],
        "stages": [
            _stage("haushaltsplan", 0,
                   "Ausgaben stuetzen sich auf den Haushaltsplan oder eine Bewilligung",
                   "GG_Art_110", "haushaltsplan_deckt_ausgabe",
                   "AUSGABE_OHNE_HAUSHALTSGRUNDLAGE", "Art. 110 Abs. 2 GG: Ausgaben nur aufgrund des Haushaltsplanes oder einer Bewilligung"),
            _stage("notbewilligung", 1,
                   "Bei ueberplanmaessiger Ausgabe ist die Notbewilligung beachtet",
                   "GG_Art_112", "notbewilligung_beachtet",
                   "UEBERPLANMAESSIGE_AUSGABE", "Art. 112 GG: Zustimmung des Finanzministers, Unterrichtung des Bundestages"),
            _stage("kreditgrenze", 2,
                   "Bei Kreditaufnahme ist die Grenze und Ausnahme beachtet",
                   "GG_Art_115", "kreditgrenze_beachtet",
                   "KREDITGRENZE_UEBERSCHRITTEN", "Art. 115 Abs. 1 GG: Einnahmen aus Krediten begrenzt, Ausnahme nur bei Stoerung des gesamtwirtschaftlichen Gleichgewichts"),
            _stage("rechnungspruefung", 3,
                   "Der Rechnungshof hat die Rechnung geprueft",
                   "GG_Art_114", "rechnungspruefung_erfolgt",
                   "RECHNUNGSPRUEFUNG_UNTERLASSEN", "Art. 114 Abs. 1 GG: Pruefung der Rechnung und Wirtschaftlichkeit"),
            _stage("entlastung", 4,
                   "Die Entlastung ist auf gepruefter Grundlage beschlossen",
                   "GG_Art_114", "entlastung_auf_gepruefter_grundlage",
                   "ENTLASTUNG_OHNE_PRUEFUNG", "Art. 114 Abs. 1 GG: Entlastung durch Bundestag und Bundesrat auf Grund des Berichts"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- EMRK
    "emrk_garantien": {
        "title": "EMRK-Garantien: faires Verfahren, Privatleben, wirksame Beschwerde (Art. 3, 6, 8, 13, 35 EMRK)",
        "target_norms": ["EMRK_Art_3", "EMRK_Art_6", "EMRK_Art_8", "EMRK_Art_13", "EMRK_Art_35"],
        "stages": [
            _stage("folterverbot", 0,
                   "Die Behandlung erreicht nicht die Schwelle des Art. 3 EMRK",
                   "EMRK_Art_3", "behandlung_unter_schwelle",
                   "MENSCHENUNWUERDIGE_BEHANDLUNG", "Art. 3 EMRK: absolute Garantie, keine Abwaegung, kein Rechtfertigungsgrund"),
            _stage("faires_verfahren", 1,
                   "Das Verfahren ist fair, oeffentlich und innerhalb angemessener Frist",
                   "EMRK_Art_6", "verfahren_fair_und_fristgerecht",
                   "VERFAHREN_UNFAIR", "Art. 6 Abs. 1 EMRK: Waffengleichheit, Oeffentlichkeit, angemessene Frist"),
            _stage("privatleben", 2,
                   "Der Eingriff in das Privatleben ist gesetzlich vorgesehen und verhaeltnismaessig",
                   "EMRK_Art_8", "eingriff_gerechtfertigt",
                   "EINGRIFF_UNVERHAELTNISMAESSIG", "Art. 8 Abs. 2 EMRK: gesetzlich vorgesehen, notwendig in einer demokratischen Gesellschaft"),
            _stage("wirksame_beschwerde", 3,
                   "Eine wirksame Beschwerde auf nationaler Ebene stand offen",
                   "EMRK_Art_13", "wirksame_beschwerde_offen",
                   "KEINE_WIRKSAME_BESCHWERDE", "Art. 13 EMRK: wirksame Beschwerde vor einer nationalen Instanz"),
            _stage("erschoepfung_rechtsweg", 4,
                   "Der innerstaatliche Rechtsweg ist erschoepft oder unzumutbar",
                   "EMRK_Art_35", "rechtsweg_erschoepft",
                   "RECHTSWEG_NICHT_ERSCHOEPFT", "Art. 35 Abs. 1 EMRK: Zulaessigkeit nur nach Erschoepfung"),
        ],
        "priorities": [],
    },
    # ---------------------------------------------------------------- GRCh
    "grundrechte_charta": {
        "title": "EU-Grundrechtecharta: gute Verwaltung, Rechtsbehelf, Datenschutz (Art. 7, 8, 21, 41, 47, 52 GRCh)",
        "target_norms": ["GRCH_Art_7", "GRCH_Art_8", "GRCH_Art_21", "GRCH_Art_41", "GRCH_Art_47", "GRCH_Art_52"],
        "stages": [
            _stage("anwendungsbereich", 0,
                   "Der Sachverhalt liegt im Anwendungsbereich des Unionsrechts",
                   "GRCH_Art_51", "im_anwendungsbereich_der_union",
                   "CHARTA_NICHT_ANWENDBAR", "Art. 51 GRCh: Charta gilt bei Durchfuehrung des Unionsrechts"),
            _stage("gute_verwaltung", 1,
                   "Die Verwaltung hat unparteiisch, fair und fristgerecht gehandelt",
                   "GRCH_Art_41", "verwaltung_unparteiisch_und_fristgerecht",
                   "VERSTOSS_GEGEN_GUTE_VERWALTUNG", "Art. 41 GRCh: Recht auf gute Verwaltung, Begruendungspflicht, Akteneinsicht"),
            _stage("datenschutz_charta", 2,
                   "Die Datenverarbeitung ist rechtmaessig und zweckgebunden",
                   "GRCH_Art_8", "datenverarbeitung_rechtmaessig",
                   "DATENSCHUTZ_VERLETZT", "Art. 8 GRCh: Recht auf Schutz personenbezogener Daten, Zweckbindung"),
            _stage("gleichbehandlung", 3,
                   "Die Ungleichbehandlung hat einen sachlichen Grund",
                   "GRCH_Art_21", "sachlicher_grund_fuer_ungleichbehandlung",
                   "DISKRIMINIERUNG", "Art. 21 GRCh: Diskriminierungsverbot, Rechtfertigung nur bei sachlichem Grund"),
            _stage("wirksamer_rechtsbehelf", 4,
                   "Ein wirksamer Rechtsbehelf vor einem unabhaengigen Gericht stand offen",
                   "GRCH_Art_47", "rechtsbehelf_vor_unabhaengigem_gericht",
                   "KEIN_WIRKSAMER_RECHTSBEHELF", "Art. 47 GRCh: wirksamer Rechtsbehelf, unabhaengiges und unparteiisches Gericht"),
            _stage("schranken", 5,
                   "Die Einschraenkung ist gesetzlich vorgesehen und wahrt den Wesensgehalt",
                   "GRCH_Art_52", "schranken_gewahrt",
                   "SCHRANKEN_VERLETZT", "Art. 52 Abs. 1 GRCh: gesetzlich vorgesehen, Wesensgehalt, Verhaeltnismaessigkeit"),
        ],
        "priorities": [],
    },
}


def main() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)

    added = []
    for slug, spec in NEW_MODULES.items():
        if slug in schema["modules"]:
            raise SystemExit(f"Modul existiert bereits: {slug}")
        schema["modules"][slug] = spec
        added.append(slug)

    with open(SCHEMA_PATH, "w", encoding="utf-8") as fh:
        json.dump(schema, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    stages = sum(len(s["stages"]) for s in NEW_MODULES.values())
    norms = {n for s in NEW_MODULES.values() for n in s["target_norms"]}
    print(json.dumps(
        {"added_modules": len(added), "added_stages": stages, "added_norms": len(norms),
         "total_modules": len(schema["modules"]), "slugs": added},
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
