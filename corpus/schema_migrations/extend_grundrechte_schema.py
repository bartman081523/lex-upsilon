"""Grundrechtspruefpfade: ein Modul je Grundrechtsgruppe.

Warum Gruppen und nicht ein Modul je Artikel
--------------------------------------------
Die Grundrechtsdogmatik ist fuer alle Freiheitsrechte dieselbe Leiter:
Schutzbereich -> Eingriff -> Schranke -> Schranken-Schranke (Verhaeltnis-
maessigkeit) -> Wesensgehalt (Art. 19 Abs. 2 GG). Was sich unterscheidet, ist
der Schutzbereich und die Art des Gesetzesvorbehalts.

Ein Modul je Artikel wuerde 16 fast identische Dateien erzeugen, in denen nur
zwei Zeilen differieren — genau die Duplikation, die dieses Projekt sonst
vermeidet. Die Gruppe teilt die Leiter und trennt nur, wo das Recht es verlangt.

Was hier NICHT steht
--------------------
Die Module pruefen, ob die Voraussetzungen eines Eingriffs vorliegen und ob die
formalen Schranken beachtet sind. Sie entscheiden nicht, ob eine Abwaegung im
Ergebnis richtig ist. Die Gewichtung im Einzelfall bleibt der Rechtsprechung
vorbehalten — sie ist keine Wenn-Dann-Kette, und sie so zu schreiben waere eine
Verfaelschung, keine Formalisierung.

Der Vorbehaltstyp steht als Kommentar an der Schrankenstufe. Er entscheidet, ob
ein Eingriff ueberhaupt auf ein Gesetz gestuetzt werden muss:

    einfacher Vorbehalt       jedes verfassungsmaessige Gesetz genuegt
    qualifizierter Vorbehalt  zusaetzliche Sachvoraussetzungen (z. B. Art. 11, 13)
    vorbehaltlos              nur kollidierendes Verfassungsrecht rechtfertigt
    Gleichheitssatz           kein Eingriff, sondern Differenzierungsgebot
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


def _schranken(vorbehaltstyp: str, norm: str):
    """Die drei Stufen, die fuer jedes Freiheitsrecht gleich laufen.

    `vorbehaltstyp` ist kein Schalter im Code, sondern Text im Abbruchgrund: er
    bestimmt, welcher Mangel geruegt wird, wenn die Schranke fehlt.
    """
    return [
        _stage("eingriff", 1,
               "Staatliches Handeln verkuerzt das Schutzgut final und unmittelbar",
               norm, "eingriff_final_und_unmittelbar",
               "KEIN_EINGRIFF", "Ohne Eingriff ist die Grundrechtspruefung nicht anwendbar"),
        _stage("schranke", 2,
               f"Die Schranke ist vorhanden ({vorbehaltstyp})",
               norm, "schranke_vorhanden",
               "SCHRANKE_FEHLT", f"Vorbehaltstyp {vorbehaltstyp}: Eingriff ohne tragende Schranke"),
        _stage("schranken_schranke", 3,
               "Die Schranke ist verhaeltnismaessig: legitimer Zweck, geeignet, erforderlich, angemessen",
               norm, "schranke_verhaeltnismaessig",
               "UNVERHAELTNISMAESSIG", "Schranken-Schranke: eine der vier Stufen traegt nicht"),
        _stage("wesensgehalt", 4,
               "Der Wesensgehalt des Grundrechts ist unangetastet",
               "GG_Art_19", "wesensgehalt_unangetastet",
               "WESENSGEHALT_VERLETZT", "Art. 19 Abs. 2 GG: der Wesensgehalt darf in keinem Fall angetastet werden"),
    ]


GRUNDRECHTE_MODULE = {
    # ------------------------------------------------------------ Art. 1, 2
    "gr_menschenwuerde_freie_entfaltung": {
        "title": "Menschenwuerde, freie Entfaltung, Leben und koerperliche Unversehrtheit (Art. 1, 2 GG)",
        "target_norms": ["GG_Art_1", "GG_Art_2", "GG_Art_19"],
        "stages": [
            _stage("wuerde_schutzbereich", 0,
                   "Die Behandlung beruehrt die Menschenwuerde oder ein Schutzgut des Art. 2 GG",
                   "GG_Art_1", "wuerde_oder_schutzgut_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 1 Abs. 1 GG: Wuerde ist unantastbar; Achtungs- und Schutzpflicht aller staatlichen Gewalt"),
        ] + _schranken("vorbehaltlos (Art. 1) / einfacher Vorbehalt (Art. 2 Abs. 1) durch die Rechte anderer", "GG_Art_2"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 3
    "gr_gleichheit": {
        "title": "Gleichheitssatz und Diskriminierungsverbote (Art. 3 GG)",
        "target_norms": ["GG_Art_3", "GG_Art_19"],
        "stages": [
            _stage("ungleichbehandlung", 0,
                   "Vergleichbare Sachverhalte werden ungleich behandelt oder umgekehrt",
                   "GG_Art_3", "ungleichbehandlung_festgestellt",
                   "KEINE_UNGLEICHBEHANDLUNG", "Art. 3 Abs. 1 GG: ohne Ungleichbehandlung ist der Gleichheitssatz nicht beruehrt"),
            _stage("differenzierungsgrund", 1,
                   "Die Differenzierung ist durch einen sachlichen Grund getragen",
                   "GG_Art_3", "sachlicher_differenzierungsgrund",
                   "WILLKUERLICHE_DIFFERENZIERUNG", "Art. 3 Abs. 1 GG: keine Differenzierung ohne sachlichen Grund"),
            _stage("verbotene_merkmale", 2,
                   "Die Differenzierung knuepft nicht an ein verbotenes Merkmal an",
                   "GG_Art_3", "kein_verbotenes_merkmal",
                   "DIFFERENZIERUNG_NACH_VERBOTENEM_MERKMAL", "Art. 3 Abs. 3 GG: Geschlecht, Abstammung, Sprache, Heimat, Glaube, Behinderung"),
            _stage("wesensgehalt", 3,
                   "Die Angleichung wahrt den Kern der Gleichheit",
                   "GG_Art_19", "wesensgehalt_unangetastet",
                   "WESENSGEHALT_VERLETZT", "Art. 19 Abs. 2 GG: Wesensgehalt auch des Gleichheitssatzes"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 4
    "gr_glaubens_gewissensfreiheit": {
        "title": "Glaubens-, Gewissens- und Bekenntnisfreiheit (Art. 4 GG)",
        "target_norms": ["GG_Art_4", "GG_Art_19"],
        "stages": [
            _stage("glaubensfreiheit_schutzbereich", 0,
                   "Der Glaube, das Gewissen oder die Religionsausuebung ist betroffen",
                   "GG_Art_4", "glaube_gewissen_oder_religionsausuebung_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 4 GG: Freiheit des Glaubens, des Gewissens und der Religionsausuebung"),
        ] + _schranken("vorbehaltlos — nur kollidierendes Verfassungsrecht", "GG_Art_4"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 5, 8
    "gr_kommunikation_versammlung": {
        "title": "Meinung, Presse, Kunst, Wissenschaft und Versammlung (Art. 5, 8 GG)",
        "target_norms": ["GG_Art_5", "GG_Art_8", "GG_Art_19"],
        "stages": [
            _stage("kommunikation_schutzbereich", 0,
                   "Eine Aeusserung, eine Veroeffentlichung oder eine Versammlung ist betroffen",
                   "GG_Art_5", "meinung_presse_kunst_oder_versammlung_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 5 Abs. 1 GG: Meinung, Information, Presse, Kunst, Wissenschaft"),
            _stage("sonderfall_versammlung", 1,
                   "Bei Versammlungen: friedlich und ohne Waffen, unter freiem Himmel angezeigt",
                   "GG_Art_8", "versammlung_friedlich_und_angezeigt",
                   "VERSAMMLUNGSFREIHEIT_NICHT_GEGEBEN", "Art. 8 GG: Versammlungen unter freiem Himmel duerfen beschraenkt werden"),
        ] + _schranken("einfacher Vorbehalt (Art. 5 Abs. 2) / qualifiziert fuer Versammlungen unter freiem Himmel", "GG_Art_5"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 6, 7
    "gr_ehe_familie_schule": {
        "title": "Ehe, Familie und Schulwesen (Art. 6, 7 GG)",
        "target_norms": ["GG_Art_6", "GG_Art_7", "GG_Art_19"],
        "stages": [
            _stage("familie_schutzbereich", 0,
                   "Ehe, Familie oder elterliche Sorge sind betroffen",
                   "GG_Art_6", "ehe_familie_oder_elterliche_sorge_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 6 Abs. 1 GG: Ehe und Familie stehen unter besonderem Schutz"),
            _stage("elternrecht", 1,
                   "Bei schulischen Entscheidungen ist das elterliche Erziehungsrecht abgewogen",
                   "GG_Art_6", "elterliches_erziehungsrecht_abgewogen",
                   "ELTERNRECHT_VERLETZT", "Art. 6 Abs. 2 S. 1 GG: Pflege und Erziehung sind das natuerliche Recht der Eltern"),
            _stage("staatliches_waechteramt", 2,
                   "Bei Eingriffen in die Familie ist das staatliche Waechteramt auf die Schwelle begrenzt",
                   "GG_Art_6", "waechteramt_schwelle_beachtet",
                   "WaeCHTERAMT_UEBERSCHRITTEN", "Art. 6 Abs. 2 S. 2 GG: staatliches Waechteramt nur bei Versagen der Eltern"),
        ] + _schranken("vorbehaltlos / einfacher Vorbehalt fuer das Schulwesen (Art. 7)", "GG_Art_6"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 9, 11
    "gr_vereinigung_freizuegigkeit": {
        "title": "Vereinigungs- und Freizuegigkeitsfreiheit (Art. 9, 11 GG)",
        "target_norms": ["GG_Art_9", "GG_Art_11", "GG_Art_19"],
        "stages": [
            _stage("vereinigung_schutzbereich", 0,
                   "Die Bildung oder Betaetigung einer Vereinigung ist betroffen",
                   "GG_Art_9", "vereinigung_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 9 Abs. 1 GG: Vereinigungen zu bilden ist frei"),
            _stage("freizuegigkeit_schutzbereich", 1,
                   "Der Aufenthalt oder die Niederlassung im Bundesgebiet ist betroffen",
                   "GG_Art_11", "aufenthalt_oder_niederlassung_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 11 Abs. 1 GG: Freizuegigkeit im gesamten Bundesgebiet"),
            _stage("qualifizierte_schranke", 2,
                   "Die Schranke erfuellt die qualifizierten Voraussetzungen",
                   "GG_Art_11", "qualifizierte_voraussetzungen_erfuellt",
                   "QUALIFIZIERTE_SCHRANKE_FEHLT", "Art. 11 Abs. 2 GG: nur zur Abwehr von Gefahren fuer die freiheitliche demokratische Grundordnung"),
        ] + _schranken("qualifizierter Vorbehalt (Art. 11 Abs. 2) / einfacher Vorbehalt (Art. 9 Abs. 2)", "GG_Art_11"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 10
    "gr_fernmeldegeheimnis": {
        "title": "Brief-, Post- und Fernmeldegeheimnis (Art. 10 GG)",
        "target_norms": ["GG_Art_10", "GG_Art_19"],
        "stages": [
            _stage("fernmelde_schutzbereich", 0,
                   "Die Kommunikation oder ein Telekommunikationsvorgang ist erfasst",
                   "GG_Art_10", "kommunikation_erfasst",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 10 Abs. 1 GG: Brief-, Post- und Fernmeldegeheimnis unverletzlich"),
            _stage("zitiergebot", 1,
                   "Das einschraenkende Gesetz nennt das Grundrecht ausdruecklich (Zitiergebot)",
                   "GG_Art_19", "zitiergebot_beachtet",
                   "ZITIERGEBOT_VERLETZT", "Art. 19 Abs. 1 S. 2 GG: das einschraenkende Gesetz muss das Grundrecht unter Angabe des Artikels nennen"),
        ] + _schranken("einfacher Vorbehalt mit Beschraenkungsgesetz (Art. 10 Abs. 2)", "GG_Art_10"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 12, 14, 15
    "gr_beruf_eigentum": {
        "title": "Berufsfreiheit, Eigentum und Sozialisierung (Art. 12, 14, 15 GG)",
        "target_norms": ["GG_Art_12", "GG_Art_14", "GG_Art_15", "GG_Art_19"],
        "stages": [
            _stage("beruf_schutzbereich", 0,
                   "Die Berufsausuebung, die Berufswahl oder die Ausbildungsstaette ist betroffen",
                   "GG_Art_12", "berufsausuebung_oder_berufswahl_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 12 Abs. 1 GG: Beruf, Arbeitsplatz und Ausbildungsstaette sind frei waehlbar"),
            _stage("eigentum_schutzbereich", 1,
                   "Eine Eigentumsposition oder ein vermoegenswertes Recht ist betroffen",
                   "GG_Art_14", "eigentumsposition_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 14 Abs. 1 GG: Eigentum und Erbrecht sind gewaehrleistet"),
            _stage("inhaltsbestimmung_oder_enteignung", 2,
                   "Die Massnahme ist Inhaltsbestimmung oder Enteignung, nicht faktische Aushoehlung",
                   "GG_Art_14", "inhaltsbestimmung_oder_enteignung",
                   "FAKTISCHE_ENTEIGNUNG", "Art. 14 GG: zwischen Inhaltsbestimmung und Enteignung muss die gesetzliche Form stimmen"),
            _stage("ausgleich_bei_enteignung", 3,
                   "Bei Enteignung ist die Entschaedigung geregelt",
                   "GG_Art_14", "entschaedigung_geregelt",
                   "ENTEIGNUNG_OHNE_ENTSCHAEDIGUNG", "Art. 14 Abs. 3 S. 2 GG: Entschaedigung unter gerechter Abwaegung"),
        ] + _schranken("einfacher Vorbehalt / Inhaltsbestimmung (Art. 14 Abs. 1 S. 2)", "GG_Art_14"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 13
    "gr_wohnung": {
        "title": "Unverletzlichkeit der Wohnung (Art. 13 GG)",
        "target_norms": ["GG_Art_13", "GG_Art_19"],
        "stages": [
            _stage("wohnung_schutzbereich", 0,
                   "Der geschuetzte Lebensbereich der Wohnung ist betroffen",
                   "GG_Art_13", "wohnung_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 13 Abs. 1 GG: die Wohnung ist unverletzlich"),
            _stage("durchsuchung", 1,
                   "Bei Durchsuchung: richterliche Anordnung oder Gefahr im Verzug",
                   "GG_Art_13", "richterliche_anordnung_oder_gefahr_im_verzug",
                   "DURCHSUCHUNG_RECHTSWIDRIG", "Art. 13 Abs. 2 GG: Durchsuchungen nur durch den Richter, bei Gefahr im Verzug durch andere Organe"),
            _stage("qualifizierte_schranke", 2,
                   "Bei technischer Ueberwachung sind die qualifizierten Voraussetzungen erfuellt",
                   "GG_Art_13", "qualifizierte_voraussetzungen_erfuellt",
                   "QUALIFIZIERTE_SCHRANKE_FEHLT", "Art. 13 Abs. 3-5 GG: nur bei konkreten Gefahren, Richtervorbehalt, Benachrichtigungspflicht"),
        ] + _schranken("qualifizierter Vorbehalt (Art. 13 Abs. 2-5)", "GG_Art_13"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 16, 16a
    "gr_staatsangehoerigkeit_asyl": {
        "title": "Staatsangehoerigkeit, Auslieferung und Asyl (Art. 16, 16a GG)",
        "target_norms": ["GG_Art_16", "GG_Art_16a", "GG_Art_19"],
        "stages": [
            _stage("ausbuergerung", 0,
                   "Die Staatsangehoerigkeit wird entzogen oder der Verlust tritt ein",
                   "GG_Art_16", "staatsangehoerigkeit_betroffen",
                   "AUSBUERGERUNG_UNZULAESSIG", "Art. 16 Abs. 1 GG: die Staatsangehoerigkeit darf nicht entzogen werden"),
            _stage("auslieferung", 1,
                   "Eine Auslieferung an das Ausland ist ausgeschlossen oder gesetzlich zugelassen",
                   "GG_Art_16", "auslieferung_zulaessig",
                   "AUSLIEFERUNG_VERBOTEN", "Art. 16 Abs. 2 GG: kein Deutscher darf an das Ausland ausgeliefert werden"),
            _stage("asyl_schutzbereich", 2,
                   "Politisch Verfolgte geniessen Asylrecht oder eine gleichwertige Schutzform",
                   "GG_Art_16a", "asyl_oder_gleichwertiger_schutz",
                   "ASYLRECHT_NICHT_GEWAEHRT", "Art. 16a Abs. 1 GG: politisch Verfolgte geniessen Asylrecht"),
        ] + _schranken("einfacher Vorbehalt mit qualifizierten Ausnahmen (Art. 16a Abs. 2-4)", "GG_Art_16a"),
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 17
    "gr_petition": {
        "title": "Petitionsrecht (Art. 17 GG)",
        "target_norms": ["GG_Art_17", "GG_Art_19", "GG_Art_45c"],
        "stages": [
            _stage("petition_schutzbereich", 0,
                   "Eine Bitte oder Beschwerde ist an die zustaendige Stelle gerichtet",
                   "GG_Art_17", "petition_an_zustaendige_stelle",
                   "KEINE_PETITION", "Art. 17 GG: das Recht, Bitten oder Beschwerden an die zustaendigen Stellen zu richten"),
            _stage("befassung", 1,
                   "Die Petition wird sachlich beschieden und der Petent informiert",
                   "GG_Art_45c", "petition_beschieden",
                   "PETITION_NICHT_BESCHIEDEN", "Art. 45c GG: Petitionsausschuss, Berichtspflicht an den Bundestag"),
            _stage("keine_sanktion", 2,
                   "Aus der Petitionserhebung entsteht kein Nachteil",
                   "GG_Art_17", "keine_sanktion_wegen_petition",
                   "REPRESSION_WEGEN_PETITION", "Art. 17 GG: niemand darf wegen der Erhebung einer Petition Nachteile erleiden"),
        ],
        "priorities": [],
    },
    # ------------------------------------------------------------ Art. 20a, 5 Abs. 3
    "gr_kunst_wissenschaft_umwelt": {
        "title": "Kunst, Wissenschaft und oekologischer Schutzauftrag (Art. 5 Abs. 3, 20a GG)",
        "target_norms": ["GG_Art_5", "GG_Art_20a", "GG_Art_19"],
        "stages": [
            _stage("wissenschaft_schutzbereich", 0,
                   "Wissenschaftliche Taetigkeit oder Kunstfreiheit ist betroffen",
                   "GG_Art_5", "wissenschaft_oder_kunst_beruehrt",
                   "SCHUTZBEREICH_NICHT_EROEFFNET", "Art. 5 Abs. 3 GG: Kunst und Wissenschaft, Forschung und Lehre sind frei"),
            _stage("kein_einfacher_vorbehalt", 1,
                   "Die Einschraenkung stuetzt sich auf kollidierendes Verfassungsrecht, nicht auf ein einfaches Gesetz",
                   "GG_Art_5", "nur_kollidierendes_verfassungsrecht",
                   "EINFACHER_VORBEHALT_UNZULAESSIG", "Art. 5 Abs. 3 GG ist vorbehaltlos; nur kollidierendes Verfassungsrecht rechtfertigt Eingriffe"),
            _stage("staatsziel_umwelt", 2,
                   "Der Schutzauftrag aus Art. 20a GG ist bei der Abwaegung beruecksichtigt",
                   "GG_Art_20a", "staatsziel_umwelt_beruecksichtigt",
                   "STAATSZIEL_UMWELT_VERNACHL AESSIGT", "Art. 20a GG: Schutz der natuerlichen Lebensgrundlagen als Staatsziel"),
        ] + _schranken("vorbehaltlos (Art. 5 Abs. 3) / Staatsziel (Art. 20a)", "GG_Art_5"),
        "priorities": [],
    },
}


def main() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)

    added = []
    for slug, spec in GRUNDRECHTE_MODULE.items():
        if slug in schema["modules"]:
            raise SystemExit(f"Modul existiert bereits: {slug}")
        schema["modules"][slug] = spec
        added.append(slug)

    with open(SCHEMA_PATH, "w", encoding="utf-8") as fh:
        json.dump(schema, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    stages = sum(len(s["stages"]) for s in GRUNDRECHTE_MODULE.values())
    norms = {n for s in GRUNDRECHTE_MODULE.values() for n in s["target_norms"]}
    print(json.dumps(
        {"added_modules": len(added), "added_stages": stages, "added_norms": len(norms),
         "total_modules": len(schema["modules"])},
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
