# code-as-law

Ein Korpus deutschen und internationalen Rechts, der sich **maschinell prüfen**
lässt: jede zitierte Norm wird gegen einen SHA-256-verifizierten Volltext
aufgelöst, jede Ableitung läuft in einer ausführbaren DSL, und jeder Bericht ist
byte-reproduzierbar.

Kein Template-Generator. Jede Stufe kann **scheitern** — und sagt dann, woran.

---

## Was das Werkzeug kann

| Fähigkeit | Was sie leistet |
|---|---|
| **Normauflösung** | Jede Zitatangabe (`Art. 6 Abs. 1 DSGVO`, `§ 28 VwVfG`, `§ 37 SGB IX`) wird auf einen Korpusabschnitt abgebildet — oder als nicht auflösbar gemeldet. Kein stiller Fallback. |
| **Ausführbare Ableitung** | Rechtsprüfungen stehen als `.p2law`-Module: stratifiziert, typgeprüft, mit `BOTTOM`-Codes, die den Abbruch benennen. `lex_upsilon.py` führt sie aus. |
| **Abdeckungsmessung** | Ein Profil beschreibt, welche Punkte zu prüfen sind. Die Engine misst je Punkt: gedeckt, offen, nur fremd belegt, widerlegt — mit Belegstelle. |
| **Kollisionsdiagnose** | Wo zwei Normen dieselbe Frage regeln, zeigt der Korpus `lex specialis` / `lex posterior` und die offenen Paare. |
| **Fristberechnung** | § 187/188 BGB inklusive Monatsend-Klemmung, § 63 FamFG, § 70 VwGO — als reine Arithmetik, nicht als Prosa. |
| **Gutachtenstil** | Die Engine erzeugt Prüfvermerke mit Stufenleiter; jede Stufe trägt `getragen`, `nicht getragen` oder `nicht erreicht`. |
| **Reproduzierbarkeit** | Der Lock registriert SHA-256 je Datendatei. Zwei Checkouts desselben Commits erzeugen byte-identische Locks. |
| **Fremdsprachen-Adapter** | Catala, s(CASP)/Blawx, Rego, Cedar, CLEAN, L4 und Akoma Ntoso werden gelesen und auf eine gemeinsame IR abgebildet — mit typisiertem Ausdrucksauswerter statt Textdurchreichung. |
| **Abdeckungsbilanz Staat** | 201 Grundgesetz-Artikel gegen 54 Regelmodule: 152 mit ausführbarer Stufe, 1 Anker, 48 nur Text. |

---

## Beispiele

Die folgenden Punkte sind **synthetisch** und zeigen, welche Klasse von Frage
das Werkzeug tragen kann. Keiner davon stammt aus einem Verfahren.

### Datenschutzaufsicht — formelle und materielle Mängel

`examples/profiles/beispiel_datenschutz.json` (getrackt, erfunden) prüft sieben
Punkte an einem Verwaltungsakt:

- **Bestimmtheit** — § 37 Abs. 1 VwVfG: trägt der Tenor die Vollstreckung?
- **Ermessen** — § 40 VwVfG: ist die Rechtsfolge ermessensfehlerfrei?
- **Begründung** — § 39 Abs. 1 VwVfG: trägt die Begründung die Rechtsfolge?
- **Rechtsgrundlage** — Art. 6 Abs. 1 DSGVO: benannt oder nur behauptet?
- **Auskunft** — Art. 15 Abs. 1 DSGVO: verweigert, und mit welcher Begründung?
- **Widerspruchsfrist** — § 70 VwGO: gewahrt?
- **Anhörung** — § 28 Abs. 1 VwVfG: unterblieben und geheilt?

### Grundrechtsprüfung — die Verhältnismäßigkeitsleiter

`corpus/lex/rechtsherleitung_grundrechte.p2law` führt sieben Stufen aus:
Schutzbereich → Eingriff → legitimer Zweck → Geeignetheit → Erforderlichkeit →
Angemessenheit → Entscheidungserheblichkeit. Anker sind Art. 2 Abs. 1 i.V.m.
Art. 1 Abs. 1 GG, Art. 3 Abs. 1 GG, Art. 8 Abs. 1 und Abs. 2 EMRK, Art. 52
Abs. 1 GRCh, Art. 19 Abs. 4 GG sowie §§ 28, 39, 40 VwVfG.

Die Leiter ist generisch. Sie beantwortet nicht „liegt ein Grundrechtseingriff
vor?", sondern „welche Stufe trägt nicht, und welcher Code benennt das?".

### Steuerrecht und Sozialrecht

Dieselbe Mechanik trägt andere Rechtsgebiete, sobald der Korpus sie enthält. Beide
Pfade liegen als generierte Module vor:

- **Steuerrecht** — `corpus/lex/generated/ao_steuerbescheid.p2law`, sechs Stufen:
  Anhörung (§ 91 AO), Bestimmtheit (§ 119 AO), Begründung (§ 121 AO),
  Schätzungsbefugnis (§ 162 AO), Einspruchsfrist (§ 355 AO),
  Rechtsbehelfsbelehrung (§ 356 AO). Korpus: `corpus/statutory_json/ao.json`
  (501 Paragraphen).
- **Sozialrecht** — `corpus/lex/generated/sgb_x_verwaltungsakt.p2law`, sechs Stufen:
  Amtsermittlung (§ 20 SGB X), Anhörung (§ 24 SGB X), Bestimmtheit (§ 33 SGB X),
  Begründung (§ 35 SGB X), Bekanntgabe (§ 37 SGB X), Rücknahme/Aufhebung
  (§§ 44, 45, 48 SGB X). Der Korpus enthält SGB I, II, III, IV, V, VI, VII, VIII,
  IX, X, XI, XII.
- **Europarecht** — Art. 22 DSGVO (automatisierte Entscheidung), Art. 15 DSGVO
  (Auskunft), Art. 52 GRCh (Schranken), § 35a VwVfG (automatisierter
  Verwaltungsakt).

Beide Module werden aus `corpus/norm_rule_schema.json` erzeugt; die Zitate daneben
sind Auszüge aus dem verifizierten Volltext, keine Paraphrase.

Ein neues Rechtsgebiet braucht keinen neuen Code, sondern einen neuen Korpus und
ein Profil. Genau dafür ist der Lock da.

---

## Schnellstart

```bash
git clone <repo> && cd code-as-law

python3 -m pip install -r requirements.txt   # PyYAML, die eine Abhängigkeit
python3 reproduce.py --check                 # stimmt der Korpus mit dem Lock überein?
python3 -m unittest discover -s tests        # die Suite
```

Python 3.9+ und die Standardbibliothek. Der Korpus ist mitgeliefert; beim Testen
wird nichts heruntergeladen.

---

## Reproduzierbarkeit

Der Korpus ist **Daten**, und Daten ändern sich. `corpus/corpus.lock.json`
registriert SHA-256 je Datendatei und einen Digest über die sortierte Menge.
Damit ist „der Korpus" kein Zustand auf irgendeiner Festplatte, sondern eine
überprüfbare Aussage.

```bash
python3 reproduce.py --check    # Exit 1 mit Dateiliste bei Abweichung
python3 reproduce.py --write    # Lock neu schreiben (nach bewusstem Update)
python3 reproduce.py --verify   # Lock + alle Generatoren + Testsuite
```

Der Lock enthält **keine** Zeitstempel und **keine** absoluten Pfade: zwei
Checkouts desselben Commits erzeugen byte-identische Locks.

### Daten aktualisieren

```bash
python3 update_corpus.py --dry-run   # zeigt die Pipeline, lädt nichts
python3 update_corpus.py             # fetch -> build -> compile
python3 update_corpus.py --stage build
```

Bricht eine Stufe ab, wird **nicht** weitergebaut und der Lock **nicht** neu
geschrieben. Ein halb aktualisierter Korpus, der als aktuell erscheint, ist
schlechter als ein alter.

### Die eine Abhängigkeit

PyYAML, deklariert in `requirements.txt`. `scripts/check_deps.py` liest die
Importe aus dem AST und bricht ab, wenn ein externes Modul benutzt wird, das
nicht deklariert ist — eine Abhängigkeit, die nur in jemandes `site-packages`
existiert, ist nicht deklariert.

```bash
python3 scripts/check_deps.py
```

---

## Berichte

Generierte Berichte gehen nach `reports/` (git-ignoriert). Der Pfad ist über
`LEX_REPORT_DIR` steuerbar — Tests zeigen damit in ein Wegwerf-Verzeichnis, so
dass `unittest discover` den Arbeitsbaum nicht anfassen kann.

```bash
python3 -m examples.filing_coverage        # -> reports/filing_coverage_report.json
LEX_REPORT_DIR=/tmp/x python3 -m examples.grundrechts_radar
```

### Woher die Dokumente kommen

`load_filings()` liest das Fallverzeichnis **rekursiv**. Eine Akte ist nicht
flach: Anlagen liegen in Unterordnern, ein Gerichtsexport in seinem eigenen.
Ohne Rekursion bliebe eine später eingegangene Entscheidung unsichtbar und der
Bericht würde stillschweigend eine überholte Entscheidung prüfen.

Zwei Arten von Einträgen sind **keine** Einreichungen und werden übersprungen:

| Eintrag | Grund |
|---|---|
| Name beginnt mit `_` oder `.` | Arbeitsmaterial: Textdump neben dem PDF, Zwischenstand, Analyse |
| gleicher Dateiname in zwei Ordnern | Kollision würde ein Dokument still überschreiben; der erste Treffer in sortierter Reihenfolge gilt |

Wer eine PDF nach `.txt` konvertiert, legt den Dump also als `_name.txt` ab.
Sonst zählt dieselbe Entscheidung zweimal und jede Summe im Bericht ist falsch.

---

## Profile

Ein Profil beschreibt die zu prüfenden Punkte, nicht die Engine. Die
Coverage-Engine weiß, *wie* man Abdeckung misst; *welche* Punkte ein Fall hat,
steht im Profil.

```
examples/profiles/beispiel_datenschutz.json   # getrackt, synthetisch
$LEX_CASE_PROFILE                             # privates Profil, wenn gesetzt
```

Auflösung: `LEX_CASE_PROFILE` → privates Profil (falls genau eines existiert) →
synthetisches Beispiel.

```bash
LEX_CASE_PROFILE=beispiel_datenschutz python3 -m examples.filing_coverage
```

Ein Profil enthält `case` (Gericht, Aktenzeichen, …), `filings` (welcher
Dateiname welche Rolle hat) und `gaps` (die zu prüfenden Punkte mit ihren
Suchmustern und Regeltypen).

Ein Profil kann Punkte als `trap` markieren (nicht verfolgen, mit Begründung)
oder als `resolved_negative` (geprüft und widerlegt). Beide erscheinen nicht als
offene Lücke — sonst fordert der Bericht ein Rechtsmittel, das man gerade
abwehrt.

### Mehrere Entscheidungen in einem Verfahren

Ein Verfahren sammelt Entscheidungen: erste Instanz, dann Rechtsmittel. Die
Engine ordnet sie nach **Instanz und Datum** und trennt zwei Rollen:

- Die **älteste** Entscheidung, die einen Punkt zeigt, liefert die Fundstelle
  (`source_span_in_decision`) — dort entstand der Mangel.
- Eine **spätere** Entscheidung kann den Punkt **erledigen**
  (`ERLEDIGT_DURCH_OBERGERICHT`). Er zählt dann weder als offen noch als gedeckt:
  er braucht keinen weiteren Vortrag, und der eigene Vortrag hat ihn nicht
  erledigt.
- Hat sie ihn nur **vorläufig** geregelt (`VORLAEUFIG_GEREGELT`), bleibt er
  **offen** — siehe den nächsten Abschnitt.

Ob ein Punkt erledigt ist, leitet die Engine **nicht** aus einem Texttreffer ab.
Der Kopf einer Entscheidung nennt alle Beteiligten, die Gründe zitieren die
Vorinstanz — ein Treffer ist ein Signal, keine rechtliche Wertung. Diese Wertung
steht im Profil:

```json
"settled_by": {
  "stage_rank": 3,
  "outcome": "Berufung zurückgewiesen",
  "evidence_probes": ["die Beschwerde ist unbegründet"]
}
```

### Vorläufig ist nicht entschieden

Ein Beschwerdegericht kann nach § 64 Abs. 3 FamFG die Vollziehung aussetzen und
den Zwischenzustand regeln. Die Hauptsache bleibt offen. Wer das als Erledigung
liest, meldet einen Punkt als abgeschlossen, den niemand abgeschlossen hat — und
rät davon ab, ihn in der Endentscheidung weiterzuverfolgen.

Die Engine erkennt eine vorläufige Regelung an **mindestens zwei** unabhängigen
Markern (§ 64 Abs. 3 FamFG, Aussetzung der Vollziehung, einstweilige Anordnung,
„bis zur Endentscheidung"). Zwei, weil ein einzelner Marker auch in einem
Beschluss steht, der eine solche Regelung nur *zitiert*. Ein so erkannter Punkt
bekommt den Status `VORLAEUFIG_GEREGELT` und bleibt **offen**.

Dieselbe Wertung lässt sich im Profil festhalten, wenn der Beschluss sich nicht
selbst als vorläufig bezeichnet:

```json
"regulated_by": {
  "stage_rank": 3,
  "outcome": "Vollziehung ausgesetzt",
  "evidence_probes": ["..."]
}
```

`regulated_by` statt `settled_by` — der Name sagt, was gilt: geregelt, nicht
entschieden.

`stage_rank` ist die Mindestinstanz, die entschieden haben muss (1 Amts-,
2 Land-, 3 Oberlandes-, 4 Bundesgerichtshof). `evidence_probes` ist optional und
nennt eigene Suchmuster für die Belegstelle — nötig, wenn das Obergericht unter
einer anderen Norm argumentiert als der Mangel. Ohne `settled_by` bleibt der
Punkt offen; ein bloßer Treffer wird nur als `addressed_in_later_decision`
berichtet.

Der Bericht nennt unter `decisions_considered`, welche Entscheidungen er gesehen
hat, und unter `decision_under_review`, welche er prüft.

---

## Grenzen der Adapter

Die Adapter lesen fremde Regelsprachen, sie sind keine Compiler. Was gemessen ist,
steht hier; was nicht geht, wird als Lücke gemeldet statt als Ergebnis ausgegeben.

| Sprache | Gelesen | Nicht modelliert |
|---|---|---|
| Catala | Scopes, Strukturen, Enumerationen, Prioritäten (`label`/`exception`), typisierte Ausdrücke: Geld, Datum + Dauer mit Monatsend-Klemmung, Prozent, `if`, `match … with pattern -- V : e`, Quantoren, `number of`/`sum of`, `soit … dans`, Scope-Aufruf `(S with x = a).y` | Scope-Applikation auf ein Argument (`X.output de arg`), Modul-Includes über Dateigrenzen |
| s(CASP)/Blawx | Klauseln, NAF inkl. nicht-stratifizierter Zyklen, `#abducible`, `#const`, `#pred`-NLG, Kopfränder-Constraints, Variablen-Grounding über die Herbrand-Universum | Aggregate (`#sum`, `#count`, `#max`), `#minimize`-Optimierung |
| Rego, Cedar, CLEAN, L4, Akoma Ntoso, LegalRuleML | Struktur, Regeln, Deklarationen | sprachspezifische Auswertungssemantik |

Zwei Fehlerklassen sind bewusst geschlossen, weil sie wie Ergebnisse aussahen:

- **Direktiven als Fakten.** `#show grant/1` wurde als Klausel gespeichert und war
  damit in jedem Answer Set ableitbar. Direktiven sind jetzt Metasyntax
  (`metadata["directives"]`), keine Atome.
- **Rohtext als Wert.** Ein nicht auswertbarer Catala-Rumpf wurde mit Status `OK`
  und dem Quelltext als Wert zurückgegeben. Jetzt: `CATALA_UNEVALUATED_EXPRESSION`
  mit `expression` und `reason`.

Die Messung über den Catala-Korpus (78 Regeln in fünf Dateien) ergibt 53,8 %
typisierte Ausdrücke; die Restfehler sind überwiegend nicht synthetisierbare
Scope-Eingaben der Sonde, nicht Parser-Lücken.

---

## CI

`.github/workflows/ci.yml` läuft drei Jobs:

1. **privacy** — `scripts/privacy_guard.py` prüft jede getrackte Datei gegen
   eine Musterliste und bricht bei einem Treffer ab. Zuerst und allein: ein
   grüner Testlauf mit personenbezogenen Daten im Baum wäre trotzdem ein Fehler.
2. **test** — Lock prüfen, Testsuite, Determinismus (zwei Hash-Seeds, gleiche
   Bytes), und die Kontrolle, dass der Testlauf den Arbeitsbaum nicht verändert.
3. **update-dry-run** — bestätigt, dass jede Stufe der Update-Pipeline
   importierbar ist, ohne einen externen Anbieter anzufragen.

---

## Aufbau

| Pfad | Inhalt |
|---|---|
| `corpus/` | Der Rechtskorpus: normalisierte JSON-Dateien, SHA-256-Manifeste, DSL-Quellen (`.p2law`), Fetcher und Compiler |
| `examples/` | Die Engines: Dokumenten-Intake, Formprüfung, Abdeckungsanalyse, Rechtsherleitung, Kollisionsdiagnose |
| `dsl_adapters/` | Adapter für fremde Regelsprachen: Catala (mit typisiertem Ausdrucksauswerter), s(CASP)/Blawx, Rego, Cedar, CLEAN, L4, Akoma Ntoso, LegalRuleML |
| `tests/` | Die Suite; Engine-Invarianten laufen überall, Fallprüfungen nur mit privatem Profil |
| `lex_upsilon.py` | Die Ausführungsmaschine für `.p2law` |
| `reproduce.py` | Korpus-Lock prüfen, neu schreiben, alles verifizieren |
| `update_corpus.py` | Korpus aus den öffentlichen Quellen aktualisieren |
| `requirements.txt` | Die eine externe Abhängigkeit (PyYAML) |
| `scripts/privacy_guard.py` | Bricht den Build bei personenbezogenen Daten im Baum |
| `scripts/check_deps.py` | Bricht den Build bei nicht deklarierten Importen |

---

## Dokumentation

| Datei | Inhalt |
|---|---|
| `SPEC.md` | Die Spezifikation: Korpus, DSL, Semantik |
| `STATUS.md` | Was gemessen ist, was offen ist — mit Zahlen |
| `KOLLISIONSBERICHT.md` | Kollisionsregeln (`lex specialis`, `lex posterior`) und ihre Diagnose |
| `FASSUNGSPRUEFUNG.md` | Zeitabhängigkeit: welche Fassung galt wann |
| `GOVERNANCE_COVERAGE.md` | Abdeckung der staatlichen Säulen |
| `BELEGNAEHE.md` | Wie nah ein Beleg am zitierten Text liegt |
| `REPRODUZIERBARKEIT.md` | Lock, Generatoren, Update-Pfad — und ihre Grenzen |
| `GEWALTENTEILUNG_JUGENDAMT.md` | Gewaltenteilung und Doppelrolle einer Behörde, als ausführbares Modell |

---

## Lizenz

Der **Code** steht unter MIT (siehe `LICENSE`).

Die **Rechtstexte** im Korpus stammen aus öffentlichen Quellen (Gesetze im
Internet, BMJ-XML, UN-Vertragssammlungen, HUDOC, OpenLegalData, Fobbe-Korpora).
Für sie gelten die Bedingungen der jeweiligen Quelle; die SHA-256-Manifeste
nennen Quelle und Abrufzeitpunkt je Datei.
