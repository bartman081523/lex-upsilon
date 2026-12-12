# Geltungsanordnungen im Gesetzestext

Welche Instrumente sagen selbst, wann sie gelten — und mit welchem Datum.

## Zahlen

- Instrumente im Korpus: **59**
- mit einer Geltungsanordnung (auch relativ): **25**
- mit einem **eindeutigen absoluten** Datum: **3**
- mit mehreren oder fremdbezogenen Daten: **2**
- gar keine Anordnung im Text: **34**

## Eindeutig, und deshalb uebernehmbar

| Instrument | Datum | Art | Beleg |
|---|---|---|---|
| `DSA` | 2024-02-17 | efficacy | `DSA_Art_93` |
| `DSGVO` | 2018-05-25 | efficacy | `DSGVO_Art_99` |
| `IFG` | 2006-01-01 | inforce | `IFG_Sec_15` |

## Mehrdeutig — und warum das ein Befund ist

**`EUV`** — verweist auf Inkrafttreten eines anderen Vertrags
  - `EUV_Art_54`: „Dieser Vertrag tritt am 1. Januar 1993 in Kraft, sofern alle Ratifikationsurkunden hinterlegt worden sind, oder andernfalls am ersten Tag des auf die Hinterlegung der letzten Ratifikationsurkunde folgenden Monats.“

**`EU_AI_ACT`** — gestaffelt: 2025-02-02, 2025-08-02, 2027-08-02
  - `EU_AI_ACT_Art_113`: „Sie gilt ab dem 2. August 2026“

## Was das fuer die Zeitmaschine heisst

Ein Datum je Instrument ist zu grob, und der Grund steht im Text: der
AI Act gilt in Kraft, wird aber in vier Stufen anwendbar. Wer ein
`valid_from` setzt, waehlt eine dieser Stufen und verschweigt die
anderen. Das ist kein Datenmangel — es ist eine Modellgrenze.

Umgekehrt gilt: die 54 Instrumente ohne Epoche haben nicht alle
„kein Datum“. Sie haben ein **relatives** („am zwanzigsten Tag nach
der Veroeffentlichung“) oder gar keines. Der Unterschied ist der
zwischen „nicht im Text“ und „nicht in Ziffern im Text“ — und dieses
Modul liest nur Ziffern.

Ohne jede Anordnung im Korpus (kein Satz nennt Inkrafttreten oder
Geltung): `ASYLBLG`, `BDSG`, `BGB_FAM`, `BGG`, `BVERFGG`, `CAT`, `CEDAW`, `CRC`, `CRPD`, `FAMFG`, `GENOCIDE_CONV`, `GKG`, `ICCPR`, `ICCPR_OP1`, `ICCPR_OP2`, `ICERD`, `ICESCR`, `OP_ICESCR`, `REFUGEE_CONV`, `ROME_STATUTE` …

