# Benchmark vs. Catala & Lexpedite/Blawx + Ausbauplan (Was noch fehlt)

Alle gemessenen Befunde stammen aus der reproduzierbaren Vergleichssuite [benchmark_vs_catala_lexpedite.py](file:///run/media/julian/ML6/code-as-law/examples/benchmark_vs_catala_lexpedite.py) und den neu bezogenen, SHA-256-verifizierten Entscheidungsdaten ([caselaw_manifest.json](file:///run/media/julian/ML6/code-as-law/corpus/caselaw_manifest.json)).

---

## 1. Empirischer Vergleich (`5` stärker · `3` Parität/Gemischt · `2` messbar schwächer)

| ID | Wettbewerber | Ergebnis | Empirischer Befund |
|---|---|---|---|
| **B01** | **Catala** | `PARITY_NATIVE` | `default`/`exception` ist **nativ** in `.p2law` vorhanden (`default_scope` in AST, Parser, `emit()`, Transpiler) — die frühere Behauptung „fehlt nativ" war falsch. Drei Semantikfehler (Parser überschrieb das Exception-`label`, Evaluator bildete `overridden` nur aus aktiven Branches, fehlender Fakt warf `KeyError`) sind behoben und in [test_default_scope_semantics.py](file:///run/media/julian/ML6/code-as-law/tests/test_default_scope_semantics.py) mit 9 Tests festgehalten. Offen bleibt nur die **Literate-Syntax** (Gesetzestext neben Regel im selben Dokument); der Adapter leistet sie, der native Parser nicht. |
| **B02** | **Catala** | **`WORSE_THAN_CATALA`** | **`0.1 + 0.2 == 0.3` liefert in `LEX-℧` `false` (`0.30000000000000004`)**. Es fehlen exakte `Money`- (Cent-/Dezimalbruch-) sowie `Date`/`Duration`-Typen (z. B. für Fristen nach `§ 187 ff. BGB`, `§ 42 Abs. 3 SGB VIII`, Unterhalt). |
| **B03** | **Lexpedite/Blawx** | `PARITY_FOR_GROUND_STRATIFIED` | Bei geschichteten defeasible Regeln (`bird.yaml`: `tweety` fliegt, `opus` fliegt nicht, `skipper` im Flugzeug fliegt) exakte Parität über [blawx_parser.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/blawx_parser.py). |
| **B04** | **Lexpedite/Blawx (`s(CASP)`)** | **`WORSE_THAN_LEXPEDITE`** | Bei symmetrischen NAF-Zyklen (`p :- not q. q :- not p.`) hängt der Bottom-Up-Fixpunkt von der Klauselreihenfolge ab statt alle stabilen Modelle (`{p}`, `{q}`) zu liefern; **Abduktion fehlender Voraussetzungen** und **`#pred`-NLG-Beweisbäume** / Blockly-UI fehlen. |
| **B05** | **Catala** | `MIXED` | **Stärker:** 4 statische Stabilitäts-Gates (Bijection, keine Duplikat-Module, Epochen-Freeze, Nakano/Wick-Rekursion). **Schwächer:** Kein AOT-Export nach OCaml/TS/Rust und keine formale Coq/Lean-Beweisanbindung. |
| **B06** | **Beide** | **`BETTER_THAN_BOTH`** | Durchgängige Normenhierarchie über **`12` Instrumente (`1.996` Normen)**; Verletzung von `Art. 1(1)` oder `Art. 20(2)/92 GG` bricht deterministisch mit `BOTTOM(GROUNDING_ANCHOR_INVALID)` ab. |
| **B07** | **Beide** | **`BETTER_ON_CORPUS_AND_BINDING`** | Integration von **`24` echten Gerichtsentscheidungen** (`BVerfG`, `BGH`, `BVerwG`, `BSG`, `EuGH`, `VGH/OVG`, `OLG`) inkl. `§ 31 BVerfGG`-Präjudizienanker ([judicial_precedent_bridge.p2law](file:///run/media/julian/ML6/code-as-law/corpus/lex/judicial_precedent_bridge.p2law)); *Lücke:* noch keine automatische *Ratio-Decidendi*-NLP-Extraktion. |
| **B08** | **Beide** | **`BETTER_THAN_BOTH`** | Statische Blockade ungedämpfter Paradoxa, Wick-Kontraktion (`τ > 0`) und quantitative Messung operativer Schließung (`OPEN` `0.03` vs. `AUTOPOIETIC` `0.9822` + Blockade). |
| **B09** | **Beide** | **`BETTER_THAN_BOTH`** | Epistemische Evidenzgrade (`Grade::E -> BOTTOM`), 4-Modi-Fehlschluss-Scan, `Steelman`-Pflicht, `|We⟩`-Eigenbetroffenheit (`λ`), `reflect` (`heterological_check`) & `introspective_delta` (`ε`). |
| **B10** | **Beide** | **`BETTER_THAN_BOTH`** | Born-gewichtete Quantum-Cognition-Abwägung (`Superpose<Verdict>`, `psi = 0.785`) mit expliziter Ablehnung von `Type_B`-Streaming-Artefakten. |

---

## 2. Integriertes Rechtsprechungskorpus (`24` Entscheidungen -> `7` `.p2law`-Dateien)

Heruntergeladen über [fetch_caselaw_sources.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_caselaw_sources.py) aus **Open Legal Data** und **Rechtsprechung-im-Internet (BMJ XML)**:
- `BVerfG` (`9`): `1 BvR 1667/22`, `1 BvR 2333/22`, `1 BvR 1525/20`, `1 BvR 528/19`, `1 BvR 1388/15`, `1 BvR 399/18` (`Art. 6 GG` / `§ 1666 BGB`), sowie `1 BvL 8/15`, `2 BvC 62/14`, `2 BvR 1005/18` (`UN-BRK`).
- `BGH` (`3`): `XII ZB 149/16` (`§ 1666 BGB` / `§ 26 FamFG`), `XII ZB 251/16` (`§ 162 FamFG`), `III ZR 34/25` (`§ 42 SGB VIII` / Amtshaftung).
- `BVerwG` & `BSG` (`4`): `5 C 3/24`, `5 C 11/17`, `5 C 24/12` (`§ 42 SGB VIII`), `BSG B 12 KR 17/12 R` (`UN-BRK`).
- `EuGH`, `VGH BW`, `OVG NRW`, `OLG` (`5`): `EuGH C-568/25` (`Art. 22 DSGVO`), `VGH BW 14 S 2054/24` & `OVG NRW 2 A 51/21` (`§ 35a VwVfG`), `OLG Hessen 6 UF 242/25` (`§§ 26, 162 FamFG`), `OLG Düsseldorf 3 UF 50/25`.
- Amtliche `BMJ-RII`-XMLs (`3`): `BVerwG 9 B 3/09`, `BGH IX ZB 72/08`, `BGH IX ZB 76/09`.

---

## 2a. Staatsgewalten: 0 -> 282 ausführbare Stufen

Vorher hatte keine der drei Säulen eine ausführbare Regel — nur Volltext. Heute
sind es **45 generierte Module mit 282 Stufen**, gemessen an **allen 201
GG-Artikeln**:

| Klasse | Artikel |
|---|---:|
| traegt eine Voraussetzung (`STUFE`) | **152** |
| referenziert, prueft nichts (`ANKER`) | 1 (Art. 20) |
| nur Volltext (`NUR_TEXT`) | 48 — alle begruendet ausgeschlossen |

Regelgestuetzt: **75,6 %**. Die 48 ohne Regel sind 46 Uebergangsartikel
(Art. 116-146) und 2 aufgehobene (Art. 49, 59a); jede mit Einzelbegruendung in
[coverage_exclusions.json](file:///run/media/julian/ML6/code-as-law/corpus/coverage_exclusions.json).
Ein Test haelt `unexplained_text_only == []` fest.

Schema [norm_rule_schema.json](file:///run/media/julian/ML6/code-as-law/corpus/norm_rule_schema.json),
Erzeuger [compile_norm_rules.py](file:///run/media/julian/ML6/code-as-law/corpus/compile_norm_rules.py),
Ausgabe `corpus/lex/generated/` mit SHA-256-Manifest, Messung
[governance_coverage.py](file:///run/media/julian/ML6/code-as-law/corpus/governance_coverage.py),
Bericht [GOVERNANCE_COVERAGE.md](file:///run/media/julian/ML6/code-as-law/GOVERNANCE_COVERAGE.md).

**Grenze:** geprueft werden Voraussetzungen (Kompetenz, Verfahren, Form), nicht die
materielle Richtigkeit des Ergebnisses.

### Gutachtenstil statt Vorlage

[lex_gutachten.py](file:///run/media/julian/ML6/code-as-law/lex_gutachten.py) fuehrt die
Pipeline schrittweise aus und schreibt daraus Obersatz / Subsumtion / Ergebnis.
Der Text entsteht aus dem Lauf, nicht aus einer Vorlage mit eingesetzten Werten.
Drei Fehler wurden dabei gefunden und behoben: negativer Obersatz, ungepruefte
Stufen als „traegt nicht", Verwechslung von Pipeline-Schritt und DSL-Stufe.

### Literate-Form

Der Generator schreibt **191 `law`-Anker** — Gesetzestext-Auszuege neben der Regel,
wie Catala/CLEAN. Als `[Auszug]` gekennzeichnet; der Volltext bleibt im Korpus.

### Verbalisierung

[lex_describe.py](file:///run/media/julian/ML6/code-as-law/lex_describe.py) rendert
jedes Modul als deutschen Fliesstext. Fehlertexte in
[error_texts.json](file:///run/media/julian/ML6/code-as-law/corpus/lex/error_texts.json)
(254 Codes), abgeleitet aus den Modulen durch
[build_error_registry.py](file:///run/media/julian/ML6/code-as-law/corpus/build_error_registry.py) —
nicht gepflegt, damit es keine zweite Wahrheit gibt.

---

## 3. Detaillierter Ausbauplan: Was noch fehlt (Priorisiert)

### P0 — Sprach- und Solver-Lücken gegenüber Catala & Lexpedite schließen
1. **Exakte `Money`- und `Date`/`Duration`-Typen in `lex_upsilon.py` (`B02`):**
   - Festkomma-Typ `Money` (intern `int` Cents / Python `Decimal` oder exakter `Fraction`) statt IEEE-754-`Float` für Unterhalts-, SGB-II/VIII- und Vergabeschwellenwerte.
   - Kalendertyp `Date` / `Duration` inkl. Monatsend-/Schaltjahr-Regeln sowie Fristberechnung (`§ 187 ff. BGB`, „unverzüglich“ / 48h-Eilfristen bei `§ 42 SGB VIII`).
2. **Goal-Directed `s(CASP)`-Interpreter mit Abduktion & NLG-Beweisbäumen (`B04`):**
   - Ersetzung des reinen Bottom-Up-Fixpunkt-Evaluators durch einen Top-Down-Dual-Rule-Solver:
     - Multi-Answer-Set-Auflösung bei geraden Zyklen (`not p`/`not q`) ohne Reihenfolge-Bias.
     - **Abduktive Hypothesen-Suche** („Welche fehlende Tatsache `X` müsste bewiesen sein, damit `§ 1666 BGB`-Schwelle überschritten ist?“).
     - **Natürliche Begründungssynthese** aus `#pred`-Templates auf Deutsch/Englisch als strukturierter richterlicher Begründungsbaum (gekoppelt an `℧.trace`).
3. **Native Literate-Syntax in `LEX-℧` (`B01`, reduziert):**
   - `default` / `exception <label>` ist **bereits nativ** und getestet — dieser Teil
     des Plans ist erledigt (siehe Abschnitt 4). Offen ist allein die
     *Literate*-Form: Gesetzestext und Regel im selben Dokument, side-by-side wie
     bei Catala/CLEAN. Der Adapter kann das, der native Parser nicht.

### P1 — Richterliche Methodenlehre & Rechtsprechungs-Intelligenz
4. **Automatisierte *Ratio-Decidendi*- & *Distinguishing*-Pipeline (`B07`):**
   - Strukturierte Extraktion aus den XML-/HTML-Entscheidungsgründen in **Leitsatz / Tragende Gründe (*Ratio*) / *Obiter Dicta*** + **Vorinstanz-Zitiergraph** (`AG -> OLG -> BGH -> BVerfG`).
   - Formale `distinguish(precedent, case_facts)`- und `overrule(old_ratio, epoch_next)`-Operatoren auf Basis von `metamorphose` (`target_epoch: 2`).
5. **Vollständiger BMJ-RII- & OpenLegalData-Inkrementalsync + Norm-Historisierung:**
   - Statt punktueller Stichprobe von 24 Entscheidungen automatischer Inkrementalsync gefilterter Senats-Streams (`rii-toc.xml` + OpenLegalData API) sowie zeitabhängige Gesetzesfassungen (*lex temporis* zum Stichtag des Sachverhalts).
6. **Kanonische Subsumtions- & Verhältnismäßigkeitsprüfung:**
   - Vierstufiges BVerfG-Prüfschema (*Schutzbereich -> Eingriff -> Legitimer Zweck / Geeignetheit / Erforderlichkeit / Angemessenheit*) als wiederverwendbare `.p2law`-Standardbibliothek mit automatischem `Steelman`-Mildest-Mittel-Test (`§ 1666a BGB`).

### P2 — Verifikation, Interoperabilität & Audit-UI
7. **Compiler-Backends & Formale Beweise (`B05`):**
   - Code-Generator von verifiziertem `LEX-℧`-AST nach TypeScript/Python-Typen sowie **Lean 4 / Coq**-Export für den formalen Beweis von Epochen-Freeze (`℧.lex`), `⊥`-Erreichbarkeit und Wick-Kontraktion.
8. **Interaktiver Beweisbaum- & Autopoiesis-Inspektor (`B04`):**
   - Visueller Scenario-Explorer für Gerichte/Verwaltung/Aufsicht: zeigt parallel den Normenbaum, die angewendeten BVerfG-Präjudizien, den abduktiven Tatsachenbedarf, `|We⟩`-Offenlegungen und die Akten-Rückkopplungstrajektorie.

---

## 4. Umsetzungsstand (Stand der letzten Verifikation)

### B01 / B02 / B04 — geschlossen

| Lücke | Status | Evidenz |
|---|---|---|
| **B02** `Money` (exakt) | **geschlossen** | `MoneyValue` mit `ROUND_HALF_UP`; `0.1 + 0.2 == 0.3` gilt jetzt; `Money/Skalar`, `Money/Money`, Vorzeichen; `DIVISION_BY_ZERO` → `BOTTOM`. |
| **B02** `Date`/`Duration`, Fristen | **geschlossen** | `easter_sunday`, `german_nationwide_holidays`, `statutory_deadline` (§§ 187 Abs. 1/2, 188 Abs. 2, 193 BGB, Feiertags- und Wochenendverschiebung). |
| **B04** Abduktion | **geschlossen** | `solve_scasp_query(allow_open_abduction=True)` liefert die minimale fehlende Voraussetzung; unauswertbare Vergleiche werden **nicht** mehr als Faktum erfunden. |
| **B04** CLP-Vergleiche | **geschlossen** | `>=`, `=<`, `<=`, `>`, `<`, `#>=`, `#=<`, `#=`, `#\=` in Regelkörpern und als Headless-Constraint. |
| **B01** `default`/`exception` nativ | **geschlossen** | `DefaultScopeStmt`/`DefaultBranch` im AST, Parser, `emit()`, Transpiler. Drei Fehler behoben: (1) Parser überschrieb bei `exception "a" base "b"` das eigene `label` mit `b`; (2) `overridden` wurde nur aus **aktiven** Branches gebildet, sodass eine Exception ihr `base` nur verdrängte, wenn das `base` selbst aktiv war — genau umgekehrt zur Catala-Priorität; (3) ein fehlender Fakt in einem Pfadausdruck löste `KeyError` statt `⊥(UNKNOWN_PATH)` aus. 9 Tests, inkl. Wildcard-Exception und Round-Trip. |
| **B01** Literate-Syntax | **offen** | Gesetzestext und Regel im selben Dokument: Adapter ja, nativer Parser nein. |

### Erweiterte Korpora (verifiziert)

| Korpus | Instrumente | Normen | Quelle |
|---|---:|---:|---|
| EU (GRCh, EUV, AEUV, DSGVO, JI-RL, ePrivacy, DSA, KI-VO) | 8 | 858 | EUR-Lex / Cellar |
| UN (erweitert) | 9 | 331 | `lawchat-oss/open-treaties` |
| DE Sozial-/Datenschutz-/Verfahrensrecht | 16 | 3.479 | `gesetze-im-internet.de` |
| Bundesrecht-Nachzügler (StPO, RVG, GKG) | 3 | 844 | `gesetze-im-internet.de` |
| BVerfG-Volltext-Normindex | 9.302 Entscheidungen | 2.584 Normen | Sean Fobbe (Zenodo 16932395) |
| EGMR (HUDOC) | 2 Buckets | 22 Fälle | `hudoc.echr.coe.int` |

Gesamtkontext: **53 Instrumente / 8.971 Normen / 59 Entscheidungen**.

> [!WARNING]
> Die UN-Texte liegen ausschließlich **englisch** vor (`language: "en"`). Das ist eine
> Eigenschaft der Quelle, keine Lücke des Loaders.
> Artikel-IDs folgen der Zitierkonvention des Rechtsprechungsindex (`GRCH_Art_8`,
> `DSGVO_Art_22`, `SGB_II_Sec_31`), sonst könnte keine Zitierung aufgelöst werden.
> Die UN-Quelle nummeriert mit chinesischen Ziffern; der Fetcher konvertiert sie
> (`二十一` → `21`) und lässt Unlesbares unverändert.

### Präzedenzfall-Finder

[precedent_gap_finder.py](file:///run/media/julian/ML6/code-as-law/examples/precedent_gap_finder.py)
kombiniert vier Stufen: Normdichte im verifizierten Korpus → `.p2law`-Prüfung →
`s(CASP)`-Abduktion der fehlenden Rechtfertigungstatsache → Intake-/Coverage-Methodik
auf einem synthetischen Schriftsatz. Ergebnis: [PRECEDENT_GAPS_SOZIAL_DATENSCHUTZ.md](file:///run/media/julian/ML6/code-as-law/PRECEDENT_GAPS_SOZIAL_DATENSCHUTZ.md).

`NO_VERIFIED_PRECEDENT` ist eine **Korpus**-Aussage: keine der 9.302 Entscheidungen
zitiert diese Normen gemeinsam. Es ist kein Beweis, dass keine Entscheidung existiert.
