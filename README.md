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
| **Abdeckungsbilanz Staat** | 201 Grundgesetz-Artikel gegen 52 Regelmodule: 152 mit ausführbarer Stufe, 1 Anker, 48 nur Text. |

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

Dieselbe Mechanik trägt andere Rechtsgebiete, sobald der Korpus sie enthält:

- **Steuerrecht** — AO-Verfahrensfehler (Anhörung § 91 AO, Begründung § 121 AO,
  Bestimmtheit § 119 AO), Fristen (§§ 355, 356 AO), Schätzungsbefugnis (§ 162 AO).
- **Sozialrecht** — § 24 SGB X (Anhörung), § 33 SGB X (Begründung), § 35 SGB X
  (Bestimmtheit), § 37 SGB X (Rücknahme), § 44 SGB X (Überprüfung). Der Korpus
  enthält SGB I, II, V, VI, VII, VIII, IX, X, XI, XII.
- **Europarecht** — Art. 22 DSGVO (automatisierte Entscheidung), Art. 15 DSGVO
  (Auskunft), Art. 52 GRCh (Schranken), § 35a VwVfG (automatisierter
  Verwaltungsakt).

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
