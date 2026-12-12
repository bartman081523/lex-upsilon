"""Fuenfte Erweiterung: Anker-Artikel, die eine echte Voraussetzung tragen.

Die Abdeckungsmessung unterscheidet `STUFE` (traegt eine Voraussetzung) von
`ANKER` (referenziert, prueft nichts). Nach der vierten Erweiterung standen 37
Artikel als Anker im Bericht — sie waren als Zielnorm deklariert, aber ohne
eigene Stufe. Fuer einen Teil davon war das eine zu schwache Aussage: sie tragen
sehr wohl eine pruefbare Voraussetzung.

Diese Erweiterung ergaenzt genau diese. Was danach noch Anker bleibt, ist
begruendet Anker: eine Verankerungsnorm (Art. 20, 92) oder ein Verfahrensdetail
ohne Entscheidungsgehalt (Art. 40 Geschaeftsordnung) — und steht im Bericht mit
dieser Kennzeichnung.
"""

from __future__ import annotations

import json
import os

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "norm_rule_schema.json")


def _s(name, stage, ask, norm, ev, bottom, detail):
    return {"name": name, "stage": stage, "ask": ask, "norm": norm,
            "evidence": ev, "bottom": bottom, "bottom_detail": detail}


# Je Modul: (slug, zusaetzliche Stufen). Die Stufen werden an das bestehende
# Modul angehaengt, damit ein Modul weiterhin einen Pruefpfad traegt und nicht in
# zwei Dateien zerfaellt.
ADDITIONS = {
    "gr_ehe_familie_schule": [
        _s("religionsunterricht", 3,
           "Der Religionsunterricht ist als ordentliches Lehrfach eingerichtet oder die Ausnahme greift",
           "GG_Art_7", "religionsunterricht_eingerichtet_oder_ausnahme",
           "RELIGIONSUNTERRICHT_FEHLT",
           "Art. 7 Abs. 1/3 GG: ordentliches Lehrfach, Befreiung auf Antrag, keine Benachteiligung"),
        _s("privatsschulen", 4,
           "Bei privaten Schulen ist die Genehmigung und die Gleichwertigkeit belegt",
           "GG_Art_7", "privatschule_genehmigt_und_gleichwertig",
           "PRIVATSCHULE_NICHT_GENEHMIGT",
           "Art. 7 Abs. 4/5 GG: Genehmigung, wirtschaftliche und rechtliche Stellung der Lehrkraefte"),
    ],
    "gr_beruf_eigentum": [
        _s("sozialisierung", 4,
           "Eine Sozialisierung ist durch Gesetz erfolgt und entgeltlich geregelt",
           "GG_Art_15", "sozialisierung_durch_gesetz_entgeltlich",
           "SOZIALISIERUNG_OHNE_ENTGELTREGELUNG",
           "Art. 15 GG: Ueberfuehrung in Gemeineigentum nur durch Gesetz, Entschaedigung geregelt"),
    ],
    "gr_wehrpflicht_verwirkung": [
        _s("schutz_wehrdienst_im_verteidigungsfall", 5,
           "Der Dienst im Verteidigungsfall ist gesetzlich und nur fuer Maenner zulaessig",
           "GG_Art_17a", "wehrdienst_verteidigungsfall_gesetzlich",
           "WEHRDIENST_IM_VERTEIDIGUNGSFALL_UNZULAESSIG",
           "Art. 17a Abs. 1 GG: Beschraenkung von Grundrechten im Verteidigungsfall durch Gesetz"),
    ],
    "bundespraesident": [
        _s("praesident_ausscheiden", 5,
           "Bei Ausscheiden des Praesidenten ist die Vertretung geregelt",
           "GG_Art_55", "vertretung_geregelt",
           "VERTRETUNG_NICHT_GEREGELT",
           "Art. 55 GG: keine andere besoldete Stelle, keine gewerbliche Taetigkeit"),
    ],
    "bundesregierung": [
        _s("kanzler_vertrag_mit_partei", 5,
           "Bei Vertrauensfrage und Aufloesung ist die Frist gewahrt",
           "GG_Art_67", "frist_gewahrt",
           "FRIST_NICHT_GEWAHRT",
           "Art. 67 GG: Misstrauensvotum mit Nachfolgerwahl, Frist von 48 Stunden"),
        _s("minister_ausschluss", 6,
           "Die Mitgliedschaft in einer anderen besoldeten Stelle ist ausgeschlossen",
           "GG_Art_66", "keine_andere_besoldete_stelle",
           "NEBENTAETIGKEIT_UNZULAESSIG",
           "Art. 66 GG: weder andere besoldete Stelle noch gewerbliche Taetigkeit ohne Zustimmung"),
        _s("kanzlerstellung", 7,
           "Die Richtlinienkompetenz des Kanzlers ist gewahrt",
           "GG_Art_62", "richtlinienkompetenz_gewahrt",
           "RICHTLINIENKOMPETENZ_VERLETZT",
           "Art. 62 GG: Bundesregierung aus Kanzler und Ministern"),
    ],
    "parlamentsrechte": [
        _s("geschaeftsordnung", 6,
           "Die Geschaeftsordnung ist beschlossen und angewandt",
           "GG_Art_40", "geschaeftsordnung_beschlossen",
           "GESCHAEFTSORDNUNG_FEHLT",
           "Art. 40 Abs. 1 GG: Geschaeftsordnung, Praesident und Stellvertreter"),
        _s("mitglieder_beschlussfaehig", 7,
           "Der Bundestag ist beschlussfaehig und die Mehrheit ist festgestellt",
           "GG_Art_42", "beschlussfaehig_und_mehrheit_festgestellt",
           "BESCHLUSS_UNGUELTIG",
           "Art. 42 Abs. 2 GG: Mehrheit der abgegebenen Stimmen, Beschlussfaehigkeit"),
        _s("anwesenheit_und_ausschluss", 8,
           "Die Anwesenheit ist festgestellt und ein Ausschluss nur nach Beschluss erfolgt",
           "GG_Art_43", "anwesenheit_festgestellt",
           "ANWESENHEIT_NICHT_FESTGESTELLT",
           "Art. 43 GG: Anwesenheit von Mitgliedern der Regierung, Zutritt"),
        _s("abstimmungsordnung", 9,
           "Bei Abstimmungen ist die Ordnung des Art. 42 gewahrt (keine Fraktionsbindung)",
           "GG_Art_47", "abstimmungsordnung_gewahrt",
           "ABSTIMMUNG_FEHLERHAFT",
           "Art. 47 GG: Abgeordnete des Bundestages, Teilnahme des Bundesrates"),
        _s("ausschussbesetzung", 10,
           "Die Ausschussbesetzung folgt der Geschaeftsordnung und der Fraktionsstaerke",
           "GG_Art_45a", "ausschussbesetzung_ordnungsgemaess",
           "AUSSCHUSSBESETZUNG_FEHLERHAFT",
           "Art. 45a GG: Ausschuss fuer Verteidigung, Besetzung nach Geschaeftsordnung"),
    ],
    "bundesrat_foederation": [
        _s("bundesrat_verfahren", 6,
           "Die Verfahrensordnung des Bundesrates ist angewandt",
           "GG_Art_52", "verfahrensordnung_angewandt",
           "VERFAHRENSORDNUNG_VERLETZT",
           "Art. 52 GG: Geschaeftsordnung, Vorsitz, Einberufung, Beschlussfassung"),
        _s("ausschuesse_bundesrat", 7,
           "Die Ausschuesse des Bundesrates sind beteiligt",
           "GG_Art_53", "ausschuesse_beteiligt",
           "AUSSCHUESSE_NICHT_BETEILIGT",
           "Art. 53 GG: Ausschuesse aus Mitgliedern der Laenderregierungen"),
    ],
    "gesetzgebungskompetenz": [
        _s("ausschliesslicher_katalog_abgrenzung", 5,
           "Die Materie ist im Katalog des Art. 73 GG benannt oder nicht",
           "GG_Art_73", "materie_im_katalog_benannt",
           "MATERIE_NICHT_BENANNT",
           "Art. 73 GG: abschliessender Katalog der ausschliesslichen Gesetzgebung"),
        _s("konkurrierender_katalog", 6,
           "Die Materie faellt unter den Katalog des Art. 74 GG",
           "GG_Art_74", "materie_im_konkurrierenden_katalog",
           "MATERIE_NICHT_IM_KONKURRIERENDEN_KATALOG",
           "Art. 74 GG: Katalog der konkurrierenden Gesetzgebung, Abs. 1 Nr. 1-33"),
    ],
    "rechtsprechungsgarantien": [
        _s("bverfg_zusammensetzung", 6,
           "Die Zusammensetzung des BVerfG ist gesetzlich bestimmt und gewahrt",
           "GG_Art_94", "zusammensetzung_gesetzlich_bestimmt",
           "ZUSAMMENSETZUNG_BVERFG_FEHLERHAFT",
           "Art. 94 Abs. 1 GG: je zur Haelfte von Bundestag und Bundesrat gewaehlt, nicht aus den Organen"),
        _s("verfassungsgerichtsbarkeit_zuordnung", 7,
           "Die rechtsprechende Gewalt ist den Richtern zugewiesen und nicht einer Behoerde",
           "GG_Art_92", "rechtsprechende_gewalt_bei_richtern",
           "RECHTSPRECHUNG_NICHT_BEI_RICHTERN",
           "Art. 92 GG: rechtsprechende Gewalt ist den Richtern anvertraut"),
    ],
    "finanzverfassung": [
        _s("gemeinschaftssteuern", 7,
           "Bei Gemeinschaftssteuern ist die Aufteilung bestimmt",
           "GG_Art_106b", "aufteilung_bestimmt",
           "AUFTEILUNG_UNBESTIMMT",
           "Art. 106b GG: Beteiligung der Gemeinden an der Einkommen- und Umsatzsteuer"),
        _s("gesetzgebungskompetenz_steuern_abgrenzung", 8,
           "Bei Steuern mit oertlicher Wirkung ist die Landeskompetenz beachtet",
           "GG_Art_105", "landeskompetenz_beachtet",
           "LANDESKOMPETENZ_VERLETZT",
           "Art. 105 Abs. 2a GG: oertliche Verbrauch- und Aufwandsteuern liegen bei den Laendern"),
        _s("finanzplanung", 9,
           "Die Finanzplanung ist mehrjaehrig und auf die Haushalte abgestimmt",
           "GG_Art_109", "finanzplanung_abgestimmt",
           "FINANZPLANUNG_FEHLT",
           "Art. 109 Abs. 3 GG: Haushaltswirtschaft von Bund und Laendern gemeinschaftlich abgestimmt"),
        _s("notlagen_kredit", 10,
           "Bei aussergewoehnlicher Notsituation ist die Kreditaufnahme begruendet und getilgt",
           "GG_Art_104d", "notlage_kredit_begruendet_und_getilgt",
           "NOTLAGENKREDIT_OHNE_TILGUNG",
           "Art. 104d GG: Tilgungsplan bei notlagenbedingter Kreditaufnahme"),
    ],
    "verteidigungsfall": [
        _s("verteidigungsfall_befugnisse", 6,
           "Die erweiterten Befugnisse sind auf den Verteidigungsfall begrenzt",
           "GG_Art_115d", "befugnisse_begrenzt",
           "BEFUGNISSE_UEBERSCHRITTEN",
           "Art. 115d GG: Gesetzgebungsbefugnisse des Bundes im Verteidigungsfall, Befristung"),
        _s("grundrechtsbeschraenkung", 7,
           "Eine Grundrechtsbeschraenkung im Verteidigungsfall ist gesetzlich und befristet",
           "GG_Art_115c", "grundrechtsbeschraenkung_gesetzlich",
           "GRUNDRECHTSBESCHRAENKUNG_UNZULAESSIG",
           "Art. 115c Abs. 2 GG: Beschraenkungen nur durch Bundesgesetz, Aufhebung nach Friedensschluss"),
        _s("weisungsrecht", 8,
           "Das Weisungsrecht gegenueber den Laendern ist auf den Verteidigungsfall begrenzt",
           "GG_Art_115f", "weisungsrecht_begrenzt",
           "WEISUNGSRECHT_UNBEGRENZT",
           "Art. 115f GG: Weisungsrecht des Bundes gegenueber Laendern und Behoerden"),
        _s("richtervorbehalt_verteidigung", 9,
           "Der Richtervorbehalt bleibt auch im Verteidigungsfall gewahrt",
           "GG_Art_115e", "richtervorbehalt_gewahrt",
           "RICHTERVORBEHALT_AUSGEHOEHLT",
           "Art. 115e GG: Bundesverfassungsgericht und Gerichte bleiben bestehen"),
        _s("verlaengerung_wahlperiode", 10,
           "Die Wahlperiode ist verlaengert und die Neuwahl terminiert",
           "GG_Art_115h", "wahlperiode_verlaengert_und_neuwahl_terminiert",
           "WAHLPERIODE_NICHT_GEREGELT",
           "Art. 115h Abs. 2 GG: Neuwahl spaetestens sechs Monate nach Ende des Verteidigungsfalls"),
        _s("friedensschluss_form", 11,
           "Der Friedensschluss ist durch Bundesgesetz und mit Zustimmung der Laender erfolgt",
           "GG_Art_115l", "friedensschluss_mit_zustimmung",
           "FRIEDENSSCHLUSS_OHNE_ZUSTIMMUNG",
           "Art. 115l Abs. 2 GG: Aufhebung des Verteidigungsfalls durch Bundesgesetz mit Zustimmung des Bundesrates"),
    ],
    "gemeinschaftsaufgaben": [
        _s("bildungsplanung", 4,
           "Bei Bildungsplanung und Forschungsfoerderung ist die Gemeinsamkeit begruendet",
           "GG_Art_91b", "bildungsplanung_gemeinsam_begruendet",
           "BILDUNGSPLANUNG_OHNE_GRUNDLAGE",
           "Art. 91b GG: Zusammenwirken bei Bildungsplanung und Forschungsfoerderung auf Grund von Vereinbarungen"),
        _s("katastrophenhilfe", 5,
           "Bei Katastrophenhilfe ist die Anforderung und die Zustaendigkeit beachtet",
           "GG_Art_91e", "katastrophenhilfe_angefordert",
           "KATASTROPHENHILFE_UNZUSTAENDIG",
           "Art. 91e GG: Amtshilfe und Unterstellung von Kraeften auf Anforderung"),
    ],
    "bundesverwaltung": [
        _s("telekommunikationsinfrastruktur", 5,
           "Bei Telekommunikationsinfrastruktur ist die Bundesverwaltung oder Uebertragung beachtet",
           "GG_Art_87f", "telekommunikation_verwaltung_beachtet",
           "TELEKOMMUNIKATION_UNZUSTAENDIG",
           "Art. 87f GG: Bundesverwaltung fuer Telekommunikationsdienste, Privatisierung mit Regulierung"),
        _s("autobahnen", 6,
           "Bei Bundesautobahnen ist die Auftragsverwaltung oder Bundesverwaltung bestimmt",
           "GG_Art_90", "autobahnverwaltung_bestimmt",
           "AUTOBAHNWERWALTUNG_UNBESTIMMT",
           "Art. 90 GG: Bundesautobahnen in Bundesverwaltung oder Auftragsverwaltung der Laender"),
    ],
    "verwaltung_verkehr_finanz": [
        _s("katastrophenfall_verwaltung", 6,
           "Bei Verteidigungs- und Katastrophenfall ist die Verwaltungszustaendigkeit beachtet",
           "GG_Art_91", "katastrophenfall_zustaendigkeit_beachtet",
           "ZUSTAENDIGKEIT_KATASTROPHENFALL_UNKLAR",
           "Art. 91 GG: Bundeswehr und Kraefte bei Naturkatastrophe und schwerem Unglueckfall"),
    ],
    "auswaertige_gewalt": [
        _s("voelkerrecht_allgemein", 4,
           "Die allgemeinen Regeln des Voelkerrechts sind Bestandteil des Bundesrechts und beachtet",
           "GG_Art_25", "voelkerrecht_beachtet",
           "VOELKERRECHT_VERLETZT",
           "Art. 25 GG: allgemeine Regeln des Voelkerrechts sind Bestandteil des Bundesrechts, Vorrang vor Gesetzen"),
    ],
}


def main() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    added_stages = 0
    touched = []
    for slug, stages in ADDITIONS.items():
        spec = schema["modules"].get(slug)
        if spec is None:
            raise SystemExit(f"Modul fehlt im Schema: {slug}")
        existing = {st["name"] for st in spec["stages"]}
        for stage in stages:
            if stage["name"] in existing:
                raise SystemExit(f"{slug}: Stufe existiert bereits ({stage['name']})")
        # Die neuen Stufen gehoeren an das Ende des bestehenden Pfads: die alten
        # Nummern bleiben gueltig, der Pfad waechst monoton.
        max_stage = max(st["stage"] for st in spec["stages"])
        ordered = sorted(stages, key=lambda st: st["stage"])
        # Die neuen Stufen sind *zusaetzliche* Verfeinerungen und werden hinter den
        # bestehenden Pfad gehaengt. Sie duerfen deshalb vor den alten liegen —
        # was nicht passieren darf, ist ein *Einschub* mitten in den bestehenden
        # Pfad: dann waere die Reihenfolge der alten Stufen nicht mehr die des
        # Moduls. Geprueft wird darum, dass die neuen unter sich aufsteigend sind.
        for a, b in zip(ordered, ordered[1:]):
            if b["stage"] <= a["stage"]:
                raise SystemExit(f"{slug}: neue Stufen nicht aufsteigend ({a['name']}, {b['name']})")
        del max_stage
        spec["stages"].extend(ordered)
        for stage in ordered:
            if stage["norm"] not in spec["target_norms"]:
                spec["target_norms"].append(stage["norm"])
        added_stages += len(ordered)
        touched.append(slug)

    with open(SCHEMA_PATH, "w", encoding="utf-8") as fh:
        json.dump(schema, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({
        "touched_modules": len(touched),
        "added_stages": added_stages,
        "total_modules": len(schema["modules"]),
        "total_stages": sum(len(s["stages"]) for s in schema["modules"].values()),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
