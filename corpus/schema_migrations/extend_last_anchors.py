"""Sechste Erweiterung: die letzten sieben Anker zu Stufen machen.

Nach der fuenften Erweiterung blieben acht Artikel als ANKER im Bericht: sie
waren referenziert, prueften aber nichts. Fuer sieben davon war das eine zu
schwache Aussage — sie tragen eine pruefbare Voraussetzung:

    45b  Datenschutzbeauftragter (Wahl, Unabhaengigkeit)
    45d  Parlamentarisches Kontrollgremium (Zusammensetzung, Geheimschutz)
    48   Wahlpruefung und Immunitaet im Detail
    83   Ausfuehrung der Bundesgesetze durch die Laender
    115g Rechtsstellung der Abgeordneten im Verteidigungsfall
    115i Ausschussbefugnisse im Verteidigungsfall
    115k Gesetzeskraft und Geltungsdauer im Verteidigungsfall

Art. 20 GG bleibt Anker mit Absicht: er ist die Verankerung (Staatsstruktur,
Widerstandsrecht), keine Stufe. Ein Pruefpfad „ist der Staat demokratisch?"
waere keine Voraussetzungspruefung, sondern eine Staatsformdiagnose — und
die gehoert nicht in ein Modul, das Abbruchgruende benennt.
"""

from __future__ import annotations

import json
import os

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "norm_rule_schema.json")


def _s(name, stage, ask, norm, ev, bottom, detail):
    return {"name": name, "stage": stage, "ask": ask, "norm": norm,
            "evidence": ev, "bottom": bottom, "bottom_detail": detail}


ADDITIONS = {
    "parlamentsrechte": [
        _s("datenschutzbeauftragter", 11,
           "Der Datenschutzbeauftragte ist gewaehlt und unabhaengig",
           "GG_Art_45b", "datenschutzbeauftragter_gewaehlt_und_unabhaengig",
           "DATENSCHUTZBEAUFTRAGTER_FEHLT",
           "Art. 45b GG: Wahl durch den Bundestag, Unabhaengigkeit bei der Taetigkeit"),
        _s("kontrollgremium", 12,
           "Das Kontrollgremium ist eingesetzt und die Geheimschutzregeln sind beachtet",
           "GG_Art_45d", "kontrollgremium_eingesetzt",
           "KONTROLLGREMIUM_FEHLT",
           "Art. 45d GG: parlamentarisches Kontrollgremium, Zusammensetzung und Rechte"),
        _s("wahlpruefung_und_immunitaet", 13,
           "Bei Wahlpruefung und Immunitaet ist das Verfahren beachtet",
           "GG_Art_48", "wahlpruefung_und_immunitaet_beachtet",
           "IMMUNITAET_ODER_WAHLPRUEFUNG_FEHLERHAFT",
           "Art. 48 GG: Ansprueche der Abgeordneten, Immunitaet, Wahlpruefung"),
    ],
    "bundesverwaltung": [
        _s("ausfuehrung_durch_laender", 7,
           "Die Ausfuehrung der Bundesgesetze erfolgt durch die Laender, soweit nichts anderes bestimmt",
           "GG_Art_83", "ausfuehrung_durch_laender",
           "AUSFUEHRUNG_OHNE_KOMPETENZ",
           "Art. 83 GG: Ausfuehrung der Bundesgesetze durch die Laender als Regel"),
    ],
    "verteidigungsfall": [
        _s("abgeordnetenstellung", 12,
           "Die Rechtsstellung der Abgeordneten ist im Verteidigungsfall nicht verschlechtert",
           "GG_Art_115g", "abgeordnetenstellung_gewahrt",
           "ABGEORDNETENSTELLUNG_VERSCHLECHTERT",
           "Art. 115g GG: Wahlperiode und Stellung des Bundestages im Verteidigungsfall"),
        _s("ausschussbefugnisse", 13,
           "Der gemeinsame Ausschuss handelt innerhalb seiner Befugnisse",
           "GG_Art_115i", "ausschussbefugnisse_beachtet",
           "AUSSCHUSSBEFUGNISSE_UEBERSCHRITTEN",
           "Art. 115i GG: Befugnisse des gemeinsamen Ausschusses, Gesetzesbeschluss"),
        _s("gesetzeskraft", 14,
           "Gesetze nach Art. 115k sind befristet und nicht ewig geltend",
           "GG_Art_115k", "gesetzeskraft_befristet",
           "GESETZESKRAFT_UNBEFRISTET",
           "Art. 115k GG: Geltungsdauer von Gesetzen nach dem Verteidigungsfall, Aufhebung"),
    ],
}


def main() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    added = 0
    for slug, stages in ADDITIONS.items():
        spec = schema["modules"].get(slug)
        if spec is None:
            raise SystemExit(f"Modul fehlt im Schema: {slug}")
        existing = {st["name"] for st in spec["stages"]}
        ordered = sorted(stages, key=lambda st: st["stage"])
        for stage in ordered:
            if stage["name"] in existing:
                raise SystemExit(f"{slug}: Stufe existiert bereits ({stage['name']})")
        spec["stages"].extend(ordered)
        for stage in ordered:
            if stage["norm"] not in spec["target_norms"]:
                spec["target_norms"].append(stage["norm"])
        added += len(ordered)

    with open(SCHEMA_PATH, "w", encoding="utf-8") as fh:
        json.dump(schema, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({
        "added_stages": added,
        "total_modules": len(schema["modules"]),
        "total_stages": sum(len(s["stages"]) for s in schema["modules"].values()),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
