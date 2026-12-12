# Status: was steht, was fehlt

Alle Zahlen sind aus den erzeugten Berichten gelesen, nicht geschaetzt.
Die Reihenfolge folgt der Schwere der Luecke, nicht der Bequemlichkeit.

## 1. Der Bestand

| Groesse | Wert |
|---|---:|
| Normen im Korpus | 8971 |
| Instrumente | 59 |
| Regelmodule | 45 |
| GG-Artikel mit Pruefstufe | 152 von 201 |
| regelgestuetzt | 75.6% |
| unerklaerte Luecken | 0 |
| Datendateien im Lock | 611 |
| getrackte Dateien | 772 |
| Tests | 564 |

## 1a. Was nicht im Repository ist

Die Trennung von Fall und Framework ist vollstaendig, nicht teilweise. Nicht
enthalten und nicht in der Historie:

- die Dokumente eines konkreten Verfahrens
- Namen von Beteiligten, Bevollmaechtigten, Verfahrensbeistand
- Aktenzeichen des Verfahrens
- die Abdeckungsanalyse des Falls (sie ist der Fall, nicht die Methode)
- generierte Berichte ueber einen Fall
- der ehemalige Dateiname einer generierten Vorlage, der das Aktenzeichen im
  Dateinamen trug (in der Historie umbenannt, weil filter-repo nur Inhalte
  ersetzt, keine Pfade)

Ein oeffentlicher Checkout ist lauffaehig: 564 Tests, davon 30 uebersprungen,
0 Fehler. Die uebersprungenen pruefen den Fall und sagen das ausdruecklich.

Der Privacy-Guard prueft die *Struktur* solcher Fehler, nicht Namen: eine
oeffentliche Denylist echter Namen waere selbst die Veroeffentlichung, die sie
verhindern soll. Die Namen liegen in `private/` (git-ignoriert).

## 2. Behoben in dieser Runde

| Fehler | Wirkung |
|---|---|
| 8 Stufen ohne Anker | Stufe nannte eine Norm, das Modul belegte sie nicht |
| 16 Fassungsstaende unauffindbar | `SGB_8` vs `SGB_VIII`; 12 statt 28 erreichbar |
| Epochen-Lookup nahm die erste Epoche | alle 11 `lex posterior` kippten |
| BVerfGG auf erfundenen 75 | 57 falsche `lex superior` |
| `nur_zulaessig_wenn` zu grob | 106 Treffer, 105 Verfahrensvoraussetzungen |
| `set()` ohne `sorted()` | Bericht seed-abhaengig |
| `render_markdown` nie aufgerufen | Abdeckungsbericht handgepflegt |
| unbekannter Nachweis verschluckt | Gutachten sagte "alles traegt" |
| Belegnaehe gegen 190-Zeichen-Auszug | 44 Belege abgeschnitten; 16,7 % statt 32,3 % |
| `Grade::E` galt als Nachweis | `bool("Grade::E")` ist wahr; jedes Grade trug |
| `Grade::A` galt nicht als Nachweis | `min_grade_ok` kannte das Praefix nicht |
| Gutachten nannte seine Fassung nicht | 21 von 59 pruefen gegen juengeren Text |
| Unentschieden als eine Zahl | 324 davon stehen im selben Gesetz |

## 3. Gemessen, nicht behoben

| Messung | Wert | Bedeutung |
|---|---:|---|
| `lex superior` | 330 | Rangordnung, tragfaehig |
| `lex posterior` | 11 | haengt an **einem** Datum je Instrument |
| `lex specialis` | 5 | alle aus **einer** Norm (§ 1666a BGB) |
| unentschieden | 448 | keine Regel greift — der Grund steht darunter |
| davon gleiches Gesetz | 324 | `lex posterior` blind: ein Datum je Instrument, nicht je Norm |
| davon Inkrafttreten fehlt | 124 | die schliessbare Luecke |
| Stufen mit tragendem Satz | 91 von 282 (32.3%) | Stufen sind Paraphrasen, keine Zitate |
| davon im 190-Zeichen-Auszug | 16.7% | 44 Stufen verlieren ihren Beleg am Zuschnitt |
| Instrumente mit Inkrafttretens-Epoche | 5 | Zeitmaschine ist duenn |
| Instrumente mit Fassungsstand | 28 von 59 | Fassungsstand ist nicht Inkrafttreten |

## 4. Offen

### 4.1 Die Stufen sind nicht aus dem Text gewonnen

282 Regelstufen, davon 91 mit einem tragenden Satz im Normtext (32.3%). Das ist der Unterschied zu Catala/Lexpedite: dort wird der Regeltext aus dem Gesetz erzeugt; hier ist er von Hand geschrieben und nachtraeglich geprueft. Eine niedrigere Schwelle wuerde die Zahl heben und den Befund falsch machen.

Ein Teil dieser Luecke war ein Messfehler: gegen den gekuerzten Auszug gemessen waren es nur 16.7%. 44 Stufen tragen ihren Beleg jenseits der 190-Zeichen-Grenze. Der Befund bleibt, ist aber kleiner als zuerst berichtet.

### 4.2 Die Zeitachse ist breiter als tief

28 Fassungsstaende, aber nur 5 Inkrafttretens-Epochen. Der Fassungsstand sagt „bis hierher sind Aenderungen eingearbeitet", nicht „ab hier gilt". `lex posterior` kann deshalb nicht breiter werden, ohne dass jemand die Inkrafttretens-Daten erschliesst.

### 4.3 Die 31 Instrumente ohne Fassungsstand

EU-Recht (AEUV, EUV, GRCh, DSGVO, AI Act, DSA, EPrivacy, JI-RL), UN-Recht (ICCPR, ICESCR, CEDAW, CAT, CRC, ICERD, CRPD, Fluechtlingskonvention, Voelkermordkonvention, Rom-Statut, UDHR) und die EMRK. Sie kommen nicht aus BMJ-XML, tragen also kein `standangabe`. Das ist eine echte Luecke, kein fehlender Verweis — und sie ist mit dem vorhandenen Material nicht zu schliessen.

### 4.4 `inforce` vs `efficacy`

Akoma Ntoso trennt „in Kraft" von „anwendbar". Diese Umsetzung kennt weder das eine noch das andere als eigene Semantik: sie kennt den Fassungsstand. Rueckwirkung, Uebergangsrecht und Aussetzung sind damit nicht abbildbar.

### 4.5 Die Kollisionsregeln entscheiden nicht aus dem Text

`lex specialis` gewinnt 5 Entscheidungen aus einer Norm, weil genau eine Norm einen Subsidiaritaetsmarker traegt. Das ist die ehrliche Grenze: ein Marker belegt, *dass* die Norm auf eine andere verweist, nicht *auf welche*.

## 5. Was die Tests sagen — und was nicht

Die Testsuite prueft, ob die Werkzeuge tun, was sie behaupten: dass ein Gutachten an der richtigen Stelle abbricht, dass ein Bericht reproduzierbar ist, dass eine ID aufgeloest wird. Sie prueft **nicht**, ob eine Regel juristisch richtig ist. Ein gruener Test ist eine Aussage ueber Software, keine ueber Recht.

