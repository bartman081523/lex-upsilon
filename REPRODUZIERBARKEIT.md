# Reproduzierbarkeit

> [!NOTE]
> Dieses Dokument beschreibt den **Mechanismus**, nicht einen Erfolg. Es nennt,
> was gemessen wird, was geprüft wird — und wo das Verfahren an seine Grenze
> kommt.

## Das Problem

Ein Korpus ist Daten. Daten ändern sich: eine Quelle wird nachgeliefert, ein
Gesetz wird geändert, ein Abruf liefert eine andere Fassung. Ohne eine Aussage
darüber, *welcher* Stand gilt, ist „der Korpus" der Zustand einer Festplatte —
und jede Zahl in jedem Bericht ist nur so gut wie der letzte Download.

Drei Fragen sind zu trennen:

1. **Stimmt der Baum mit dem überein, was berichtet wurde?** → Lock
2. **Kann ich den Stand herstellen?** → Generatoren, deterministisch
3. **Darf ich ihn aktualisieren, ohne mich selbst zu belügen?** → Update-Pfad

## Antwort 1: der Lock

`corpus/corpus.lock.json` registriert SHA-256 je Datendatei.

```json
{
  "format": "code-as-law/corpus-lock@1",
  "file_count": 603,
  "digest": "9e8451fb…",
  "files": { "corpus/json/gg.json": "…", … }
}
```

Drei Eigenschaften, die nicht verhandelbar sind:

- **Keine Zeitstempel.** Ein Lock mit Erzeugungszeit ist bei jedem Lauf anders
  und damit als Vergleich nutzlos.
- **Keine absoluten Pfade.** Zwei Checkouts an verschiedenen Orten müssen
  denselben Lock erzeugen, sonst prüft der Lock den Arbeitsplatz, nicht den
  Korpus.
- **Sortierte Schlüssel, Digest über die sortierte Menge.** Reihenfolge darf
  kein Freiheitsgrad sein.

```bash
python3 reproduce.py --check      # Exit 1 + Dateiliste bei Abweichung
python3 reproduce.py --write      # neu schreiben
```

Was der Lock **nicht** leistet: er sagt nichts über die *Richtigkeit* der Daten.
Er sagt nur, dass sich nichts geändert hat. Ob eine Norm richtig zitiert ist,
prüfen die Manifeste und die Tests — nicht der Lock.

### Abgrenzung zu den Manifesten

Der Korpus führt bereits SHA-256-Manifeste je Quelle. Die sind **Eingabe** des
Locks, keine Dopplung: ein Manifest, das seinen eigenen Dateien widerspricht,
ist ein Korpusfehler. Dieses Skript würde den Widerspruch in den Lock
einschreiben, also prüft der Loader ihn vorher.

Ausgenommen vom Lock sind Archiv-Binaries (`.zip`, `.parquet`), die aus einer URL
reproduzierbar sind und deren Inhalt als normalisiertes JSON bereits erfasst ist.

## Antwort 2: die Generatoren

```bash
python3 reproduce.py --verify
```

Das prüft den Lock, lässt alle sechs Generatoren laufen und danach die Testsuite.
Berichte gehen nach `reports/` (`LEX_REPORT_DIR`), nicht in den Baum.

Der Determinismus-Test ist der schärfere Teil: er läuft jeden Generator als
Subprozess mit `PYTHONHASHSEED=1` und `PYTHONHASHSEED=99` und vergleicht die
Datei-Hashes — **ohne** die Zeitstempel-Felder, denn die Frage lautet, ob
derselbe Input denselben Inhalt ergibt, nicht ob der Lauf eine Uhr hatte.

Zwei echte Fehler, die dieser Test gefunden hat:

| Befund | Ursache | Behebung |
|---|---|---|
| Bericht bei gleichem Input verschieden | Iteration über ein `set` ohne `sorted()` | Sortierung vor der Ausgabe |
| Bericht schreibt ins Repo | Pfad hart verdrahtet auf `examples/` | `report_paths.report_path()`, `LEX_REPORT_DIR` |

## Antwort 3: der Update-Pfad

```bash
python3 update_corpus.py --dry-run    # Pipeline zeigen, nichts laden
python3 update_corpus.py              # fetch -> build -> compile
python3 update_corpus.py --stage build
```

Drei Regeln, die den Unterschied machen:

1. **Reihenfolge ist Abhängigkeit, nicht Bequemlichkeit.** Fetch vor build vor
   compile.
2. **Abbruch bei Fehler.** Eine fehlgeschlagene Quelle beendet die Stufe. Ein
   halb aktualisierter Korpus, der als aktuell erscheint, ist schlechter als ein
   alter: er mischt zwei Stände und jede Zahl daraus erbt die Naht.
3. **Lock nur nach vollständigem Erfolg.** Sonst wäre `--check` ein Ritual, das
   man nach jedem Fehlschlag wegklickt.

Der Lock wird bewusst **nicht** automatisch committet. Ein Daten-Update ist eine
Änderung wie jede andere und gehört durch Review.

## Was gemessen ist

| Größe | Wert |
|---|---|
| Datendateien im Lock | 603 |
| Digest | `a420b3df…` |
| Tests mit Profil | alle grün |
| Tests ohne Profil (öffentlicher Klon) | dieselbe Suite, Profilprüfungen übersprungen |
| Getrackte Dateien | 764 |
| Privacy-Muster (öffentlich) | 30, 0 Treffer |

## Die Grenze

- Der Lock sichert **Identität**, nicht **Wahrheit**. Ein falsch zitierter Satz
  mit korrektem Hash bleibt falsch.
- Die Tests prüfen, ob die Werkzeuge tun, was sie behaupten — nicht, ob die
  Regeln juristisch richtig sind.
- `--verify` braucht Netzzugang nur dann, wenn ein Generator ihn braucht. Die
  Testsuite nicht: der Korpus ist mitgeliefert.
- **Ohne eigenes Profil prüft ein Klon die Methode, nicht eine konkrete
  Anwendung.** Die übersprungenen Tests sagen das ausdrücklich; sie schweigen
  nicht.
