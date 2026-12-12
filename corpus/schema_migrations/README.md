# Schema-Migrationen (Archiv)

Die Skripte in diesem Verzeichnis sind **einmalig ausgeführt** und danach
archiviert. Sie dokumentieren, welche Normen wann und mit welcher Begründung in
`corpus/norm_rule_schema.json` aufgenommen wurden — als Beleg, nicht als
Werkzeug.

## Warum archiviert statt gelöscht

Das Schema ist jetzt die Wahrheit. Die Migrationsskripte tragen aber die
**Auswahlbegründung**: warum genau diese 152 Artikel eine Stufe tragen und 48
nicht. Diese Begründung steht in den Moduldocstrings und in
`corpus/coverage_exclusions.json`; die Skripte zeigen zusätzlich, in welcher
Reihenfolge und mit welcher Prüfung die Erweiterung erfolgte.

## Warum nicht erneut ausführbar

Jedes Skript prüft, ob ein Modul bereits existiert, und bricht dann ab:

```
SystemExit: Modul existiert bereits: gesetzgebungskompetenz
```

Das ist Absicht. Ein erneut ausführbares Migrationsskript würde bei
Schemaänderungen stillschweigend doppelte Stufen anlegen oder bestehende
Überschreiben. Ein Abbruch ist die sichere Richtung.

## Reihenfolge

| # | Skript | Wirkung | Stand |
|---|---|---|---:|
| 1 | `extend_norm_rule_schema.py` | 12 Module (Staatsoberhaupt, Regierung, Parlament, Föderalismus, Justiz, Verfahren, Datenschutz, KI, Haushalt, EMRK, GRCh) | 45 → +69 Stufen |
| 2 | `extend_grundrechte_schema.py` | 12 Grundrechtsmodule nach Schutzbereichsgruppen | +72 Stufen |
| 3 | `extend_staatsorganisation_schema.py` | 7 Module (Finanzverfassung, Bund-Länder, Gerichtsverfassung, Gesetzgebungsabschluss, Verteidigungsfall, Gemeinschaftsaufgaben, Bundesverwaltung) | +38 Stufen |
| 4 | `extend_rest_schema.py` | 9 Module (Wehrpflicht, Staatshaftung, Auswärtiges, Finanzhilfen, Bundestag, Regierung, Notverordnung, Gemeinsamer Ausschuss, Verwaltung) | +35 Stufen |
| 5 | `extend_final_schema.py` | 1 Modul (Symbole, Handelsflotte, Behördenpersonal) | +4 Stufen |
| 6 | `extend_anchor_schema.py` | Anker zu Stufen in 15 bestehenden Modulen | +35 Stufen |
| 7 | `extend_last_anchors.py` | letzte 7 Anker zu Stufen | +7 Stufen |

## Was die Migrationen nicht getan haben

Keine Stufe wurde erfunden, um eine Zahl zu erhöhen. Jede Stufe braucht:

- eine Norm, die im Volltextkorpus existiert (geprüft von
  `test_every_rule_module_norm_exists_in_the_corpus`),
- eine Voraussetzung, deren Fehlen gerügt werden kann,
- einen Abbruchgrund mit deutschem Text.

Wo eine dieser drei Bedingungen nicht erfüllt war, wurde der Artikel **nicht**
aufgenommen — und steht mit Begründung in `corpus/coverage_exclusions.json`.

## Der ehrliche Blick auf die Zahlen

Die 152 von 201 Artikeln sind **nicht** gleichmäßig verteilt. Die Grundrechte
haben 19 von 22 (die drei fehlenden sind aufgehoben oder Art. 18-Verwirkung, die
als Stufe in `gr_wehrpflicht_verwirkung` steckt). Die 46 Artikel der
Übergangsbestimmungen haben 0 — mit Absicht.

Wer die Zahl als „75 % des Grundgesetzes sind formalisiert" liest, liest sie
falsch. Richtig ist: **jede der 152 Stufen prüft eine Voraussetzung; keine
davon entscheidet den Fall.**
