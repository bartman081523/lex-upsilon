# Kollisionspruefung ueber den Korpus

Ein belegtes Paar heisst: **beide Normen stehen im Zitatapparat derselben
Entscheidung.** Das ist kein Beweis fuer eine Kollision — es heisst nur,
dass beide im selben Verfahren eine Rolle spielten.

## Datengrundlage

- Entscheidungen mit Zitaten: **58**
- Zitate insgesamt: **366**
- nicht aufloesbare Zitierweise: **90**
- aufloesbar, aber nicht im Korpus: **29**

## Ergebnis

- belegte Paare: **794**
- unentschieden: **448**
- lex superior: **330**
- lex posterior: **11**
- lex specialis: **5**
- Spezialitaet aus dem **Gesetzestext** belegt (Subsidiaritaetsmarker): ja

## Worauf `lex posterior` beruht

| gewinnt | Inkrafttreten | verliert |
|---|---|---|
| `SGB_VIII_Sec_18` | 2021-06-10 | `FAMFG_Sec_112`, `FAMFG_Sec_117`, `FAMFG_Sec_121`, `FAMFG_Sec_151`, `FAMFG_Sec_159`, `FAMFG_Sec_68` |
| `SGB_VIII_Sec_69` | 2021-06-10 | `FAMFG_Sec_162`, `FAMFG_Sec_59`, `FAMFG_Sec_7`, `FAMFG_Sec_74`, `FAMFG_Sec_81` |

Alle 11 Paare sind FamFG (2009-09-01) gegen SGB VIII (2021-06-10).
Die Aussage haengt an **einem** Datum je Instrument — nicht an 11
unabhaengigen Messungen. Wer die Zahl liest, soll das sehen.

## Worauf `lex specialis` beruht

Alle **5** Entscheidungen stammen aus **1** Norm(en): `BGB_FAM_Sec_1666a`.

Das ist kein Verfahren, das Spezialitaet breit entscheidet, sondern
ein Beleg fuer genau den Fall, in dem das Gesetz die Richtung selbst
nennt. Ohne einen solchen Marker bleibt `lex specialis` offen — siehe
`KOLLISIONSMARKER.md`.

## Warum Paare offen bleiben — nach Art des Hindernisses

| Grund | Paare | Was daraus folgt |
|---|---:|---|
| **gleiches Instrument** | **324** | `lex posterior` blind: ein Datum je Instrument, nicht je Norm |
| ranggleich, Inkrafttreten fehlt | **124** | die Luecke ist schliessbar: ein belegtes Datum genuegt |
| ranggleich, Merkmale fehlen | **0** | `lex specialis` nicht entscheidbar, weil der Korpus sie nicht fuehrt |
| Rang verschieden oder unbekannt | **0** | `lex superior` greift nicht, weil die Rangklasse fehlt |
| sonstiges | **0** |

Summe: **448**. Die Zahl steht auch oben als `unentschieden` — hier steht, was sie zusammenzaehlt.

> [!IMPORTANT]
> **72% der offenen Paare stehen im selben Gesetz.**
> Das heisst nicht, dass sie nicht kollidieren koennen — eine
> spaetere Aenderung verdraengt eine fruehere, auch innerhalb
> eines Gesetzes. Es heisst, dass **dieses Modell es nicht sehen
> kann**: `statute_epochs.json` fuehrt ein Datum je Instrument,
> also bekommen beide Normen dasselbe `valid_from`. Was fehlt,
> ist Fassungsgeschichte je Norm — nicht ein weiteres Datum.
> Eine fruehere Fassung dieses Berichts zaehlte diese Paare mit
> den echten Datenluecken zusammen; die erste Korrektur behauptete
> dann „keine Kollision", was zu stark war.

Die schliessbare Luecke, nach Instrumentpaar:

| Paar | offene Paare |
|---|---:|
| BVERFGG / EMRK | 48 |
| BGB_FAM / FAMFG | 31 |
| FAMFG / ZPO | 12 |
| EMRK / VWVFG | 12 |
| BGB_FAM / BVERFGG | 5 |
| EMRK / FAMFG | 4 |
| BVERFGG / VWVFG | 4 |
| BGB_FAM / ZPO | 3 |

> [!NOTE]
> Die uebrige Zahl ist kein Mangel der Pruefung, sondern der Datenlage:
> `statute_epochs.json` kennt fuenf Instrumente. Ohne belegtes Inkrafttreten
> entscheidet `lex posterior` nicht, und ohne benannte Tatbestandsmerkmale
> entscheidet `lex specialis` nicht. Beides waere sonst geraten.

## Beispiele offener Paare

- `BGB_FAM_Sec_1632` / `BGB_FAM_Sec_1671` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: kein belegtes Inkrafttreten.
- `BGB_FAM_Sec_1632` / `FAMFG_Sec_159` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: kein belegtes Inkrafttreten.
- `BGB_FAM_Sec_1671` / `FAMFG_Sec_159` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: kein belegtes Inkrafttreten.
- `BGB_FAM_Sec_1666` / `FAMFG_Sec_60` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: kein belegtes Inkrafttreten.
- `GG_Art_1` / `GG_Art_2` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: gleiches Inkrafttreten.
- `GG_Art_1` / `GG_Art_6` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: gleiches Inkrafttreten.
- `GG_Art_1` / `GG_Art_7` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: gleiches Inkrafttreten.
- `GG_Art_1` / `GG_Art_72` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: gleiches Inkrafttreten.
- `GG_Art_2` / `GG_Art_6` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: gleiches Inkrafttreten.
- `GG_Art_2` / `GG_Art_7` — Keine Regel greift. lex superior: gleicher Rang; lex specialis: Obermenge vorhanden, aber kein Rangunterschied; lex posterior: gleiches Inkrafttreten.


## Vergleich: mit und ohne Marker

| Regel | ohne Marker | mit Marker |
|---|---:|---:|
| lex posterior | 11 | 11 |
| lex specialis | 0 | 5 |
| lex superior | 330 | 330 |
| unentschieden | 453 | 448 |

Der Marker-Scan verschiebt **nur** `lex specialis`; alle anderen Regeln
bleiben unveraendert. Das ist die Gegenprobe: ein Marker, der auch
`lex superior` oder `lex posterior` bewegt, misst nicht, was er messen
soll.

> [!WARNING]
> Der Gewinn sind wenige Entscheidungen aus **einer** Norm. Die
> Datenlage traegt `lex specialis` nicht breit — der Korpus nennt die
> Tatbestandsmerkmale nicht, und der Marker belegt nur die Richtung,
> nicht die Zielnorm.

