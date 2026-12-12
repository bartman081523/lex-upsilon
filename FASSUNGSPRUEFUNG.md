# Fassungspruefung: passt die Korpusfassung zur Entscheidung?

Der Korpus fuehrt je Instrument **eine** Fassung, naemlich die aktuelle.
Eine Entscheidung zitierte die Fassung ihres eigenen Datums. Liegt der
belegte Fassungsstand danach, ist es nicht dieselbe Fassung.

Das ist eine **Falsifikation der Fassungsgleichheit**, keine Aussage
darueber, welche Norm sich geaendert hat. Der Fassungsstand gilt fuer das
ganze Instrument.

## Zahlen

- Entscheidungen im Korpus: **59**
- mit Datum und Zitat geprueft: **51**
- Instrumente mit belegtem Fassungsstand: **28**
- davon im Korpus erreichbar: **28**

Die erste Zahl zaehlt die IDs aus `statute_versions` (`SGB_8`), die
zweite die Korpus-Praefixe (`SGB_VIII`). Ohne die Bruecke in
`corpus/instrument_ids.py` waren 16 Staende unter ihrem Korpus-Namen
nicht auffindbar — der Stand war da, der Verweis fehlte.

| Befund | Anzahl |
|---|---:|
| Fassung juenger als Entscheidung (**falsifiziert**) | **32** |
| Fassung passt | 35 |
| Instrument ohne Fassungsstand | 20 |
| Zitat ohne aufloesbares Instrument | 9 |

## Falsifiziert

| Entscheidung | Datum | Instrument | Fassungsstand | Abstand |
|---|---|---|---|---:|
| 1 BvR 1667/22 | 2022-11-15 | GG | 2025-03-22 | 858 Tage |
| 1 BvR 2333/22 | 2022-12-26 | FAMFG | 2026-10-22 | 1396 Tage |
| 1 BvR 2333/22 | 2022-12-26 | GG | 2025-03-22 | 817 Tage |
| 1 BvR 1525/20 | 2021-09-14 | FAMFG | 2026-10-22 | 1864 Tage |
| 1 BvR 1525/20 | 2021-09-14 | GG | 2025-03-22 | 1285 Tage |
| 1 BvR 528/19 | 2020-09-21 | FAMFG | 2026-10-22 | 2222 Tage |
| 1 BvR 528/19 | 2020-09-21 | GG | 2025-03-22 | 1643 Tage |
| 1 BvR 1388/15 | 2015-08-04 | GG | 2025-03-22 | 3518 Tage |
| 1 BvR 399/18 | 2018-03-22 | GG | 2025-03-22 | 2557 Tage |
| 1 BvL 8/15 | 2016-07-26 | GG | 2025-03-22 | 3161 Tage |
| 2 BvC 62/14 | 2019-01-29 | FAMFG | 2026-10-22 | 2823 Tage |
| 2 BvC 62/14 | 2019-01-29 | GG | 2025-03-22 | 2244 Tage |
| 2 BvR 1005/18 | 2020-01-30 | GG | 2025-03-22 | 1878 Tage |
| XII ZB 149/16 | 2016-11-23 | FAMFG | 2026-10-22 | 3620 Tage |
| XII ZB 149/16 | 2016-11-23 | GG | 2025-03-22 | 3041 Tage |
| XII ZB 251/16 | 2016-09-28 | FAMFG | 2026-10-22 | 3676 Tage |
| B 12 KR 17/12 R | 2014-10-15 | GG | 2025-03-22 | 3811 Tage |
| B 12 KR 17/12 R | 2014-10-15 | SGB_9_2018 | 2026-07-24 | 4300 Tage |
| 2 A 51/21 | 2021-12-10 | GG | 2025-03-22 | 1198 Tage |
| 6 UF 242/25 | 2025-12-01 | FAMFG | 2026-10-22 | 325 Tage |
| 1 BvR 810/25 | 2025-08-28 | FAMFG | 2026-10-22 | 420 Tage |
| 1 BvR 1192/24 | 2024-07-01 | FAMFG | 2026-10-22 | 843 Tage |
| 1 BvR 1192/24 | 2024-07-01 | GG | 2025-03-22 | 264 Tage |
| 1 BvR 1178/14 | 2014-11-19 | GG | 2025-03-22 | 3776 Tage |
| 2 BvR 1481/04 | 2004-10-14 | GG | 2025-03-22 | 7464 Tage |
| BVerfGE 31, 194 | 1971-05-04 | BGB | 2002-01-02 | 11201 Tage |
| BVerfGE 31, 194 | 1971-05-04 | BVERFGG | 1993-08-11 | 8135 Tage |
| BVerfGE 31, 194 | 1971-05-04 | GG | 2025-03-22 | 19681 Tage |
| BVerfGE 60, 79 | 1982-02-17 | BGB | 2002-01-02 | 7259 Tage |
| BVerfGE 60, 79 | 1982-02-17 | GG | 2025-03-22 | 15739 Tage |
| XII ZB 238/15 | 2016-04-13 | FAMFG | 2026-10-22 | 3844 Tage |
| XII ZB 238/15 | 2016-04-13 | GG | 2025-03-22 | 3265 Tage |

Jede dieser Zeilen sagt: die Pruefung lief auf einer Fassung,
die es zum Entscheidungszeitpunkt noch nicht gab.

