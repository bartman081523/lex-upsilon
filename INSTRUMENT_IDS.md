# Bruecke zwischen den Instrument-ID-Raeumen

| `statute_versions` | Korpus | Fassungsstand |
|---|---|---|
| `BDSG_2018` | `BDSG` | 2026-05-12 |
| `BGB` | `BGB_FAM` | 2002-01-02 |
| `GKG_2004` | `GKG` | 2014-02-27 |
| `SGB_1` | `SGB_I` | 2026-07-22 |
| `SGB_10` | `SGB_X` | 2001-01-18 |
| `SGB_11` | `SGB_XI` | 2026-07-24 |
| `SGB_12` | `SGB_XII` | 2026-07-24 |
| `SGB_2` | `SGB_II` | 2011-05-13 |
| `SGB_3` | `SGB_III` | 2026-07-24 |
| `SGB_4` | `SGB_IV` | 2009-11-12 |
| `SGB_5` | `SGB_V` | 2026-10-06 |
| `SGB_6` | `SGB_VI` | 2002-02-19 |
| `SGB_7` | `SGB_VII` | 2026-05-12 |
| `SGB_8` | `SGB_VIII` | 2012-09-11 |
| `SGB_9_2018` | `SGB_IX` | 2026-07-24 |
| `TTDSG` | `TDDDG` | 2026-11-30 |

Jeder Eintrag ist einzeln begruendet — siehe `corpus/instrument_ids.py`.
Eine automatische Normalisierung waere geraten: `SGB_9_2018` traegt eine
Jahresangabe, die keine Nummer ist, und `BGB` heisst im Korpus `BGB_FAM`,
weil dort nur Buch 4 liegt.

