"""Vierte und letzte Erweiterung: die vier verbleibenden Artikel mit Entscheidungscharakter.

Nach dieser Erweiterung sind alle Artikel mit Pruefgehalt erfasst. Was uebrig
bleibt, ist Übergangsrecht (Art. 116-146) und zwei aufgehobene Artikel
(Art. 49, 59a) — beides in `corpus/coverage_exclusions.json` mit Begruendung.
"""

from __future__ import annotations

import json
import os

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "norm_rule_schema.json")


def _s(name, stage, ask, norm, ev, bottom, detail):
    return {"name": name, "stage": stage, "ask": ask, "norm": norm,
            "evidence": ev, "bottom": bottom, "bottom_detail": detail}


NEW = {
    "verfassungsorgane_rest": {
        "title": "Symbole, Handelsflotte, Behoerdenpersonal, Stellvertretung (Art. 22, 27, 36, 57 GG)",
        "target_norms": ["GG_Art_22", "GG_Art_27", "GG_Art_36", "GG_Art_57"],
        "stages": [
            _s("bundeshauptstadt", 0,
               "Die Hauptstadtfestlegung ist durch Bundesgesetz erfolgt und die Laenderbeteiligung beachtet",
               "GG_Art_22", "hauptstadt_durch_bundesgesetz",
               "HAUPTSTADT_OHNE_GESETZ",
               "Art. 22 Abs. 1 GG: Hauptstadt Berlin; Festlegung durch Bundesgesetz mit Laenderbeteiligung"),
            _s("handelsflotte", 1,
               "Bei Handelsflotte ist die Zugehoerigkeit und der Flaggenwechsel geregelt",
               "GG_Art_27", "handelsflotte_geregelt",
               "HANDELSFLOTTE_UNGEREGELT",
               "Art. 27 GG: alle deutschen Kauffahrteischiffe bilden eine einheitliche Handelsflotte"),
            _s("behoerdenpersonal", 2,
               "Bei Personal der Bundesbehoerden ist die Laenderverteilung beachtet",
               "GG_Art_36", "personal_laenderverteilung_beachtet",
               "PERSONALVERTEILUNG_VERLETZT",
               "Art. 36 Abs. 1 GG: Personal der Bundesbehoerden aus allen Laendern, angemessen verteilt"),
            _s("stellvertretung_vertretung", 3,
               "Die Vertretung des Bundesprassidenten ist durch den Bundesratsprassidenten geregelt",
               "GG_Art_57", "vertretung_durch_bundesratsprassidenten",
               "VERTRETUNG_UNGEKLAERT",
               "Art. 57 GG: Vertretung durch den Praesidenten des Bundesrates"),
        ],
        "priorities": [],
    },
}


def main() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    for slug, spec in NEW.items():
        if slug in schema["modules"]:
            raise SystemExit(f"Modul existiert bereits: {slug}")
        schema["modules"][slug] = spec
    with open(SCHEMA_PATH, "w", encoding="utf-8") as fh:
        json.dump(schema, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({"modules": len(schema["modules"]),
                      "stages": sum(len(s["stages"]) for s in schema["modules"].values())},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
