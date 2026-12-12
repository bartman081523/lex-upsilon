# Autoritätsprofile

Erzeugt von `corpus/build_authority_profiles.py` aus dem BVerfG-Zitationsnetz
(Sean Fobbe, Zenodo 16932395, CC0). Grundlage sind die
**8.256 Entscheidungen mit Entscheidungsjahr**; die
6.418 reinen Referenzknoten ohne Jahr sind ausgeschlossen,
weil sie keine Entscheidung sind und jeden Zähler aufblähen würden.

## Datenqualität: Doppelknoten

- Aktenzeichen mit mehreren Knoten: **190**
- Betroffene Knoten: **435**
- PageRank-Masse auf Doppelknoten: **6,59%**

> [!WARNING]
> Dieselbe Entscheidung erscheint als amtliche Fundstelle (`BVerfGE 90, 22`)
> und als Aktenzeichen-Knoten (`1 BvR 1693/92`). Wer Autorität über Knoten
> summiert, zählt diese Entscheidungen doppelt. Der Anteil wird ausgewiesen,
> **nicht korrigiert**: eine Zusammenlegung müsste Zitationskanten umhängen
> und würde damit ein Netz erfinden, das die Quelle nicht enthält.

## Spruchkörper

| Spruchkörper | Entscheidungen | Publikationsrate | Autorität | Anteil | je Entscheidung |
|---|---:|---:|---:|---:|---:|
| Kammer (`K`) | 6.899 | 0,04% | 0,3234 | 64,34% | 0,0000469 |
| Senat (`S`) | 1.345 | 71,38% | 0,1772 | 35,26% | 0,0001318 |
| Plenum (`P`) | 2 | 100,00% | 0,0016 | 0,32% | 0,0007982 |
| Berichterstatter (`B`) | 10 | 0,00% | 0,0004 | 0,08% | 0,0000396 |

> [!IMPORTANT]
> Der Abstand zwischen Kammer und Senat ist **überwiegend
> Publikationsauswahl**, nicht Autorität des Spruchkörpers. Die amtliche
> Sammlung enthält fast nur Senatsentscheidungen. Deshalb derselbe Vergleich
> getrennt nach Publikationsstatus:

| Spruchkörper | veröffentlicht: n / je Entscheidung | nicht veröffentlicht: n / je Entscheidung |
|---|---:|---:|
| Kammer (`K`) | 3 / 0,0001515 | 6.896 / 0,0000468 |
| Senat (`S`) | 960 / 0,0001578 | 385 / 0,0000667 |
| Plenum (`P`) | 2 / 0,0007982 | 0 / 0,0000000 |
| Berichterstatter (`B`) | 0 / 0,0000000 | 10 / 0,0000396 |

Innerhalb beider Gruppen liegt der Senat weiter vorn — der Effekt
verschwindet also nicht vollständig, ist aber deutlich kleiner als der
Rohvergleich suggeriert.

## Verfahrensart

| Verfahren | Entscheidungen | Anteil Fälle | Anteil Autorität | Verhältnis |
|---|---:|---:|---:|---:|
| Verfassungsbeschwerden; Kommunalverfassungsbeschwerden | 6.947 | 84,14% | 82,05% | 0,98× |
| Einstweilige Anordnungen | 457 | 5,54% | 5,84% | 1,06× |
| Konkrete Normenkontrolle | 402 | 4,87% | 5,66% | 1,16× |
| Organstreitverfahren | 145 | 1,76% | 2,07% | 1,18× |
| Wahlprüfungsverfahren | 157 | 1,90% | 1,80% | 0,94× |
| Abstrakte Normenkontrolle | 76 | 0,92% | 1,22% | 1,32× |
| Verfassungswidrigkeit von Parteien | 21 | 0,25% | 0,42% | 1,65× |
| Plenarentscheidungen | 2 | 0,02% | 0,32% | 13,11× |
| Landesverfassungsstreitigkeiten | 12 | 0,15% | 0,24% | 1,67× |
| Bund-Länder-Streitigkeiten | 11 | 0,13% | 0,12% | 0,89× |

Verhältnis = Autoritätsanteil ÷ Fallanteil. **> 1**: das Verfahren trägt mehr
Gewicht als Fallzahl; **< 1**: Massenverfahren ohne tragendes Gewicht.

## Thema: Basisraten

| Thema | Dokumente | mit Gewicht | Autoritätsmasse | Anteil am Korpus |
|---|---:|---:|---:|---:|
| sozialrecht | 1.006 | 212 | 0,0308 | 6,13% |
| datenschutz | 382 | 118 | 0,0209 | 4,15% |

Die Basisrate ist der Nenner für den Tilt. Ohne sie wäre ein Anteil von 30 %
nicht lesbar: bei 6,1 % Korpusanteil ist 30 % gut fünfmal überrepräsentiert,
bei 50 % wäre es unterrepräsentiert.

> [!WARNING]
> Der Tilt hat eine **harte Obergrenze bei 1 ÷ Basisrate**: 16.3× im Sozialrecht, 24.1× im Datenschutz.
> Jede Norm, die ausschließlich in themenbezogenen Entscheidungen vorkommt,
> sitzt exakt dort. Deshalb wird **nicht nach Tilt sortiert** — das ergäbe eine
> tautologische Liste von SGB-Paragraphen bei 100 %. Sortiert wird nach
> **Themenmasse**: welche Norm trägt das Rechtsgebiet tatsächlich?

### Sozialrecht: tragende Grundrechtsnormen

| Norm | Tilt | Themenanteil der Norm | Themenmasse | Gewicht der Norm | Themen-Dokumente |
|---|---:|---:|---:|---:|---:|
| `GG_Art_3` | 5,0× | 30,59% | 0,02176 | 0,07113 | 153 |
| `GG_Art_20` | 4,8× | 29,20% | 0,01371 | 0,04694 | 95 |
| `GG_Art_2` | 3,7× | 22,52% | 0,01319 | 0,05860 | 78 |
| `GG_Art_6` | 8,9× | 54,27% | 0,01077 | 0,01985 | 70 |
| `GG_Art_14` | 5,7× | 35,17% | 0,01053 | 0,02993 | 67 |
| `GG_Art_1` | 3,8× | 23,23% | 0,00981 | 0,04224 | 49 |
| `GG_Art_12` | 4,4× | 26,96% | 0,00772 | 0,02862 | 46 |
| `GG_Art_100` | 5,2× | 32,15% | 0,00712 | 0,02214 | 51 |
| `GG_Art_19` | 2,4× | 14,94% | 0,00598 | 0,04002 | 34 |
| `GG_Art_103` | 1,6× | 10,02% | 0,00447 | 0,04463 | 23 |

### Datenschutz: tragende Grundrechtsnormen

| Norm | Tilt | Themenanteil der Norm | Themenmasse | Gewicht der Norm | Themen-Dokumente |
|---|---:|---:|---:|---:|---:|
| `GG_Art_1` | 8,0× | 33,09% | 0,01398 | 0,04224 | 74 |
| `GG_Art_2` | 4,4× | 18,46% | 0,01081 | 0,05860 | 46 |
| `GG_Art_19` | 6,4× | 26,66% | 0,01067 | 0,04002 | 52 |
| `GG_Art_20` | 5,0× | 20,73% | 0,00973 | 0,04694 | 42 |
| `GG_Art_3` | 3,0× | 12,25% | 0,00871 | 0,07113 | 47 |
| `GG_Art_10` | 18,0× | 74,93% | 0,00660 | 0,00881 | 33 |
| `GG_Art_13` | 10,6× | 43,80% | 0,00611 | 0,01394 | 26 |
| `GG_Art_103` | 3,2× | 13,10% | 0,00585 | 0,04463 | 20 |
| `GG_Art_12` | 3,8× | 15,67% | 0,00448 | 0,02862 | 27 |
| `GG_Art_6` | 5,2× | 21,59% | 0,00429 | 0,01985 | 18 |

> [!NOTE]
> Nur Normen mit mindestens
> 3 themenbezogenen Entscheidungen werden
> bewertet. Sonst führt eine einzige Entscheidung mit 100 % Anteil die Liste an —
> das wäre kein Profil, sondern ein Zufall.

