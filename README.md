# code-as-law

Ein Korpus deutschen und internationalen Rechts, der sich **maschinell prüfen**
lässt: jede zitierte Norm wird gegen einen SHA-256-verifizierten Volltext
aufgelöst, jede Ableitung läuft in einer ausführbaren DSL, und jeder Bericht ist
byte-reproduzierbar.

Kein Template-Generator. Jede Stufe kann **scheitern** — und sagt dann, woran.

---

## Was hier drin ist

| Verzeichnis | Inhalt |
|---|---|
| `corpus/` | Der Rechtskorpus: normalisierte JSON-Dateien, SHA-256-Manifeste, die DSL-Quellen (`.p2law`), Fetcher und Compiler |
| `examples/` | Die Engines: Dokumenten-Intake, Formprüfung, Abdeckungsanalyse, Rechtsherleitung, Kollisionsdiagnose |
| `tests/` | 564 Tests; die Engine-Invarianten laufen überall, die Fallprüfungen nur mit Falldaten |
| `lex_upsilon.py` | Die Ausführungsmaschine für `.p2law` |
| `reproduce.py` | Korpus-Lock prüfen, neu schreiben, alles verifizieren |
| `update_corpus.py` | Korpus aus den öffentlichen Quellen aktualisieren |
| `requirements.txt` | Die eine externe Abhängigkeit (PyYAML), geprüft von `scripts/check_deps.py` |
| `scripts/privacy_guard.py` | Bricht den Build, wenn Falldaten in den Baum geraten |
| `scripts/check_deps.py` | Bricht den Build, wenn Code ein Modul importiert, das nicht deklariert ist |

---

## Was hier **nicht** drin ist

> [!IMPORTANT]
> Dieses Repository enthält **keine Falldaten**. Nicht anonymisiert, nicht
> „leicht verändert" — gar nicht.

Konkret nicht enthalten:

- Die Dokumente eines konkreten Verfahrens (Beschluss, Schriftsätze, Anlagen)
- Namen von Verfahrensbeteiligten, Bevollmächtigten oder Verfahrensbeiständen
- Aktenzeichen des Verfahrens
- Die Abdeckungsanalyse eines konkreten Falls (sie *ist* der Fall)
- Generierte Berichte über einen Fall

Diese Daten liegen in `examples_no_upload/`, das git-ignoriert ist. Die Engines
lesen von dort, wenn es existiert, und überspringen die Fallprüfungen, wenn
nicht. Ein öffentlicher Checkout ist deshalb **vollständig lauffähig** — er
prüft die Methode, nicht den Fall.

Was getrackt ist: ein **synthetischer** Beispielfall
(`examples/profiles/beispiel_umgangsrecht.json`) mit erfundenen Namen, Gerichten
und Aktenzeichen. Er hat die Struktur eines echten Falls, damit die Engine
end-to-end geprüft werden kann, und keinen seiner Inhalte.

### Der Guard

`scripts/privacy_guard.py` prüft **jede getrackte Datei** gegen eine Musterliste
(`scripts/privacy_patterns.txt`) und bricht CI bei einem Treffer ab. Das ist
kein Ersatz für Sorgfalt, sondern das Netz für den Fall, dass ein hilfreicher
Test-Fixture oder ein kopiertes Berichtsfragment den Fall wieder hereinholt.

```bash
python3 scripts/privacy_guard.py --verbose
```

### Die Abhängigkeit

Genau eine: PyYAML, deklariert in `requirements.txt`. Sie steht dort, weil sie
beim ersten CI-Lauf fehlte — lokal war sie installiert, und acht Tests scheiterten
mit `ModuleNotFoundError: No module named 'yaml'`. Eine Abhängigkeit, die nur in
jemandes `site-packages` existiert, ist nicht deklariert. `scripts/check_deps.py`
liest die Importe aus dem AST und bricht ab, wenn ein externes Modul benutzt wird,
das nicht in `requirements.txt` steht.

```bash
python3 -m pip install -r requirements.txt
python3 scripts/check_deps.py
```

---

## Schnellstart

```bash
git clone <repo> && cd code-as-law

python3 reproduce.py --check          # stimmt der Korpus mit dem Lock überein?
python3 -m unittest discover -s tests # 564 Tests
```

Keine Abhängigkeiten außer Python 3.9+ (Standardbibliothek). Der Korpus ist
mitgeliefert; nichts wird beim Testen heruntergeladen.

---

## Reproduzierbarkeit

Der Korpus ist **Daten**, und Daten ändern sich. `corpus/corpus.lock.json`
registriert SHA-256 je Datendatei — 611 Dateien, ein Digest über die sortierte
Menge. Damit ist „der Korpus" kein Zustand auf irgendeiner Festplatte, sondern
eine überprüfbare Aussage.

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

---

## Berichte

Generierte Berichte gehen nach `reports/` (git-ignoriert). Der Pfad ist über
`LEX_REPORT_DIR` steuerbar — Tests zeigen damit in ein Wegwerf-Verzeichnis, so
dass `unittest discover` den Arbeitsbaum nicht anfassen kann.

```bash
python3 -m examples.filing_coverage      # -> reports/filing_coverage_report.json
LEX_REPORT_DIR=/tmp/x python3 -m examples.grundrechts_radar
```

---

## Fallprofil

Ein Fall ist Daten, nicht Code. Die Coverage-Engine weiß, *wie* man Abdeckung
misst; *welche* Punkte der Fall hat, steht im Profil.

```
examples/profiles/beispiel_umgangsrecht.json   # getrackt, synthetisch
examples_no_upload/profiles/umgangsrecht.json # privat, git-ignoriert
```

Auflösung: `LEX_CASE_PROFILE` → privates Fallprofil (falls genau eines
existiert) → synthetisches Beispiel.

```bash
LEX_CASE_PROFILE=umgangsrecht python3 -m examples.filing_coverage
```

Ein Profil enthält `case` (Gericht, Aktenzeichen, …), `filings` (welcher
Dateiname welche Rolle hat) und `gaps` (die zu prüfenden Punkte mit ihren
Suchmustern und Regeltypen).

---

## CI

`.github/workflows/ci.yml` läuft drei Jobs:

1. **privacy** — der Guard, zuerst und allein. Wenn Falldaten im Baum sind, ist
   ein grüner Testlauf trotzdem ein Leak.
2. **test** — Lock prüfen, Testsuite, Determinismus (zwei Hash-Seeds, gleiche
   Bytes), und die Kontrolle, dass der Testlauf den Arbeitsbaum nicht verändert.
3. **update-dry-run** — bestätigt, dass jede Stufe der Update-Pipeline
   importierbar ist, ohne einen externen Anbieter anzufragen.

---

## Dokumentation

| Datei | Inhalt |
|---|---|
| `SPEC.md` | Die Spezifikation: Korpus, DSL, Semantik |
| `STATUS.md` | Was gemessen ist, was offen ist — mit Zahlen |
| `KOLLISIONSBERICHT.md` | Kollisionsregeln (lex specialis, lex posterior) und ihre Diagnose |
| `FASSUNGSPRUEFUNG.md` | Zeitabhängigkeit: welche Fassung galt wann |
| `GOVERNANCE_COVERAGE.md` | Abdeckung der staatlichen Säulen |
| `BELEGNAEHE.md` | Wie nah ein Beleg am zitierten Text liegt |
| `REPRODUZIERBARKEIT.md` | Lock, Generatoren, Update-Pfad — und ihre Grenzen |

---

## Lizenz

Der **Code** steht unter MIT (siehe `LICENSE`).

Die **Rechtstexte** im Korpus stammen aus öffentlichen Quellen (Gesetze im
Internet, BMJ-XML, UN-Vertragssammlungen, HUDOC, OpenLegalData, Fobbe-Korpora).
Für sie gelten die Bedingungen der jeweiligen Quelle; die SHA-256-Manifeste
nennen Quelle und Abrufzeitpunkt je Datei.
