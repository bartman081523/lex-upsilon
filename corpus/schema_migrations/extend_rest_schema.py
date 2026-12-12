"""Dritte Erweiterung: Restartikel mit Entscheidungscharakter.

Auswahlregel (dieselbe wie in `extend_staatsorganisation_schema.py`): aufgenommen
wird, was eine Voraussetzung traegt, deren Fehlen geruegt werden kann. Nicht
aufgenommen wird Verfahrensdetail ohne Entscheidungsgehalt.

Was hier absichtlich NICHT steht, steht in `corpus/coverage_exclusions.json` mit
Begruendung — nicht weil es vergessen wurde, sondern weil eine ehrliche Grenze
besser ist als eine aufgeblaehte Zahl.
"""

from __future__ import annotations

import json
import os

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "norm_rule_schema.json")


def _s(name, stage, ask, norm, ev, bottom, detail):
    return {"name": name, "stage": stage, "ask": ask, "norm": norm,
            "evidence": ev, "bottom": bottom, "bottom_detail": detail}


NEW = {
    # ------------------------------------------------- Grundrechte: Rest
    "gr_wehrpflicht_verwirkung": {
        "title": "Wehrpflicht, Ersatzdienst und Grundrechtsverwirkung (Art. 12a, 17a, 18 GG)",
        "target_norms": ["GG_Art_12a", "GG_Art_17a", "GG_Art_18", "GG_Art_19"],
        "stages": [
            _s("wehrpflicht_schutzbereich", 0,
                   "Die Heranziehung zum Dienst beruht auf dem Wehrpflichtgesetz",
                   "GG_Art_12a", "heranziehung_gesetzlich_gedeckt",
                   "WEHRPFLICHT_OHNE_GRUNDLAGE",
                   "Art. 12a Abs. 1 GG: Maenner koennen zum Dienst in Streitkraeften verpflichtet werden"),
            _s("gewissenspruefung", 1,
                   "Bei Kriegsdienstverweigerung ist die Gewissenspruefung durchgefuehrt",
                   "GG_Art_12a", "gewissenspruefung_durchgefuehrt",
                   "GEWISSENSPRUEFUNG_UNTERLASSEN",
                   "Art. 12a Abs. 2 GG: Kriegsdienst mit der Waffe verweigern; Ersatzdienst"),
            _s("ersatzdienst", 2,
                   "Der Ersatzdienst ist gesetzlich geregelt und nicht laenger als der Wehrdienst",
                   "GG_Art_12a", "ersatzdienst_geregelt",
                   "ERSATZDIENST_RECHTSWIDRIG",
                   "Art. 12a Abs. 2 GG: Ersatzdienst nicht laenger als der Wehrdienst"),
            _s("verwirkung_nur_durch_bverfg", 3,
                   "Eine Grundrechtsverwirkung ist nur durch das BVerfG ausgesprochen",
                   "GG_Art_18", "verwirkung_durch_bverfg",
                   "VERWIRKUNG_OHNE_BVERFG",
                   "Art. 18 S. 2 GG: die Verwirkung wird nur durch das BVerfG ausgesprochen"),
            _s("verwirkung_begrenzt", 4,
                   "Die Verwirkung ist auf das engere Sachgebiet begrenzt",
                   "GG_Art_18", "verwirkung_begrenzt",
                   "VERWIRKUNG_UNBEGRENZT",
                   "Art. 18 S. 3 GG: Verwirkung auf bestimmte Dauer oder auf ein engeres Sachgebiet"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Staatshaftung
    "staatshaftung": {
        "title": "Staatshaftung und Amtshaftung (Art. 34 GG)",
        "target_norms": ["GG_Art_34", "BGB_FAM_Sec_839"],
        "stages": [
            _s("amtsausuebung", 0,
               "Die Person handelte in Ausuebung eines ihr anvertrauten oeffentlichen Amtes",
               "GG_Art_34", "handeln_in_ausuebung_des_amtes",
               "KEIN_HANDELN_IM_AMT",
               "Art. 34 S. 1 GG: Verletzung einer Amtspflicht in Ausuebung eines oeffentlichen Amtes"),
            _s("pflichtverletzung", 1,
               "Eine drittbezogene Amtspflicht ist verletzt",
               "BGB_FAM_Sec_839", "amtspflicht_drittbezogen_verletzt",
               "KEINE_AMTSPFLICHTVERLETZUNG",
               "§ 839 BGB i.V.m. Art. 34 GG: Pflichtverletzung muss drittbezogen sein"),
            _s("haftungsueberleitung", 2,
               "Die Haftung ist auf den Staat uebergeleitet",
               "GG_Art_34", "haftung_auf_staat_uebergeleitet",
               "HAFTUNG_NICHT_UEBERGELEITET",
               "Art. 34 S. 1 GG: Haftung trifft grundsaetzlich den Staat oder die Koerperschaft"),
            _s("rechtsweg_zum_ordentlichen_gericht", 3,
               "Der Rechtsweg ist zum ordentlichen Gericht und nicht zur Verwaltungsgerichtsbarkeit",
               "GG_Art_34", "rechtsweg_ordentliches_gericht",
               "FALSCHER_RECHTSWEG",
               "Art. 34 S. 3 GG: der ordentliche Rechtsweg ist nicht ausgeschlossen"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Auswaertiges
    "auswaertige_gewalt": {
        "title": "Auswaertige Gewalt: Vertraege, Hoheitsrechte, Kriegswaffen (Art. 24, 26, 32, 59 GG)",
        "target_norms": ["GG_Art_24", "GG_Art_26", "GG_Art_32", "GG_Art_59"],
        "stages": [
            _s("hoheitsrechtsuebertragung", 0,
               "Die Uebertragung von Hoheitsrechten ist gesetzlich gedeckt",
               "GG_Art_24", "hoheitsrechtsuebertragung_gesetzlich",
               "HOHEITSRECHTE_OHNE_GRUNDLAGE",
               "Art. 24 Abs. 1 GG: Uebertragung durch Gesetz, friedenssichernde Systeme"),
            _s("vertragsgesetz", 1,
               "Bei voelkerrechtlichem Vertrag ist das Vertragsgesetz vorhanden",
               "GG_Art_59", "vertragsgesetz_vorhanden",
               "VERTRAG_OHNE_ZUSTIMMUNGSGESETZ",
               "Art. 59 Abs. 2 GG: Vertraege, die Bundesgesetze aendern, beduerfen der Zustimmung"),
            _s("kriegswaffenkontrolle", 2,
               "Herstellung und Handel mit Kriegswaffen sind genehmigt",
               "GG_Art_26", "kriegswaffen_kontrolliert",
               "KRIEGSWAFFEN_OHNE_GENEHMIGUNG",
               "Art. 26 Abs. 2 GG: Herstellung, Befoerderung und Handel beduerfen der Genehmigung"),
            _s("laenderbeteiligung_aussen", 3,
               "Bei Vertraegen mit Laenderwirkung ist die Beteiligung der Laender beachtet",
               "GG_Art_32", "laenderbeteiligung_beachtet",
               "LAENDERBETEILIGUNG_FEHLT",
               "Art. 32 GG: Anhoerung der Laender bei Vertraegen mit landesspezifischer Wirkung"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Finanzhilfen
    "finanzhilfen_stabilitaet": {
        "title": "Finanzhilfen, Gemeinschaftssteuern, Stabilitaetsrat (Art. 104b-104d, 106a, 106b, 109a GG)",
        "target_norms": ["GG_Art_104b", "GG_Art_104c", "GG_Art_104d", "GG_Art_106a", "GG_Art_106b", "GG_Art_109a"],
        "stages": [
            _s("finanzhilfe_bedingung", 0,
               "Finanzhilfen sind befristet, degressiv und an Zweck gebunden",
               "GG_Art_104b", "finanzhilfe_befristet_und_zweckgebunden",
               "FINANZHILFE_UNBEFRISTET_ODER_ZWECKFREI",
               "Art. 104b Abs. 2 GG: Finanzhilfen befristet, degressiv, mit Kontrolle"),
            _s("notlagenhilfe", 1,
               "Bei Notlagenhilfe ist die aussergewoehnliche Situation festgestellt",
               "GG_Art_104b", "notlage_festgestellt",
               "NOTLAGENHILFE_OHNE_FESTSTELLUNG",
               "Art. 104b Abs. 1 S. 5 GG: Notlagenbedingte Finanzhilfen erfordern Feststellung"),
            _s("kreditaufnahme_laender", 2,
               "Bei Kreditaufnahme der Laender ist die Grenze beachtet",
               "GG_Art_104c", "kreditaufnahme_laender_begrenzt",
               "LANDESKREDIT_UEBER_GRENZE",
               "Art. 104c GG: Kreditaufnahme der Laender nur begrenzt und nur bei Notlage"),
            _s("solidarbeitrag", 3,
               "Die Abgeltung des Solidarbeitrags ist bestimmt",
               "GG_Art_106a", "solidarbeitrag_geregelt",
               "SOLIDARBEITRAG_UNBESTIMMT",
               "Art. 106a GG: abweichende Ertragshoheit fuer den Laenderanteil am Solidarbeitrag"),
            _s("stabilitaetsrat", 4,
               "Die Haushaltsueberwachung ist im Stabilitaetsrat organisiert",
               "GG_Art_109a", "stabilitaetsrat_organisiert",
               "STABILITAETSRAT_FEHLT",
               "Art. 109a GG: Stabilititaetsrat und Fruehwarnsystem, Beratung des Bundestages"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Bundestag rest
    "bundestag_verfahren": {
        "title": "Bundestagsverfahren: Wahlperiode, Praesident, Ausschuesse, Berichte (Art. 39-45d GG)",
        "target_norms": ["GG_Art_39", "GG_Art_40", "GG_Art_42", "GG_Art_43", "GG_Art_44", "GG_Art_45", "GG_Art_45a", "GG_Art_45b", "GG_Art_45d"],
        "stages": [
            _s("wahlperiode", 0,
               "Die Wahlperiode ist beachtet und Verlaengerung begruendet",
               "GG_Art_39", "wahlperiode_beachtet",
               "WAHLPERIODE_UEBERSCHRITTEN",
               "Art. 39 GG: vier Jahre, Neuwahl, Zusammenkommen nach 30 Tagen"),
            _s("oeffentlichkeit_der_sitzung", 1,
               "Die Sitzungen sind oeffentlich oder die Ausschliessung ist beschlossen",
               "GG_Art_42", "oeffentlichkeit_gewahrt",
               "OEFFENTLICHKEIT_UNRECHTMAESSIG_AUSGESCHLOSSEN",
               "Art. 42 Abs. 1 GG: Sitzungen oeffentlich, Ausschluss auf Antrag und Beschluss"),
            _s("ausschuesse", 2,
               "Die Ausschuesse sind nach der Geschaeftsordnung gebildet",
               "GG_Art_45", "ausschuesse_ordnungsgemaess_gebildet",
               "AUSSCHUSS_FEHLERHAFT",
               "Art. 45 GG: Ausschuesse zur Vorbereitung, Wehrausschuss in eigener Zustaendigkeit"),
            _s("eu_ausschuss", 3,
               "Bei EU-Vorlagen ist der zustaendige Ausschuss befasst",
               "GG_Art_45", "eu_ausschuss_befasst",
               "EU_VORLAGE_NICHT_BEFASST",
               "Art. 45 GG: Ausschuss fuer die Angelegenheiten der Europaeischen Union"),
            _s("berichte_petitionen", 4,
               "Die Berichtspflicht aus dem Petitionsausschuss ist eingehalten",
               "GG_Art_45c", "berichtspflicht_eingehalten",
               "BERICHTSPFLICHT_VERLETZT",
               "Art. 45c GG: Befugnis, Berichte zu Beratungen zu verlangen"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Bundesregierung rest
    "regierung_stellvertretung": {
        "title": "Stellvertretung und Verteidigungsressort (Art. 65a, 69 GG)",
        "target_norms": ["GG_Art_65a", "GG_Art_69"],
        "stages": [
            _s("verteidigungsressort", 0,
               "Die Befehls- und Kommandogewalt liegt im Verteidigungsfall beim zustaendigen Minister",
               "GG_Art_65a", "verteidigungsminister_zustaendig",
               "RESORTZUSTAENDIGKEIT_VERTEIDIGUNG_FEHLT",
               "Art. 65a GG: Befehls- und Kommandogewalt ueber die Streitkraefte beim Bundesminister fuer Verteidigung"),
            _s("stellvertretung", 1,
               "Die Stellvertretung des Bundeskanzlers ist bestimmt und wirksam",
               "GG_Art_69", "stellvertretung_bestimmt",
               "STELLVERTRETUNG_UNGEKLAERT",
               "Art. 69 Abs. 1 GG: Stellvertreter des Bundeskanzlers, Amtsdauer"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Gesetzgebungsnotstand rest
    "gesetzgebung_rest": {
        "title": "Ausschussverfahren und Notverordnung nach Art. 80a GG",
        "target_norms": ["GG_Art_80a"],
        "stages": [
            _s("notverordnung_feststellung", 0,
               "Bei Anwendung auf den Verteidigungsfall ist der Stand des Bundesrechts bestimmt",
               "GG_Art_80a", "anwendungsfall_festgestellt",
               "NOTVERORDNUNG_NICHT_GEDECKT",
               "Art. 80a Abs. 1 GG: Anwendung setzt Verteidigungsfall voraus"),
            _s("zustimmung_bundesrat", 1,
               "Rechtsverordnungen nach Art. 80a beduerfen der Zustimmung des Bundesrates",
               "GG_Art_80a", "bundesrat_hat_zugestimmt",
               "BUNDESRAT_ZUSTIMMUNG_FEHLT",
               "Art. 80a Abs. 1 S. 2 GG: Zustimmung des Bundesrates erforderlich"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Gemeinsamer Ausschuss
    "gemeinsamer_ausschuss": {
        "title": "Gemeinsamer Ausschuss (Art. 53a GG)",
        "target_norms": ["GG_Art_53a"],
        "stages": [
            _s("zusammensetzung", 0,
               "Der Ausschuss ist zu zwei Dritteln aus Bundestag und einem Drittel aus Bundesrat gebildet",
               "GG_Art_53a", "zusammensetzung_verhaeltnismaessig",
               "ZUSAMMENSETZUNG_FALSCH",
               "Art. 53a Abs. 1 GG: zwei Drittel Bundestag, ein Drittel Bundesrat"),
            _s("befugnisse_nur_im_verteidigungsfall", 1,
               "Die Notbefugnisse werden nur im Verteidigungsfall ausgeuebt",
               "GG_Art_53a", "notbefugnisse_nur_im_verteidigungsfall",
               "NOTBEFUGNISSE_AUSSERHALB_DES_VERTEIDIGUNGSFALLS",
               "Art. 53a Abs. 1 S. 2 GG: Notbefugnisse nur bei Feststellung des Verteidigungsfalls"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------- Verwaltung rest
    "verwaltung_verkehr_finanz": {
        "title": "Verkehrs- und Finanzverwaltung des Bundes (Art. 87b, 87c, 87e, 87f, 90, 91 GG)",
        "target_norms": ["GG_Art_87b", "GG_Art_87c", "GG_Art_87e", "GG_Art_87f", "GG_Art_90", "GG_Art_91"],
        "stages": [
            _s("bundeswehrverwaltung", 0,
               "Die Bundeswehrverwaltung ist getrennt von der Kommandostruktur gefuehrt",
               "GG_Art_87b", "bundeswehrverwaltung_getrennt",
               "ZIVILE_VERWALTUNG_DURCHBROCHEN",
               "Art. 87b Abs. 1 GG: eigene Bundesverwaltung fuer Personal und Beschaffung"),
            _s("kerntechnik", 1,
               "Bei kerntechnischer Anlage ist die Bundesaufsicht beachtet",
               "GG_Art_87c", "bundesaufsicht_kerntechnik",
               "KERNTEICHNISCHE_AUFSICHT_FEHLT",
               "Art. 87c GG: Bundesgesetze ueber Kernenergie im Auftrag der Laender"),
            _s("luftverkehr", 2,
               "Bei Luftverkehrsverwaltung ist die Zustaendigkeit des Bundes beachtet",
               "GG_Art_87d", "luftverkehr_bundeszustaendig",
               "LUFTVERKEHR_UNZUSTAENDIG",
               "Art. 87d GG: Luftverkehrsverwaltung in bundeseigener Verwaltung, Private moeglich"),
            _s("bahnverkehr", 3,
               "Bei Eisenbahnverkehr ist die bundeseigene Verwaltung oder Uebertragung beachtet",
               "GG_Art_87e", "bahnverwaltung_beachtet",
               "BAHNVERWALTUNG_OHNE_GRUNDLAGE",
               "Art. 87e GG: Eisenbahnverkehrsverwaltung, Privatisierung mit Bundesaufsicht"),
            _s("bundeswasserstrassen", 4,
               "Die Wasserstrassen sind in Bundesverwaltung oder die Auftragsverwaltung begruendet",
               "GG_Art_89", "wasserstrassen_bundesverwaltung",
               "WASSERSTRASSEN_UNZUSTAENDIG",
               "Art. 89 GG: Verwaltung der Bundeswasserstrassen"),
            _s("selbstverwaltungsgarantie", 5,
               "Bei Eingriffen in kommunale Aufgaben ist die Selbstverwaltungsgarantie beachtet",
               "GG_Art_28", "selbstverwaltungsgarantie_beachtet",
               "SELBSTVERWALTUNG_BEEINTRAECHTIGT",
               "Art. 28 Abs. 2 GG: Aufgaben der oertlichen Gemeinschaft sind abwaegungspflichtig"),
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
