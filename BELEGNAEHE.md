# Belegnaehe der Regelstufen zum Gesetzestext

Eine Stufe nennt eine Norm. Dieses Modul prueft, ob der Normtext im
Modul als `law`-Anker steht **und** ob der Stufensatz im Wortlaut
verankert ist.

## Zahlen

- Regelstufen mit Norm: **282**
- Ankerluecke (Norm nicht in `target_norms`): **0**
- Normtext nicht im Korpus: **0**
- im Wortlaut verankert, **Volltext** (Belegnaehe >= 0.5): **116** (41.1%)
- mit tragendem **Satz im Volltext** (>= 0.5): **91** (32.3%)
- mittlere Belegnaehe (Volltext): **0.374**

### Dieselbe Messung gegen den gekuerzten Auszug

Die Module zitieren 190 Zeichen (`statute_excerpt.MAX_EXCERPT_CHARS`).
Gegen diesen Auszug gemessen sind die Zahlen niedriger — und der
Unterschied ist kein Textbefund, sondern der Zuschnitt des Zitats:

- im Wortlaut verankert, **Auszug**: **54** (19.1%)
- mit tragendem **Satz im Auszug**: **47** (16.7%)
- Stufen, deren Beleg **nur** der Volltext zeigt: **44**

Die zweite Zahl ist die ehrlichere: gemessen wird gegen den Text, den
der Korpus fuehrt, nicht gegen den Ausschnitt, den dieses Framework
selbst gewaehlt hat. Die erste bleibt trotzdem stehen, weil die
Module den Auszug zeigen — wer ein Modul liest, sieht 190 Zeichen.

## Ankerluecken

Keine. Jede Stufennorm steht als Anker im Modul.

## Die Wortlautluecke ist der eigentliche Befund

Die Ankerluecke ist ein Datenfehler und behebbar. Die Wortlautluecke ist
strukturell: ein Stufensatz ist eine juristische Zusammenfassung, kein
Zitat. Wer aus dem Gesetzestext ableiten will, muss den Satz aus dem
Text gewinnen — und das ist die Arbeit, die dieses Framework noch nicht
leistet.

Am schwaechsten belegt sind:

- `verteidigungsfall`: 9 Stufen unter der Schwelle
- `parlamentsrechte`: 8 Stufen unter der Schwelle
- `bundesregierung`: 7 Stufen unter der Schwelle
- `finanzverfassung`: 6 Stufen unter der Schwelle
- `gr_beruf_eigentum`: 6 Stufen unter der Schwelle
- `gr_ehe_familie_schule`: 6 Stufen unter der Schwelle
- `gr_kunst_wissenschaft_umwelt`: 6 Stufen unter der Schwelle
- `gr_vereinigung_freizuegigkeit`: 6 Stufen unter der Schwelle

## Die Grenze

Wortueberlappung ist ein Indikator fuer Belegnaehe, kein Beweis. Eine
Stufe kann den Normtext korrekt zusammenfassen und trotzdem die falsche
Voraussetzung pruefen. Und sie kann viele Woerter teilen, ohne ihn zu
treffen — deshalb werden Fuellwoerter der Rechtssprache nicht gezaehlt.

