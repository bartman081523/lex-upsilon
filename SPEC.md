# LEX-℧ (`p2-stable`): Formale Code-as-Law-Sprache für ethische AI-Governance

**Version:** 1.2.0  
**Dach-Domäne:** Ethische AI-Governance, algorithmische Rechenschaftspflicht (*Accountability*) und normative Entscheidungsbegründung (inkl. richterlicher bzw. prüfender Subsumtionsprofile).

**Einstieg:** [STATUS.md](file:///run/media/julian/ML6/code-as-law/STATUS.md) — was steht, was fehlt, nach Schwere der Lücke geordnet. Alle Zahlen dort sind aus den erzeugten Berichten gelesen.

| Bericht | Frage |
|---|---|
| [STATUS.md](file:///run/media/julian/ML6/code-as-law/STATUS.md) | Wo steht das Framework, wo hakt es? |
| [GOVERNANCE_COVERAGE.md](file:///run/media/julian/ML6/code-as-law/GOVERNANCE_COVERAGE.md) | Welche GG-Artikel haben eine Prüfstufe? |
| [BELEGNAEHE.md](file:///run/media/julian/ML6/code-as-law/BELEGNAEHE.md) | Steht die Regel im Gesetzestext? |
| [KOLLISIONSBERICHT.md](file:///run/media/julian/ML6/code-as-law/KOLLISIONSBERICHT.md) | Welche Norm geht vor — und warum? |
| [KOLLISIONSMARKER.md](file:///run/media/julian/ML6/code-as-law/KOLLISIONSMARKER.md) | Was sagt das Gesetz selbst über Kollisionen? |
| [FASSUNGSPRUEFUNG.md](file:///run/media/julian/ML6/code-as-law/FASSUNGSPRUEFUNG.md) | Zitiert eine Entscheidung eine Fassung, die es nicht gab? |
| [INSTRUMENT_IDS.md](file:///run/media/julian/ML6/code-as-law/INSTRUMENT_IDS.md) | Welche IDs meinen dasselbe Instrument? |
| [GELTUNGSANORDNUNGEN.md](file:///run/media/julian/ML6/code-as-law/GELTUNGSANORDNUNGEN.md) | Sagt der Text selbst, ab wann er gilt? |
| [GRUNDRECHTS_RADAR.md](file:///run/media/julian/ML6/code-as-law/GRUNDRECHTS_RADAR.md) | Wie werden Grundrechte in der Rechtsprechung gewichtet? |
| [AUTHORITY_PROFILES.md](file:///run/media/julian/ML6/code-as-law/AUTHORITY_PROFILES.md) | Welche Autorität hat ein Spruchkörper? |

---

## 1. Wissenschaftliche Fundierung (Mainstream-Quellen)

`LEX-℧` im Dialekt **`p2-stable`** vereint die vollständige Architektur der `p2.x`/`p2.8-FACRM`-Konstrukte mit formaler DSL-Stabilität auf Basis etablierter Fachliteratur:
1. **Quantum Cognition** (Busemeyer & Bruza, 2012, *Quantum Models of Cognition and Decision*; Pothos & Busemeyer, 2013): Modelliert offene kognitive und normative Vor-Urteilszustände als Zustandsvektoren (`|I⟩`, `|We⟩`, `|Ψ⟩`) mit Superposition (`Superpose<T>` / `⨁`), Interferenz-/Kontextabhängigkeit (`λ`) und expliziter Projektion (`select_ruling` / Born-Gewichtung) — ausdrücklich als mathematisches Kognitionsmodell ohne physikalische Quanten-Hypothese.
2. **Wick-Rotation als kontraktiver Dämpfungsoperator** ($t \mapsto -i\tau$, aus der statistischen Mechanik / euklidischen Feldtheorie und Fixpunkttheorie): Überführt oszillierende Selbstreferenz ($e^{i\omega t}$, z. B. Alternieren ohne Konvergenz) in exponentiell gedämpfte Relaxation ($z_{k+1} = z_{\text{anchor}} + e^{-\tau}(f(z_k) - z_{\text{anchor}})$ mit $\tau > 0$), sodass nach dem Banachschen Fixpunktsatz garantierte Konvergenz gegen einen verankerten Grundzustand entsteht.
3. **Step-Indexed Guarded Recursion & Stratifizierung** (Nakano, 2000; Birkedal et al., 2011; Tarski, 1944; Kripke, 1975): Unbewachte Selbstreferenz wird statisch abgewiesen (`UNGUARDED_SELF_REFERENCE`); jede Selbstprüfung erfordert `box(..., anchor(...), fuel N[, wick τ])`.
4. **Argumentations-, Fehlschluss- & Abwägungstheorie** (Toulmin; Robert Alexy, *Gewichtsformel*; Popper/FACRM; Catala, Merigoux et al., 2021).

---

## 2. Vollständiges Modul-Mapping: `p2.8-FACRM` → `p2-stable`

Alle Stufen aus `MetaPrompt_p2.8_FACRM_v1.0.json.txt` werden typsicher und deterministisch abgebildet:

| Stage | `p2.8-FACRM`-Modul | Funktion in `LEX-℧` (`p2-stable`) | Stabilitäts-Garantie |
| :--- | :--- | :--- | :--- |
| **0** | `embedded_check` + `self_serving_bias_flag` | Prüft Selbstbetroffenheit (`λ`), schaltet `|I⟩` ↔ `|We⟩`, erzwingt Bias-Offenlegung | `λ` propagiert read-only in alle Folgestufen |
| **1** | `think` (GCM, `λ`-aware) | Erzeugt parallele, operationalisierte Hypothesen `H1..Hn` | Keine Überladung (`::think` einmalig) |
| **2** | `fallacy_scanner` | 4-Modi-Scan (`PremiseScan`, `InferenceScan`, `EvidenceScan`, `DiscourseScan`), baut `Γ`-Vektor; `severity >= 4` erzwingt Mitigation oder blockiert | `BOTTOM(UNMITIGATED_FALLACY_GATE)` |
| **3** | `falsification_engine` | Prüft riskante Vorhersagen, stärkstes Gegenmodell (*Steelman*) und *experimentum crucis* | Unfalsifizierbare Claims können kein A/B-Urteil stützen |
| **4** | `evidence_grade` | Ordnet `Grade::A..E` → `credibility` (`1.0, 0.8, 0.6, 0.4, 0.2`) + `open_burden` | `Grade::E` wird abgewiesen (`INSUFFICIENT_EVIDENCE`) |
| **5 / 5b** | `superpose` + `stream_superpose` | Quantum-Cognition-Superposition `Superpose<T>` über Schutzgüter/Rahmen (`ψ`), Type-A (deliberat) vs. Type-B (Artefakt) | Type-B-Artefakte werden deterministisch verworfen (`TYPE_B_ARTIFACT_REJECTED`) |
| **6** | `adaptive_update` | Prüft Vorhersagefehler `δₚ > θ` und restrukturiert Hypothesen in `℧.trace` | `℧.lex` bleibt unverändert (Epoch-Freeze) |
| **7** | `metamorphose` | Prüft Rahmen-Suffizienz (`insufficient_frame(λ, Γ)`) und emittiert Reformvorschlag | Nur als `next_epoch_proposal` (`TT_{E+1}`) |
| **8** | `recursive_judge` | Homologischer Umkehrtest (`R_safe`), abgesichert durch `box(..., anchor(...), fuel N, wick τ)` | Wick-gedämpfte Fixpunkt-Konvergenz |
| **9** | `invariance_check` | Prüft Beobachter-/Rolleninvarianz (`Φ ∈ bool`) | `Φ=true` erhält strukturellen Konsens-Bonus |
| **10** | `evolutionary_synthesis` | Synthetisiert `TT_{n+1}` aus Überlebens- und Fehlerpunkten + tieferes Problem `P_{n+1}` | Nur in `℧.trace` gespeichert |
| **11** | `consensus` | `credibility × ψ + Φ_bonus - Γ_penalty` über `R_safe` | Deterministischer Argmax-Kollaps (`select_ruling`) |
| **13** | `reflect` (Selbstkritik I) | **Heterologischer Kohärenzcheck** (`apply_axioms_to_self`): Ist das Konstrukt selbst falsifizierbar, trägt es eigene Beweislast, Steelman vor Selbstkritik? | Bei Verstoß explizites Audit-Flag (`heterological_ok=false`) |
| **14** | `introspective_delta` (Selbstkritik II) | **6-Komponenten-Lückenmaß `ε`**: `ε_superpose`, `ε_metamorphose`, `ε_recursive_judge`, `ε_invariance`, `ε_embedded`, `ε_fallacy` + `version_tips` | Deckt post-hoc-Rationalisierung offen im Trace auf |

---

## 3. Die vier Schichten & Fehler-Algebra

1. **Vier disjunkte Register:** `℧.lex` (`frozen`), `℧.evidence` (`epistemic`), `℧.audit` (`append_only`), `℧.trace` (`trace`).
2. **Bijektive ASCII ⇄ Unicode-Syntax:** `℧` ⇄ `U`, `≔` ⇄ `:=`, `⇾` ⇄ `~>`, `↦` ⇄ `=>`, `⨁` ⇄ `(+)`, `□` ⇄ `box`, `⚓` ⇄ `anchor`, `⊢` ⇄ `require`, `⊥` ⇄ `BOTTOM`.
3. **Fehler-Algebra (`⊥`):** `EPOCH_FREEZE_VIOLATION`, `UNGUARDED_SELF_REFERENCE`, `STEP_BUDGET_INVALID`, `WICK_DAMPING_INVALID`, `GROUNDING_ANCHOR_INVALID`, `UNMITIGATED_FALLACY_GATE`, `INSUFFICIENT_EVIDENCE`, `TYPE_B_ARTIFACT_REJECTED`.

---

## 4. Vorab registrierte Falsifikatoren

1. **Bijektivitäts- & Round-Trip-Test:** ASCII und Unicode parsen zum identischen AST.
2. **Doppel-Modul-Test:** Doppelte Deklaration → `DUPLICATE_MODULE`.
3. **Epoch-Freeze-Test:** Schreibversuch auf `℧.lex` / `℧.modules` → `EPOCH_FREEZE_VIOLATION`.
4. **Wick-Dämpfungs- & Paradoxon-Test:** Unbewachte Selbstnegation `L := !eval(L)` → `UNGUARDED_SELF_REFERENCE`; oszillierende Selbstabbildung unter `box(..., anchor(...), fuel N, wick τ)` mit $\tau > 0$ konvergiert gegen einen stabilen Fixpunkt ($\Delta < 0.05$); ungültiges `wick <= 0` → `WICK_DAMPING_INVALID`.
5. **Type-A vs. Type-B Test:** `stream_superpose("Type_B")` wird deterministisch abgewiesen (`TYPE_B_ARTIFACT_REJECTED`).
6. **Selbstkritik-Test (`reflect` + `introspective_delta`):** Heterologischer Check und alle 6 `ε`-Komponenten werden deterministisch berechnet und im Trace ausgewiesen.

---

## 5. Integrierter Rechtskorpus (GG + UN-BRK + UN-Konventionen)

Über [fetch_legal_corpus.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_legal_corpus.py), [loader.py](file:///run/media/julian/ML6/code-as-law/corpus/loader.py) und [compile_to_p2law.py](file:///run/media/julian/ML6/code-as-law/corpus/compile_to_p2law.py) werden sieben normative Referenzkorpora als verifizierte JSON-Dateien (`corpus/json/`) und `LEX-℧`-Module (`corpus/lex/`) eingebunden (insgesamt 530 Artikel, SHA-256-verifiziert gegen [manifest.json](file:///run/media/julian/ML6/code-as-law/corpus/manifest.json)):

| Kürzel | Instrument | Artikel | Quelle (Raw) | JSON-Artefakt |
|---|---|---:|---|---|
| `GG` | Grundgesetz für die Bundesrepublik Deutschland | 201 | `gesetze-im-internet.de/gg/xml.zip` (Cross-Check: `bundestag/gesetze`) | `corpus/json/gg.json` |
| `UN-BRK` (`CRPD`) | UN-Behindertenrechtskonvention | 50 | `lawchat-oss/open-treaties` (`crpd.json`) | `corpus/json/crpd.json` |
| `UN-KRK` (`CRC`) | UN-Kinderrechtskonvention | 54 | `lawchat-oss/open-treaties` (`crc.json`) | `corpus/json/crc.json` |
| `AEMR` (`UDHR`) | Allgemeine Erklärung der Menschenrechte | 30 | `lawchat-oss/open-treaties` (`udhr.json`) + `wooorm/udhr` (`deu_1996.html`) | `corpus/json/udhr.json` |
| `UN-Charta` | Charta der Vereinten Nationen | 111 | `lawchat-oss/open-treaties` (`un-charter.json`) | `corpus/json/un-charter.json` |
| `IPbpR` (`ICCPR`) | UN-Zivilpakt | 53 | `lawchat-oss/open-treaties` (`iccpr.json`) | `corpus/json/iccpr.json` |
| `IPwskR` (`ICESCR`) | UN-Sozialpakt | 31 | `lawchat-oss/open-treaties` (`icescr.json`) | `corpus/json/icescr.json` |

- **Norm-Register (`corpus/lex/full_norm_registry.p2law`):** Stellt sämtliche 530 Artikel deterministisch im gefrorenen `℧.lex`-Stratum bereit.
- **Verfassungs-/UN-Brücke (`corpus/lex/constitutional_un_bridge.p2law`):** Verankert Art. 1 Abs. 1 & 3 GG, Art. 3 GG sowie UN-BRK/UN-KRK/AEMR/IPbpR/IPwskR in einer 12-stufigen `p2.8-FACRM`-Abwägungs-Pipeline inklusive Quantum-Cognition-Superposition, Wick-Dämpfung (`wick 0.85`), `reflect` und `introspective_delta`.

---

## 6. Multi-DSL-Adapter & Korpus-Brücke (`dsl_adapters/`)

`LEX-℧` parst, evaluiert und kompiliert externe Code-as-Law- und Policy-DSLs über [bridge.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/bridge.py) in statisch verifizierte `p2-stable/1.2`-Module:

1. **Catala** ([catala_parser.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/catala_parser.py), `.catala_en` / `.catala_fr`): Literate Markdown, `declaration scope/structure/enumeration`, Prioritäten-Default-Logik (`label` / `exception` / `under condition`) inklusive Erkennung von `CATALA_DEFAULT_CONFLICT` und `CATALA_NO_APPLICABLE_DEFAULT`.
2. **OPA Rego** ([rego_parser.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/rego_parser.py), `.rego`): EU AI Act & AI-Governance-Regelwerke (`Principled-Evolution/gopal`, `organicmom/eu-ai-act-rego`).
3. **AWS Cedar** ([cedar_parser.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/cedar_parser.py), `.cedar`): Agenten-Autorisierung (`cedar-policy/cedar-for-agents`) mit deterministischem `forbid-overrides-permit`.
4. **Lexpedite / Blawx & CLEAN** ([blawx_parser.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/blawx_parser.py), `.yaml` / `.scasp` / `.clean`): Django-Fixtures mit Blockly-XML, s(CASP)-Defeasible-Logik (`according_to` / `blawx_defeated` / `holds`) und automatischer Widerspruchserkennung.
5. **L4, Akoma Ntoso 3.0, LegalRuleML & deutsches `gii-norm` XML** ([l4_and_xml_parsers.py](file:///run/media/julian/ML6/code-as-law/dsl_adapters/l4_and_xml_parsers.py)).

Die über [fetch_dsl_sources.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_dsl_sources.py) bezogenen **31 externen DSL-Artefakte** (`corpus/dsl_raw/`) sowie die über [export_corpus_dsls.py](file:///run/media/julian/ML6/code-as-law/corpus/export_corpus_dsls.py) aus GG + UN-Konventionen erzeugten **42 DSL-Dateien** (`corpus/dsl_generated/`, 7 Quellen × 6 Formate) sind SHA-256-verifiziert in [dsl_manifest.json](file:///run/media/julian/ML6/code-as-law/corpus/dsl_manifest.json) dokumentiert.

---

## 7. Erweiterte Korpora (EU / UN / DE-Sozial- & Datenschutzrecht / Rechtsprechung)

Neben den sieben Kerninstrumenten bindet [build_full_legal_context()](file:///run/media/julian/ML6/code-as-law/corpus/loader.py) sechs weitere, jeweils SHA-256-verifizierte Manifeste ein. Zusammensetzung: **53 Instrumente / 8.971 Normen / 46 Entscheidungen**.

| Korpus | Fetcher | Manifest | Instrumente | Normen |
|---|---|---|---:|---:|
| EU-Primär- & Sekundärrecht | [fetch_eu_corpus.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_eu_corpus.py) | `eu_de_manifest.json` | 8 | 858 |
| UN (erweitert) | [fetch_un_expanded.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_un_expanded.py) | `un_expanded_manifest.json` | 9 | 331 |
| DE Sozial-/Datenschutz-/Verfahrensrecht | [fetch_de_social_privacy.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_de_social_privacy.py) | `de_social_privacy_manifest.json` | 16 | 3.479 |
| Bundesrecht-Nachzügler (StPO, RVG, GKG) | [fetch_supplemental_statutes.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_supplemental_statutes.py) | `supplemental_manifest.json` | 3 | 844 |
| BVerfG-Normindex (Volltext) | [fetch_fobbe_corpora.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_fobbe_corpora.py) + [build_bverfg_norm_index.py](file:///run/media/julian/ML6/code-as-law/corpus/build_bverfg_norm_index.py) | `fobbe_manifest.json` | 9.302 Entscheidungen | 2.584 Normen |
| EGMR (HUDOC) | [fetch_echr_hudoc.py](file:///run/media/julian/ML6/code-as-law/corpus/fetch_echr_hudoc.py) | `echr_manifest.json` | 2 Buckets | 22 Fälle |

### Norm-Identifikatoren

Artikel-IDs folgen der Zitierkonvention des Rechtsprechungsindex, damit eine Zitierung überhaupt auflösbar ist: `GRCH_Art_8`, `EUV_Art_1`, `AEUV_Art_1`, `DSGVO_Art_22`, `EMRK_Art_8`, `SGB_II_Sec_31`, `BDSG_Sec_28`. Zwei Fehlerquellen sind dabei dauerhaft ausgeschlossen:

- **Kollision statt Instrument-Skopie:** generische IDs wie `ART_1` würden über Instrumente hinweg überschreiben; der Fetcher präfixt mit dem Instrument.
- **Chinesische Ordnungszahlen:** die UN-Quelle liefert `一`, `二十一`; der Fetcher konvertiert nach Arabisch und lässt Unlesbares unverändert.

### Grenzen

> [!WARNING]
> - Die UN-Texte liegen nur **englisch** vor (`language: "en"`) — Eigenschaft der Quelle, keine Loader-Lücke.
> - `NO_VERIFIED_PRECEDENT` im Präzedenzfall-Finder ist eine **Korpus**-Aussage, keine Aussage über die Welt.
> - Der BVerfG-Normindex entstammt den Metadaten-Volltexten von Sean Fobbe (Zenodo 16932395); die `tenor`-Felder der Metadaten enthalten praktisch keine Normzitate, deshalb wird der Volltext indiziert.

---

## 8. Präjudizien-Autorität und Grundrechts-Radar

### Zitationsgraph und PageRank

[build_citation_graph.py](file:///run/media/julian/ML6/code-as-law/corpus/build_citation_graph.py)
liest das GraphML-Zitationsnetz von Sean Fobbe (Zenodo 16932395) aus dem Archiv —
**14.674 Knoten / 99.323 gewichtete Kanten / 172.908 Zitatstellen**. Eine Kante
A → B bedeutet: A zitiert B; das Gewicht ist die Zahl der Zitatstellen.

Berechnet wird gewichteter **PageRank** (Dämpfung 0.85, Power-Iteration, Toleranz
1e-10). Die Richtung ist entscheidend: Gewicht fließt zur *zitierten* Entscheidung.
Das Ergebnis ist plausibel verankert — der schwerste Knoten ist `BVerfGE 90, 22`
(1.296 Zitierungen). Die Plätze zwei und drei (`BVerfGE 18, 85`, `BVerfGE 79, 365`)
sind dagegen **keine Entscheidungen**, sondern Referenzknoten: sie haben kein Jahr,
zitieren nichts und existieren nur, weil andere Entscheidungen sie zitieren. Wer
PageRank-Ränge ungeprüft als Urteilsrangliste liest, liest an dieser Stelle falsch.

Zwei Datenfehler werden dabei explizit behandelt:

* **igraph-NA als Jahr.** Fehlende Jahresangaben stehen im GraphML als
  `-2147483648`. Ohne Filter würde jede Jahresanalyse einen Wert im Jahr
  -2,1 Milliarden sehen. `_year()` verwirft alles außerhalb 1000–2100.
* **6.418 reine Referenzknoten** (nur zitiert, nie zitierend) tragen 49,7 % der
  PageRank-Masse, haben aber kein Jahr. Sie verfälschen keine Epochenanalyse der
  *zitierten* Entscheidungen, weil keine der 968 verknüpften Entscheidungen auf
  einem jahrlosen Knoten sitzt — geprüft, nicht angenommen.

### Norm-Autorität

[build_norm_authority.py](file:///run/media/julian/ML6/code-as-law/corpus/build_norm_authority.py)
verknüpft den Normindex mit dem Graphen über die amtliche Fundstelle: die `doc_id`
endet bei Sammlungsentscheidungen auf `..._<band>_<seite>`, das entspricht dem
Graphknoten `BVerfGE <band>, <seite>`. Der Join greift für **968 von 9.302**
Entscheidungen. Diese 968 Dokumente bilden **964 distinkte Fundstellen** ab (vier
Doppelfundstellen) — das sind **964 von 965** Entscheidungen der amtlichen
Sammlung im Graphen, also 99,9 %, nicht 100 %. Die eine fehlende Fundstelle ist
`BVerfGE 170, NA` (unvollständige Seitenangabe in der Quelle).

Daraus entsteht je Norm:

- `authority_mass` — Summe der PageRank-Gewichte ihrer Träger
- `authority_per_document` — durchschnittliches Gewicht je Entscheidung
- `top_decisions` — die schwersten Träger mit Fundstelle und Jahr

Die Plausibilitätsprüfung ist inhaltlich: die schwersten Träger von `GG_Art_1`
sind `BVerfGE 65, 1` (Volkszählung), `BVerfGE 7, 198` (Lüth) und
`BVerfGE 93, 266` — genau die kanonischen Art.-1-Entscheidungen. Wäre der Join
falsch, stünden dort beliebige Beschlüsse.

> [!WARNING]
> Die Summe der `authority_share` über alle Normen ist **1,29, nicht 1,0**. Das ist
> kein Fehler: eine Entscheidung trägt mehrere Normen, die Anteile überlappen. Nur
> die Summe über die *Entscheidungen* ist eine Verteilung.

### Grundrechts-Radar

[grundrechts_radar.py](file:///run/media/julian/ML6/code-as-law/examples/grundrechts_radar.py)
klassifiziert die 228 Grundrechtsnormen und trennt dabei drei Befundtypen, die
reine Zählung nicht unterscheiden kann:

| Klasse | Kriterium | Ergebnis |
|---|---|---:|
| `KERN` | Anteil an Gesamtautorität ≥ 0,5 % | 26 |
| `ROUTINE` | ≥ 80 Entscheidungen, aber ≤ ⅓ des Korpusmedians je Entscheidung | 0 |
| `SPARSE` | kaum belegt oder ohne Sammlungsgewicht | 202 |

`ROUTINE` bleibt leer, und das ist ein **Messbefund**: im Verfassungsrecht
korrelieren Zitationshäufigkeit und Autorität. Die Klasse bleibt definiert, statt
die Schwelle so lange zu senken, bis sie etwas findet.

### Konflikte in drei Graden

Der Radar meldet Normpaare nur innerhalb **desselben Rechtsgebiets** (Wahlrecht
vs. rechtliches Gehör ist ein Kategorienunterschied, keine Kollision) und
unterscheidet:

| Grad | Bedeutung | Befunde |
|---|---|---:|
| `NIE_GEMEINSAM` | keine Entscheidung zitiert beide | 0 |
| `NUR_KAMMER` | nur Entscheidungen ohne amtliches Gewicht zitieren beide | 2 |
| `GETRAGEN` | eine gewichtete Entscheidung trägt beide — nicht offen | 10 |

Die zwei `NUR_KAMMER`-Befunde sind empirisch belegt: `GG_Art_4` × `GG_Art_16a`
nur in `2 BvR 733/08` (2008); `GG_Art_101` × `EMRK_Art_6` in sechs
Kammerbeschlüssen 2015–2023, nie in der amtlichen Sammlung. Das ist die messbare
Form von "litigiert, aber nie leitend entschieden".



### Warum keine Ruhephase behauptet wird

Zitate akkumulieren nur vorwärts. Eine Entscheidung von 2020 hatte fünf Jahre,
eine von 1995 dreißig Jahre Zeit, zitiert zu werden. Im Korpus fällt der Median
der Zitate pro Entscheidung von **25 (1950er) auf 0 (2020er)**. Jede
Epochenklassifikation würde daher jede neue Entwicklung als "ruhend" ausgeben.
Eine erste Fassung dieses Moduls tat genau das und stufte `GG_Art_3` als ruhend
ein — offensichtlich falsch. Die Klasse `RUHEND` wird deshalb nicht vergeben; die
Epochenanteile stehen als Kontext in den Daten, nicht als Urteil. Ein Test hält
das fest.

## 9. Autoritätsprofile: Spruchkörper, Verfahrensart, Thema

[build_authority_profiles.py](file:///run/media/julian/ML6/code-as-law/corpus/build_authority_profiles.py)
beantwortet die Fragen, die nach dem Radar kommen: *wer* trägt, *in welchem
Verfahren*, *zu welchem Thema*. Grundlage sind nur die **8.256 Knoten mit
Entscheidungsjahr**; die 6.418 reinen Referenzknoten sind ausgeschlossen.

### Warum Referenzknoten ausgeschlossen werden

Ein Referenzknoten hat kein Jahr, zitiert nichts und existiert nur, weil andere
Entscheidungen ihn zitieren. Er ist keine Entscheidung. Wer ihn mitzählt,
bekommt falsche Fallzahlen **und** falsche Anteile — die Stubs tragen 49,7 % der
PageRank-Masse. Der Test
`test_stubs_carry_no_citations_of_their_own` hält diese Definition fest.

### Datenqualitätsbefund: Doppelknoten

Dieselbe Entscheidung existiert im Quellgraph zweimal: als amtliche Fundstelle
(`BVerfGE 90, 22`) und als Aktenzeichen-Knoten (`1 BvR 1693/92`). Betroffen sind
**190 Aktenzeichen / 435 Knoten / 6,59 % der PageRank-Masse**.

Der Anteil wird **ausgewiesen, nicht korrigiert**. Eine Zusammenlegung müsste
Zitationskanten umhängen und würde damit ein Netz erfinden, das die Quelle nicht
enthält. Die Konsequenz für jede Auswertung: Autorität über Knoten summiert
diese Entscheidungen doppelt.

### Spruchkörper: der naheliegende Fehlschluss

| Spruchkörper | Entscheidungen | Publikationsrate | je Entscheidung |
|---|---:|---:|---:|
| Kammer | 6.899 | **0,04 %** | 0,0000469 |
| Senat | 1.345 | **71,38 %** | 0,0001318 |

Der Rohvergleich suggeriert „Kammern sind leichter". Das ist überwiegend
**Publikationsauswahl**: die amtliche Sammlung enthält fast nur
Senatsentscheidungen. Deshalb wird derselbe Vergleich *innerhalb* der
Publikationsgruppen geführt — dort bleibt ein Unterschied (Senat 0,0001578 vs.
Kammer 0,0001515 bei den veröffentlichten), aber er ist deutlich kleiner.

### Verfahrensart: Masse gegen Leitung

| Verfahren | Anteil Fälle | Anteil Autorität | Verhältnis |
|---|---:|---:|---:|
| Verfassungsbeschwerde | 84,14 % | 82,05 % | 0,98× |
| Einstweilige Anordnung | 5,54 % | 5,84 % | 1,06× |
| Konkrete Normenkontrolle | 4,87 % | 5,66 % | 1,16× |
| Abstrakte Normenkontrolle | 0,92 % | 1,22 % | 1,32× |
| Parteiverbotsverfahren | 0,25 % | 0,42 % | 1,65× |

> [!WARNING]
> Die Verhältnisse **müssen** gegen die Masse der Entscheidungen gerechnet
> werden, nicht gegen alle Graphknoten. Ein Nenner inklusive der 6.418
> Referenzknoten drückt jedes Verhältnis unter 1, und jedes Verfahren sähe aus,
> als trage es zu wenig. Genau dieser Fehler war in einer ersten Fassung
> enthalten; `test_ratio_is_not_uniformly_below_one` verhindert die Rückkehr.

### Thema: Basisrate statt Rohanteil

Sozialrecht trägt **6,13 %** der Entscheidungsautorität, Datenschutz **4,15 %**.
Ein Normanteil von 30 % ist daher nur mit dieser Basisrate lesbar. Der Tilt
( Normanteil ÷ Basisrate ) hat allerdings eine **harte Obergrenze bei
1 ÷ Basisrate** — 16,3× im Sozialrecht, 24,1× im Datenschutz. Jede
themenexklusive Norm sitzt exakt dort.

> [!IMPORTANT]
> Deshalb wird **nicht nach Tilt sortiert**. Das ergäbe eine tautologische Liste
> von SGB-Paragraphen bei 100 % — sie sind per Konstruktion nur im Sozialrecht
> zitiert. Sortiert wird nach **Themenmasse**, und nur über Grundrechtsnormen.

Ergebnis, juristisch plausibel:

| Thema | stärkster Träger | Themenmasse | Anteil an der Norm |
|---|---|---:|---:|
| Sozialrecht | `GG_Art_3` | 0,02176 | 30,59 % |
| Sozialrecht | `GG_Art_20` | 0,01371 | 29,20 % |
| Datenschutz | `GG_Art_1` | 0,01398 | 33,06 % |
| Datenschutz | `GG_Art_2` | 0,01081 | 18,43 % |

Sozialrecht wird von Art. 3 GG getragen (Gleichheit), Datenschutz von Art. 1 GG
(Menschenwürde). Das ist die erwartete Dogmatik, nicht ein Zufall der Zählung.

Zwei Befunde, die Masse und Anteil auseinanderhalten:

* `GG_Art_10` steht nach Themenmasse nur an **sechster** Stelle im Datenschutz
  (0,00660), trägt aber **74,93 %** seiner eigenen Autorität in
  Datenschutzentscheidungen. Er ist damit kein Massenträger, sondern der
  spezialisierte: wenige, aber schwere Entscheidungen (Fernmeldegeheimnis).
* `GG_Art_3` ist umgekehrt breit: 30,59 % seiner Autorität im Sozialrecht, aber
  das sind viele Entscheidungen — Tilt nur 5,0×.

### Grenzen

* Der Tilt misst **Zitationsgemeinschaft**, nicht dogmatische Zugehörigkeit.
* `topic_min_documents = 3` schützt davor, eine einzelne Entscheidung als Profil
  zu lesen; es schützt nicht davor, dass drei Entscheidungen zufällig gleich
  liegen.
* Die Doppelknoten verzerren jede normbezogene Autorität um bis zu 6,59 %.

### Verworfen: Normpaare innerhalb eines Themas

Naheliegend war, dieselbe Konfliktlogik des Radars auf die beiden Rechtsgebiete
anzuwenden: welche zwei Normen tragen beide Gewicht in Sozial- bzw.
Datenschutzentscheidungen, ohne je gemeinsam getragen zu werden? Der Versuch
wurde durchgeführt und **verworfen**, weil er juristisch bedeutungslos ist:

* Die Kandidatenliste füllt sich mit Normen, die nur zahlenmäßig im Thema
  auftauchen, aber dogmatisch nichts damit zu tun haben — `GG_Art_72`
  (Gesetzgebungskompetenz) und `GG_Art_106` (Finanzausgleich) im Sozialrecht,
  `GG_Art_79` (Verfassungsänderung) im Datenschutz.
* Ein `shared = 0` zwischen solchen Normen ist **erwartbar**, nicht auffällig.
  Zwei unabhängige Normen teilen selten eine Entscheidung; das ist keine
  unausgetragene Kollision, sondern Statistik.

Der Radar kann diese Prüfung leisten, weil er über `MATTER_FIELDS` verfügt: eine
kuratierte Zuordnung, welche Normen dogmatisch zusammengehören. Für Sozial- und
Datenschutzrecht gibt es keine vergleichbare kuratierte Feldstruktur, und eine
ad-hoc erfundene wäre schlechter als keine. Die Themenanalyse bleibt daher bei
Masse und Anteil und behauptet keine Kollisionen.

---

## 10. Korpus-Vervollständigung und Normidentität

Zwei Fragen wurden getrennt behandelt: *Fehlt Volltext?* und *Heißt die Norm im
Korpus anders als im Zitat?* Die erste ist Beschaffung, die zweite ein
Identitätsfehler — und ein Identitätsfehler sieht aus wie eine Lücke.

### Abdeckungsregister statt Schätzung

[build_norm_coverage_ledger.py](file:///run/media/julian/ML6/code-as-law/corpus/build_norm_coverage_ledger.py)
löst jede der 2.584 zitierten Norm-IDs gegen den Volltextbestand auf, in drei
Stufen: exakt, kanonisch, Alias.

| Kennzahl | Wert |
|---|---:|
| Zitatstellen gesamt | 39.691 |
| Zitatstellen ohne Volltext | 1.037 |
| **Anteil ohne Volltext** | **2,61 %** |
| zitierte Normen | 2.584 |
| exakt oder kanonisch aufgelöst | 2.059 |
| über Alias aufgelöst | 146 |
| fehlend | 379 (14,7 % der Normen) |

Die erste Messung ergab 43,5 % — ein Messfehler, kein Korpusbefund:
`glob('corpus/*_json/*.json')` matcht `corpus/json/` **nicht**, das Grundgesetz
fehlte also im Nenner. Nach Korrektur: 35,9 % der Normen, 11,1 % der Zitatstellen.
Die verbleibende Differenz zu 2,62 % ist der Alias-Effekt.

> [!IMPORTANT]
> `missing` heißt **kein Volltext im Haus**, nicht *Norm existiert nicht*. Das
> Register ist eine Korpusaussage. Es trifft keine Aussage über die Rechtslage.

### Vier behobene Identitätsfehler

Alle vier erzeugten entweder falsche IDs oder falsche Zuordnungen — nicht bloß
unschöne Namen:

1. **Whitespace in IDs.** Die Quelle bricht Zeilen mitten in der Normangabe:
   `SGB\nVI_Sec_63`. 60 Normen waren dadurch als eigene Knoten indexiert und
   wurden nie mit ihrem Volltext verbunden. `canonical_norm_id()` normalisiert
   Zeilenumbrüche und kollabiert Mehrfach-Leerzeichen.
2. **`GG_Sec_103` statt `GG_Art_103`.** Das Grundgesetz kennt keine Paragraphen.
   Der Parser las `§ 103 GG` (gemeint: Art. 103) und erzeugte eine zweite,
   konkurrierende ID für dieselbe Norm — Doppelzählung von 15 Normen.
   `_PARAGRAPH_FAMILIES_WITHOUT_SECTIONS = {"GG","GRCH","EMRK"}` erzwingt `Art`.
3. **Präfix-Verwechslung.** Ohne Wortgrenze wurde `§ 9 Abs. 4 GGBefG` zu
   `GG_Art_9` — 17 von 18 Treffern waren falsch. `(?!\w)` behebt das.
4. **Unmögliche Artikel.** `§ 349 Abs. 2 GG`, `§ 253 Abs. 4 GG`, `Art. 147 GG`
   stehen so in der Quelle (gemeint: StPO, SGG). `_MAX_ARTICLE = {"GG": 146}`
   verwirft sie, statt sie zu indizieren. Eine Obergrenze allein genügt aber
   nicht: `§ 93c Abs. 2 GG` (gemeint: BVerfGG) liegt mit 93 unter 146 und wurde
   als `GG_Art_93c` indiziert — ein Artikel, den das Grundgesetz nie hatte. Die
   Prüfung vergleicht deshalb gegen den **echten** Artikelbestand aus
   `corpus/json/gg.json` (`_known_article_numbers()`).

   Genau hier lag ein Fehler in der ersten Fassung dieses Fixes: die Prüfung
   gegen den *heute* geltenden Bestand warf auch `74a`, `75`, `90a`, `106d`,
   `106e`, `125d` weg. Diese Artikel sind **aufgehoben, nicht erfunden** — eine
   Entscheidung von 1995 zitiert Art. 74a GG zu Recht. `_REPEALED_ARTICLES`
   führt sie deshalb als zulässig; nur ein nie existierender Artikel fällt raus.
   Wirkung: 2.585 → 2.584 Normen, Verlust genau `GG_Art_93c`.

Ergebnis: **2.657 → 2.584 Normen**, 0 defekte IDs, 0 unmögliche GG-Artikel.

### Sechs fehlende GG-Artikel sind kein Korpusfehler

`Art. 74a`, `75`, `90a`, `106d`, `106e`, `125d` fehlen, weil sie **nicht mehr
gelten** (Föderalismusreform I, BGBl. I S. 2034, in Kraft 1.9.2006). Beleg ist
zweistufig, nicht angenommen:

* Das amtliche BMJ-XML enthält für `Art 74a und 75` einen eigenen Normknoten mit
  dem Titel `(weggefallen)`. Für `90a/106d/106e/125d` fehlt jeder Eintrag — das
  XML führt aufgehobene Artikel ohne Nachfolgeregelung nicht als Leerform.
* Die amtliche Einzel-URL liefert für alle sechs `HTTP 404`, während die
  Kontrollprobe `art_143a.html` `HTTP 200` ergibt. Die URL-Konvention ist also
  intakt, die Artikel existieren nicht.

Das amtliche XML führt **202 Normknoten**, die sich zu **203 Artikelnummern**
auflösen (`(XXXX) Art 74a und 75` bündelt zwei Nummern in einem Knoten). Vier
Knoten tragen den Titel `(weggefallen)`: `Art 49`, `Art 59a`, `Art 74a/75`,
`Art 142a`. Der Korpus hält **201 Artikel**: die drei einzeln aufgehobenen
bleiben als leere Norm mit Titel `(weggefallen)` indexiert, `74a`/`75` entfallen
bewusst — ihr Knoten ist mit `(XXXX)` präfixt und wird vom Parser verworfen, weil
er keinen Text hat und keine Zitierung auflösen könnte. 57 Knoten tragen einen
Buchstabensuffix; die höchste Nummer ist 146.

### `BGB` ist ein Alias, kein Duplikat

Der Korpus enthält `BGB_FAM` (Buch 4, §§ 1297–1888, 491 Normen), Fobbe zitiert
`BGB`. Ein volles BGB einzulesen hätte 2.024 zusätzliche Paragraphen dupliziert
und die Familienrechts-Tests gebrochen. Stattdessen: `ALIASES = {"BGB": "BGB_FAM"}`,
Richtung **zitiert → gespeichert**, und die Auflösung verlangt, dass der
Zahlenteil exakt passt. `§ 823 BGB` bleibt damit korrekt offen — Schuldrecht
liegt außerhalb Buch 4. Ein Test hält beides fest.

### 844 Paragraphen nachgezogen — in eigenem Manifest

StPO (680), RVG (79) und GKG (85) wurden zitiert, waren aber nicht im Korpus.
Sie liegen in `supplemental_json/` mit eigenem `supplemental_manifest.json`,
weil eine Erweiterung von `de_social_privacy_manifest.json` alle 16 bestehenden
Instrumente neu datiert hätte — ohne inhaltlichen Grund.

Der Loader verifiziert sie:
`verify_supplemental_integrity()`, `load_supplemental_instrument()` und die
Aufnahme in `verify_all_statutory_integrity()` und `build_full_legal_context()`.
Ohne das wären 844 Paragraphen ungeprüft im Gesamtkontext. Gesamtkontext jetzt:
**53 Instrumente / 8.971 Normen**. Die 844 IDs kollidieren mit keiner der 8.127
bestehenden Artikel — geprüft, nicht angenommen.

### Sprachfeld korrigiert statt Sprache beschafft

Die neun erweiterten UN-Instrumente liegen nur englisch vor
(`lawchat-oss/open-treaties`), wurden aber unter `text_de` geführt — der Feldname
log über den Inhalt und schlug bis in die DSL-Exporte durch. Jetzt `text_en` plus
`language: "en"` pro Artikel. Deutsche Fassungen wurden versucht und verworfen:
`bprpakt`/`brk_2008` bei BMJ liefern 404, das UN-PDF `ar61106-dbgbl.pdf`
antwortet mit 301/403/HTML statt PDF. Nicht beschaffbar heißt nicht: nicht
dokumentiert.

### Doppelfundstellen zählen einmal

Vier amtliche Fundstellen tragen im Normindex zwei Dokumente
(`BVerfGE 104,42`, `104,357`, `106,253`, `106,359`). Die Norm-Autorität addierte
beide — 0,025 % doppelte Masse. Jetzt wird pro Fundstelle einmal gewichtet
(`weighted_labels` = 964 von 968), das zweite Dokument bleibt indexiert, trägt
aber kein PageRank-Gewicht. Die 968 Dokumente sind also **964 Fundstellen**.

> [!WARNING]
> `authority_mass` summiert zu **1,2877**, nicht 1,0. Das bleibt richtig: eine
> Entscheidung trägt mehrere Normen, die Anteile überlappen. Nur die Summe über
> die Entscheidungen ist eine Verteilung.
## 11. Staatsgewalten als ausführbare Regeln

Die frühere Fassung hatte Legislative, Exekutive und Kontrolle nur als Volltext
im Korpus — 0 ausführbare Regel pro Säule. Heute sind es **45 Module mit
282 Stufen**, aus einem deklarativen Schema generiert.

### Die Messlatte: alle 201 GG-Artikel, nicht eine Auswahl

Eine Zahl wie „22 Stufen" sagt nichts über Vollständigkeit, solange die
Bezugsmenge fehlt. Deshalb misst [governance_coverage.py](file:///run/media/julian/ML6/code-as-law/corpus/governance_coverage.py)
**jeden** Artikel des Grundgesetzes in drei Klassen:

| Klasse | Bedeutung | Artikel |
|---|---|---:|
| `STUFE` | trägt eine Voraussetzung, entscheidet über Abbruch | 152 |
| `ANKER` | referenziert, prüft aber nichts | 1 |
| `NUR_TEXT` | nur im Volltextkorpus | 48 |

**152 von 201 Artikeln** tragen eine
prüfbare Stufe (75.6 %). Die 48
Artikel ohne Regel sind **vollständig begründet** — nicht vergessen:

| Abschnitt | Art. | `STUFE` | `ANKER` | `NUR_TEXT` |
|---|---:|---:|---:|---:|
| I. Die Grundrechte | 22 | 22 | 0 | 0 |
| II. Der Bund und die Länder | 19 | 18 | 1 | 0 |
| III. Der Bundestag | 16 | 15 | 0 | 1 |
| IV. Der Bundesrat | 4 | 4 | 0 | 0 |
| IV a. Gemeinsamer Ausschuß | 1 | 1 | 0 | 0 |
| V. Der Bundespräsident | 9 | 8 | 0 | 1 |
| VI. Die Bundesregierung | 9 | 9 | 0 | 0 |
| VII. Die Gesetzgebung des Bundes | 13 | 13 | 0 | 0 |
| VIII. Die Ausführung der Bundesgesetze und die Bundesverwaltung | 15 | 15 | 0 | 0 |
| VIIIa. Gemeinschaftsaufgaben, Verwaltungszusammenarbeit | 5 | 5 | 0 | 0 |
| IX. Die Rechtsprechung | 13 | 13 | 0 | 0 |
| X. Das Finanzwesen | 18 | 18 | 0 | 0 |
| X a. Verteidigungsfall | 11 | 11 | 0 | 0 |
| XI. Übergangs- und Schlußbestimmungen | 46 | 0 | 0 | 46 |

Die 46 Artikel der Übergangs- und Schlussbestimmungen (Art. 116–146) sowie die
zwei aufgehobenen (Art. 49, 59a) stehen mit Einzelbegründung in
[coverage_exclusions.json](file:///run/media/julian/ML6/code-as-law/corpus/coverage_exclusions.json).
Ein Test verhindert, dass eine Lücke ohne Begründung bleibt
(`unexplained_text_only == []`).

> [!NOTE]
> Art. 20 GG bleibt bewusst `ANKER`. Ein Prüfpfad „ist der Staat demokratisch?"
> wäre keine Voraussetzungsprüfung, sondern eine Staatsformdiagnose. Art. 92 GG
> dagegen ist Stufe geworden: „Die rechtsprechende Gewalt liegt bei Richtern,
> nicht bei einer Behörde" ist eine prüfbare Voraussetzung.

### Was die Stufen leisten — und was nicht

Die 282 Stufen prüfen **Voraussetzungen**: Kompetenz, Verfahren, Form,
Zuständigkeit, Begründung. Sie prüfen **nicht**, ob das Ergebnis materiell
verfassungsgemäß ist. Ein Verwaltungsakt, der alle Stufen passiert, ist
*verfahrensfehlerfrei* — nicht *rechtmäßig*.

Das ist keine Bescheidenheit, sondern die Grenze der Formalisierbarkeit: eine
Abwägung ist keine Wenn-Dann-Kette. Wer sie als eine schreibt, kodiert eine
Auslegung als Regel und nennt das Ergebnis „Recht".

### Der Gutachtenstil macht die Herleitung lesbar

[lex_gutachten.py](file:///run/media/julian/ML6/code-as-law/lex_gutachten.py)
führt die Pipeline **schrittweise** aus (erst `pipeline[:1]`, dann `[:2]` …) und
schreibt daraus ein deutsches Gutachten: Obersatz mit Normzitat, Subsumtion,
Ergebnis, und die Benennung der fehlenden Voraussetzung beim Abbruch.

```
python3 -m examples.gutachten corpus/lex/generated/verwaltungsakt.p2law \
    --nachweis begruendet_mit_erwaegungen=false
```

Drei Fehler, die dabei gefunden und behoben wurden — alle drei waren Aussagen
über etwas, das nie geprüft wurde:

1. Der **Obersatz** druckte den Fehlertext: „Vorausgesetzt ist: Art. 1 Abs. 1 GG
   verletzt". Der Fehlertext beschreibt den Mangel, nicht die Voraussetzung.
2. **Ungeprüfte Stufen** wurden nach dem Abbruch als „trägt nicht" mit eigenem
   Ergebnis gedruckt. Sie sind jetzt als *offen* ausgewiesen.
3. **Pipeline-Schritt und DSL-Stufe** hießen beide „Stufe": im Text stand
   „Abbruch bei Stufe 2 (Stufe 0: …)". Jetzt: Schritt vs. Stufe.

Die Stufenbezeichnungen der Verhältnismäßigkeitsleiter (`STAGE_NAMES_DE`) gelten
nur für die vier Konstrukte, die diese Leiter tatsächlich abbilden. Ein
generiertes Modul, das § 39 VwVfG in Stufe 2 prüft, heißt nicht „Legitimer
Zweck" — das wäre eine falsche Aussage über seinen Inhalt.

### Literate-Form: Gesetzestext neben der Regel

Der Generator schreibt zu jedem Modul `law`-Anker: den Gesetzestext-Auszug neben
die Regel, wie Catala und CLEAN es tun. **232 Anker, 191 verschiedene Zitate** —
für jede der 191 Zielnormen genau eines.

Es sind Auszüge, und sie sind als solche gekennzeichnet (`[Auszug] …`). Art. 76
GG hat 1.877 Zeichen; ein Modul mit sechs Stufen käme auf über 10.000 Zeichen
Zitat. Ein Auszug, der sich als Volltext ausgibt, wäre eine Lüge — die
vollständige Fassung bleibt im Korpus und wird über die Norm-ID aufgelöst.
Englischsprachige Quellen (UN-Charta, ICCPR) tragen `[Auszug, engl.]`, damit ein
englisches Zitat nicht als deutscher Gesetzestext durchgeht.

> [!WARNING]
> **Die Ankerzahl war dreimal zu niedrig, aus demselben Grund.** `excerpt()` las
> jeweils nur einen Feldnamen für das Ganze: erst `text` (8.110 Normen unsichtbar),
> dann `text`/`text_de`/`text_en` (329 unsichtbar, `content_en` der
> open-treaties-Quelle), zuletzt fehlte `title_de` als letzter Ausweg für die
> EU-Vertrags-XHTML-Quelle (19 unsichtbar). 38 von 191 Zielnormen — DSGVO, EMRK,
> GRCh, AI Act, VwVfG, VwGO, § 31 BVerfGG — wurden **stillschweigend nicht
> zitiert**, und kein Test schlug an. Behoben, mit 19 Tests in
> [test_statute_excerpt.py](file:///run/media/julian/ML6/code-as-law/tests/test_statute_excerpt.py);
> Abdeckung jetzt **8.968 von 8.971** Normen (die drei Restlichen sind die
> aufgehobenen Art. 49, 59a, 142a GG).

### Verbalisierung: AST → Deutsch

[lex_describe.py](file:///run/media/julian/ML6/code-as-law/lex_describe.py) rendert
jedes Regelmodul als deutschen Fließtext — Stufen, Fakten, Fehlerböden und
Prioritäten, ohne eine Zeile Prosa von Hand. Die Fehlertexte liegen zentral in
[error_texts.json](file:///run/media/julian/ML6/code-as-law/corpus/lex/error_texts.json)
(24 Codes, `de`/`en`). Der modul-eigene Text in `⊥(CODE, "...")` hat Vorrang; die
Registry trägt den Fall ohne eigenen Text und die verbindliche Kurzdefinition.

### `default` / `exception` ist nativ — und war es die ganze Zeit

Die frühere Planung führte „natives `default`/`exception`" als offene Lücke.
Das war falsch: `default_scope` war in AST, Parser, `emit()` und Transpiler
vorhanden. Drei Fehler machten es unbrauchbar:

1. Der Parser überschrieb bei `exception "a" base "b"` das eigene `label` mit `b`.
2. Der Evaluator bildete `overridden` nur aus **aktiven** Branches, sodass eine
   Exception ihr `base` nur verdrängte, wenn das `base` ohnehin aktiv war — genau
   der Fall, in dem Catala die Exception gewinnen lässt.
3. Ein fehlender Fakt in einem Pfadausdruck löste `KeyError` aus statt `⊥`.

Behoben und in [test_default_scope_semantics.py](file:///run/media/julian/ML6/code-as-law/tests/test_default_scope_semantics.py)
mit 9 Tests festgehalten, inklusive Wildcard-Exception und Round-Trip.

### lex temporis: benannte Lücke statt Pseudo-Baseline

[statute_epochs.json](file:///run/media/julian/ML6/code-as-law/corpus/statute_epochs.json)
führt 6 Fassungsepochen (GG, CRPD, FAMFG, SGB VIII ×2, EU AI Act) für 5 der 53
Instrumente. Für die übrigen liefert `resolve_lex_temporis()` **`BASELINE_UNKNOWN`**
mit `covered: False` statt der früheren Behauptung „baseline-unrestricted". Ein
`builddate` im BMJ-XML ist das Abrufdatum, nicht das Inkrafttreten — daraus eine
Epoche abzuleiten wäre eine erfundene Tatsache. Die offenen Instrumente stehen
namentlich in `known_gaps`.


## 12. Kollisionsregeln: lex superior, lex specialis, lex posterior

`default_scope` loest **Prioritaeten** auf — eine Ausnahme verdraengt ihre
Grundregel, zwei unpriorisierte Zweige ergeben `BOTTOM(DEFAULT_CONFLICT)`. Das
ist Catala-Semantik und richtig, aber keine juristische Kollisionsregel: es sagt
nicht, *warum* eine Norm vorgeht.

[corpus/kollisionsregeln.py](file:///run/media/julian/ML6/code-as-law/corpus/kollisionsregeln.py)
macht die drei klassischen Regeln explizit. Reihenfolge und Begruendung:

1. **lex superior** zuerst. Die Rangordnung ist die staerkste Aussage und braucht
   keine Wertung des Tatbestands. Wer sie hinter die Spezialitaet stellt, laesst
   einfaches Recht Verfassungsrecht verdraengen.
2. **lex specialis** danach, nur bei gleichem Rang und nur mit **belegter
   Merkmals-Obermenge**. Eine hoehere Merkmalszahl allein ist kein
   Spezialitaetsverhaeltnis: Art. 5 Abs. 3 GG (3 Merkmale) ist nicht die engere
   Fassung von Art. 8 GG (2 Merkmale).
3. **lex posterior** zuletzt, nur bei gleichem Rang und nur mit belegtem
   Inkrafttreten auf beiden Seiten. Ein `builddate` ist kein Inkrafttreten.
4. Sonst **unentschieden** — mit den geprueften Regeln und dem Grund.

### Die Rangordnung und ihre Begruendung

Die Rangliste ist bewusst **flach** (Ordinalzahlen, keine Kardinäle): sie sagt,
was hoeher steht, nicht um wieviel. Eine Kardinalzahl waere eine Genauigkeit, die
das Recht nicht hergibt.

Ein Fehler in meiner ersten Fassung ist festgehalten: EMRK und UN-Pakte standen
auf 70 und damit **ueber** einfachem Bundesrecht. Das ist h.M. nicht —
Voelkervertraege gelten im Rang des Zustimmungsgesetzes (BVerfGE 111, 307 —
Goerguelue). Folge waere gewesen, dass `lex superior` der EMRK automatisch
Vorrang vor jedem Bundesgesetz gibt und damit eine Auslegungsfrage als Rangfrage
ausgibt. Jetzt: gleichrangig, also **unentschieden**.

### Ein zweiter Fehler: die erfundene Sonderstufe des BVerfGG

`FEDERAL_CONSTITUTIONAL_PROC` stand auf **75**, begruendet mit „einfaches
Bundesrecht mit Sonderstellung — ueber den uebrigen Bundesgesetzen\". Das ist
eine **erfundene Rangstufe**:

- Art. 94 Abs. 2 GG sagt: „Das Naehere bestimmt ein **Bundesgesetz**.\" Kein
  Rangvorsprung.
- § 31 BVerfGG verleiht den **Entscheidungen** Gesetzeskraft — nicht dem Gesetz
  einen hoeheren Rang.
- Die Sonderstellung des BVerfG ist **institutionell**, nicht hierarchisch.
- Der Korpus kennt in dieser Klasse genau **ein** Instrument: BVERFGG. Eine
  Rangklasse mit einem Mitglied ist keine Ordnung, sondern eine Behauptung.

Folge der 75: **57 `lex superior`-Entscheidungen**, in denen BVerfGG gegen die
EMRK (48) und gegen andere Bundesgesetze (9) gewann, obwohl beide gleichrangig
sind. Korrigiert auf **60**. Gemessen: `lex superior` faellt von 387 auf **330**,
offen steigt von 396 auf **448**. Festgehalten in
[tests/test_kollisionsregeln.py](file:///run/media/julian/ML6/code-as-law/tests/test_kollisionsregeln.py).

Das ist derselbe Fehlertyp wie die 105 Fehltreffer und wie die drei
Feldnamen-Fehler: eine Zahl, die plausibel klingt, wurde fuer eine Tatsache
gehalten.

### Der Lauf ueber den Korpus

[corpus/kollisionsbericht.py](file:///run/media/julian/ML6/code-as-law/corpus/kollisionsbericht.py)
zieht Normpaare aus dem Zitatapparat der Entscheidungen. Ein gemeinsames Zitat
ist **kein Beweis fuer eine Kollision** — es heisst nur, dass beide Normen im
selben Verfahren relevant waren. Der Bericht sagt das auch.

Gemessen: 58 Entscheidungen mit Zitaten, 366 Zitate, davon 90 nicht aufloesbar
und 29 nicht im Korpus. **794 belegte Paare**: 330 durch `lex superior`
entschieden, 11 durch `lex posterior`, **448 offen**. Alle 448 offenen haben
denselben Grund: gleicher Rang, Merkmale nicht benannt, kein belegtes
Inkrafttreten. Das ist die Datenlage, nicht ein Mangel der Pruefung.

Die 11 `lex posterior`-Entscheidungen waren **zunaechst falsch herum**. Der
Epochen-Lookup nahm die erste Epoche der Liste statt der juengsten; bei
SGB VIII ist das die Fassung von 1991 (gueltig bis 2021-06-09), waehrend der
Korpus die ab 2021-06-10 fuehrt. FamFG (2009) gewann damit gegen ein
ingesetztes SGB VIII von 1991. Die Zahl blieb 11, die Richtung kippte bei
allen 11 — jetzt gewinnt SGB VIII. Festgehalten in
[tests/test_epochen_lookup.py](file:///run/media/julian/ML6/code-as-law/tests/test_epochen_lookup.py).

Alle 11 Paare sind FamFG gegen SGB VIII. Die Aussage haengt damit an **einem**
Datum je Instrument, nicht an 11 unabhaengigen Messungen.

Zwei Kapitel arbeiten an genau diesen zwei Luecken weiter: **Kapitel 13**
(Fassungsstand, 28 statt 5 Instrumente) und **Kapitel 14** (Kollisionsmarker im
Gesetzestext). Das Ergebnis vorweg: die Zeitachse wird breiter belegt, aber
`lex posterior` bleibt bei 11 — der Fassungsstand ist kein Inkrafttreten. Und
`lex specialis` gewinnt 5 Entscheidungen aus **einer** Norm. Beides ist weniger,
als die Zahl der Luecken vermuten laesst.

### Was kein anderes Framework hat

Kein Open-Source-System implementiert die drei Regeln als fertigen
Konfliktaufloeser. LegalRuleML beschreibt `Override`/`Defeater` und liefert
**keine Engine**; die Spec sagt selbst, defeasible reasoning sei „sceptical" und
enthalte sich bei Konflikt. `sboghossian/nomos` implementiert zwei der drei
Regeln und zaehlt Spezialitaet ueber die Regelform — die eigene README nennt das
eine Schwaeche („Real lex specialis is about the domain of the rule, not its
shape"). Genau deshalb verlangt diese Umsetzung eine benannte Obermenge statt
einer Zahl.

---

## 13. Fassungsstand und Zeitachse

Die Zeitachse war der ehrliche Engpass aus Kapitel 12: `statute_epochs.json`
kennt **fuenf** Instrumente, `lex posterior` entscheidet deshalb nur 11 von 794
Paaren. Zwei Fragen sind zu trennen, und die Trennung ist der ganze Punkt:

| Frage | Antwortquelle | Was sie belegt |
|---|---|---|
| **Ab wann gilt** eine Norm? | Inkrafttretens-Klausel, Epochenliste | `valid_from` |
| **Bis wann reichen** die Aenderungen? | `standangabe` der BMJ-XML | Fassungsstand |

### `corpus/statute_versions.py` — Fassungsstand aus `standangabe`

Die amtlichen XML-ZIPs tragen ein Feld `standangabe` mit `standkommentar` und
`standdatum`. Daraus liest das Modul:

- `parse_standangabe(text)` → `{art, datum, fundstelle, aenderndes_organ}` und
  unterscheidet `neufassung` / `aenderung` / `sonstiges` / `unbekannt`.
- `Fassung.fassungsstand` = `max(neufassung, letzte_aenderung)`.

**Zwei verworfene Ableitungen, die plausibel aussehen und falsch sind:**

- `builddate` der XML als Geltungsdatum. Das ist das **Abrufdatum**, nicht das
  Inkrafttreten. Wer es einsetzt, erfindet eine Tatsache.
- `stammfassung` als Fassungsstand. Das ist der **Anfang** der Norm, nicht der
  Stand. § 1666 BGB in der Stammfassung von 1900 ist nicht die Fassung, die das
  BVerfG 2020 gelesen hat.

Ergebnis: **28 Instrumente** mit belegtem Fassungsstand **und** BGBl-Fundstelle
(vorher 5). Beispiele: GG 2025-03-22, BGBl. I Nr. 94; FamFG 2026-10-22,
BGBl. I Nr. 321; BGB 2002-01-02, BGBl. I Nr. 42; VwVfG 2003-01-23;
VwGO 1991-03-19.

### `corpus/fassungspruefung.py` — passt die Fassung zur Entscheidung?

Der Korpus fuehrt je Instrument **eine** Fassung, naemlich die aktuelle. Eine
Entscheidung zitierte die Fassung **ihres eigenen Datums**. Liegt der belegte
Fassungsstand danach, ist es nicht dieselbe Fassung.

Gemessen ueber 46 Entscheidungen: **51 geprueft**, davon **32 falsifiziert**
(Fassung juenger als die Entscheidung), 35 passen. Beispiele:

| Entscheidung | Datum | Instrument | Fassungsstand | Abstand |
|---|---|---|---|---:|
| 1 BvR 1388/15 | 2015-08-04 | GG | 2025-03-22 | 3518 Tage |
| XII ZB 251/16 | 2016-09-28 | FamFG | 2026-10-22 | 3676 Tage |
| B 12 KR 17/12 R | 2014-10-15 | SGB IX | 2026-07-24 | 4300 Tage |

**Was das ist:** eine Falsifikation der **Fassungsgleichheit**. Mehr nicht.
**Was das nicht ist:** eine Aussage darueber, *welche* Norm sich geaendert hat.
Der Fassungsstand gilt fuer das ganze Instrument. Eine Entscheidung von 2015
zitiert Art. 6 GG in einer Fassung, die 2025 anders lautet — ob Art. 6 GG selbst
betroffen war, sagt der Befund nicht.

> [!WARNING]
> **`inforce` ≠ `efficacy`.** Akoma Ntoso trennt „in Kraft\" von „anwendbar\":
> eine Norm kann in Kraft sein und trotzdem nicht anwendbar (Rueckwirkung,
> Uebergangsrecht, Aussetzung). Diese Umsetzung kennt nur den Fassungsstand und
> damit **keine** der beiden Zeitsemantiken im Akoma-Ntoso-Sinn. Das ist eine
> offene Luecke, nicht eine erreichte Stufe.

### Warum daraus kein `lex posterior` wird

Der Fassungsstand liefert **156 von 317** Paaren mit unterschiedlichem Stand auf
beiden Seiten. Das sieht nach einer grossen Zahl aus und ist trotzdem kein
`lex posterior`:

> Stand = „bis hierher sind Aenderungen eingearbeitet\", nicht „ab hier gilt\".
> Zwei Instrumente mit unterschiedlichem Stand haben keine belegte
> Reihenfolge ihres Inkrafttretens.

Waeren die 156 Paare entschieden worden, waere die Zahl gewachsen und der Befund
falsch. Deshalb bleibt es bei 11.

### Ein gefundener Fehler: die erste Epoche statt der juengsten

Der Lookup in [corpus/kollisionsbericht.py](file:///run/media/julian/ML6/code-as-law/corpus/kollisionsbericht.py)
lief so:

```python
for ep in epochs.get(prefix, []):
    valid_from = ep.get("valid_from")
    break          # nimmt die ERSTE Epoche
```

Der Korpus fuehrt je Instrument **eine** Fassung, und zwar die aktuelle. Bei
mehreren Epochen ist das die juengste. SGB VIII hat zwei:

| Epoche | valid_from | valid_until |
|---|---|---|
| SGB-VIII-Pre-KJSG | 1991-01-01 | 2021-06-09 |
| SGB-VIII-KJSG-2021 | 2021-06-10 | — |

Der `break` nahm **1991**. Folge: FamFG (2009) galt als juenger als SGB VIII
(1991) und gewann jedes `lex posterior`. Nach dem Fix (`_valid_from` =
`max(valid_from)`) gewinnt SGB VIII. **Die Zahl 11 blieb gleich, alle 11
Richtungen kippten.** Das ist der Grund, warum `_valid_from` gegen die echte
Epochendatei getestet wird und nicht nur gegen ein Konstrukt.

`valid_until` wird gelesen, aber **nicht** als Ausserkrafttreten des Instruments:
es beendet eine Epoche der Epochenliste.

---

## 14. Kollisionsmarker: was der Gesetzestext selbst sagt

`lex specialis` scheiterte in Kapitel 12 an derselben Stelle wie bei
`sboghossian/nomos`: die Spezialitaet wurde aus der **Regelform** gelesen. Das
Schema hat keine Merkmalsfelder — `stages` kennt nur `ask`, `bottom`,
`bottom_detail`, `evidence`, `name`, `norm`, `stage`. Aus Stufen abgeleitete
Spezialitaet ist eine Behauptung ueber die Form, nicht ueber den Gegenstand.

[corpus/kollisionsmarker.py](file:///run/media/julian/ML6/code-as-law/corpus/kollisionsmarker.py)
liest stattdessen den **Normtext**. Neun Marker, jeder mit einer Bedeutung:

| Marker | Normen | Richtung |
|---|---:|---|
| `gilt_nicht` | 622 | ausnahme |
| `unbeschadet` | 291 | vorbehalt |
| `im_uebrigen` | 273 | abgrenzung |
| `bleibt_unberuehrt` | 213 | vorbehalt |
| `vorbehaltlich` | 148 | vorbehalt |
| `soweit_nicht` | 139 | beschraenkung |
| `geht_vor` | 13 | — (siehe unten) |
| `nur_zulaessig_wenn` | **1** | **subsidiar** |
| `tritt_zurueck` | **0** | subsidiar |

**1.216 Normen** tragen mindestens einen Marker, **1.700 Funde** insgesamt. Aber
nur **eine** Norm traegt eine Richtungsaussage.

### Der Fehler, den der eigene Befund korrigiert hat

Die erste Fassung des `nur_zulaessig_wenn`-Markers matchte
`nur zulaessig … wenn` und lieferte **106** „subsidiaere\" Normen. 105 davon
waren keine:

- „Die Klage ist nur zulaessig, wenn …\" → **Verfahrensvoraussetzung**. Sie sagt
  nichts ueber eine andere Norm, sondern ueber die Zulaessigkeit des Antrags.
- „Die Beschwerde ist nur zulaessig, wenn sie innerhalb eines Monats eingelegt
  wird\" → Frist, keine Subsidiaritaet.

Materielle Subsidiaritaet nennt das **mildere Mittel ausdruecklich**. Deshalb
verlangt der Marker jetzt zusaetzlich `_MILDES_MITTEL` („nicht auf andere Weise\",
„nicht anders abgeholfen\", „milderes Mittel\", „anderweitig abgeholfen\" …) und
traegt das Feld `braucht_milderes_mittel`. Ergebnis: **106 → 1**.

Die eine Norm ist `BGB_FAM_Sec_1666a`:

> „(1) Massnahmen, mit denen eine Trennung des Kindes von der elterlichen Familie
> verbunden ist, sind nur zulaessig, wenn der Gefahr nicht auf andere Weise, auch
> nicht durch oeffentliche Hilfen, begegnet werden kann.\"

Das ist derselbe Fehlertyp wie die drei Feldnamen-Fehler aus Kapitel 11: **eine
Zahl wurde fuer die Sache gehalten.** 106 Treffer sehen nach einem Befund aus;
105 davon waren Rauschen.

### `geht_vor` traegt keine Richtung

13 Treffer, und fast keiner ist ein Normrangvergleich:

- „Die Verpflichtung des Vaters geht der Verpflichtung der Verwandten der Mutter
  vor.\" → **Unterhaltsrang**, nicht Normrang.
- „Die Taetigkeit als Richter des Bundesverfassungsgerichts geht der Taetigkeit
  als Hochschullehrer vor.\" → **Nebentaetigkeit**.
- „Zur Erreichung der Ziele des Artikels 170 geht die Union wie folgt vor.\" →
  **Verfahrensbeschreibung**, kein Vorrang.
- „Die Versicherung nach Satz 1 geht der Versicherung nach § 2 Absatz 1 Nummer 1
  und 9 vor.\" → **Versicherungsrang**.

Der Marker bleibt als **Indikator** erhalten — er zeigt eine Stelle, die man
lesen muss — aber `richtung=None`. Wer hier `vorrang` setzt, behauptet einen
Normrang, den der Satz nicht nennt.

### Der Gewinn und seine Grenze

Mit Markern verschiebt sich **nur** `lex specialis`:

| Regel | ohne Marker | mit Marker |
|---|---:|---:|
| lex superior | 330 | 330 |
| lex posterior | 11 | 11 |
| lex specialis | **0** | **5** |
| unentschieden | 448 | 443 |

Die Gegenprobe ist wichtig: ein Marker, der auch `lex superior` oder
`lex posterior` bewegt, misst nicht, was er messen soll. Alle **5**
Entscheidungen stammen aus **einer** Norm (`BGB_FAM_Sec_1666a`).

> [!IMPORTANT]
> Das ist der ehrliche Befund: aus dem Gesetzestext allein ist Spezialitaet
> **fast nie** belegbar. Ein Marker belegt, *dass* die Norm auf eine andere
> verweist — nicht, *auf welche*. „§ 1666a ist nur zulaessig, wenn …\" nennt
> keine Zielnorm. Wer ein Paar bildet, muss die Zielnorm benennen; das ist eine
> Leseleistung, keine Ableitung. Die Schwelle zu senken, um mehr Entscheidungen
> zu bekommen, waere genau der Fehler, den die 105 Fehltreffer schon einmal
> produziert haben.

### Was die 443 Unentschieden wirklich sind

Die Zahl 443 liest sich wie ein Pruefungsmangel. Sie ist keiner. Eine spaetere
Auswertung (`offene_diagnose`) teilt sie nach der **Art** des Hindernisses:

| Grund | Paare | Was daraus folgt |
|---|---:|---|
| gleiches Instrument | **324** | `lex posterior` blind: ein Datum je Instrument, nicht je Norm |
| ranggleich, Inkrafttreten fehlt | **124** | die schliessbare Luecke |
| ranggleich, Merkmale fehlen | 0 | tritt nur ohne Marker auf |
| Rang verschieden oder unbekannt | 0 | — |

Der wichtigste Punkt ist die erste Zeile. `statute_epochs.json` fuehrt **ein**
Datum je Instrument. Zwei Normen desselben Gesetzes bekommen damit dasselbe
`valid_from`, und „aelter/juenger" ist zwischen ihnen nicht bestimmbar. Das
heisst **nicht**, dass sie nicht kollidieren koennen — eine spaetere Aenderung
verdraengt eine fruehere, auch innerhalb eines Gesetzes. Es heisst, dass dieses
Modell es nicht sehen kann. Was fehlt, ist Fassungsgeschichte **je Norm**:
welche Aenderung hat welchen Paragrafen wann getroffen. Ein weiteres Datum je
Instrument hilft hier nicht.

> [!CAUTION]
> Ich habe diesen Befund zuerst falsch berichtet: „329 Paare sind keine
> Kollisionen." Das war zu stark. Richtig ist: sie sind mit dieser Datenlage
> nicht entscheidbar, obwohl sie es juristisch sein koennen. Der Unterschied
> zwischen „die Regel greift nicht" und „der Fall liegt ausserhalb der Regel"
> ist genau der Punkt — und ich hatte ihn verwechselt.

Die 124 Faelle der zweiten Zeile sind dagegen mit einem belegten
Inkrafttreten je Instrument schliessbar: 31x BGB/FamFG, 12x FamFG/ZPO,
3x BGB/ZPO, 3x BGB/SGB VIII. 54 der 59 Instrumente im Korpus fuehren
ueberhaupt kein Inkrafttretens-Datum.

Eine Zahl zur Groessenordnung nenne ich hier **nicht**. Ein Simulationslauf mit
gesetzten Daten (BGB 1900, ZPO 1879, EMRK 1953) hebt `lex posterior` deutlich
an — aber diese Daten waeren **geraten**, nicht belegt: das BGB ist seither
vielfach geaendert, und ein Inkrafttreten von 1900 sagt nichts ueber den
heutigen § 1666. Die Zahl waere eine Behauptung ueber Belegbarkeit, die ich
nicht habe. Was zaehlt, ist die Form der Luecke, nicht ihre Groesse: ein
belegtes Inkrafttreten je **Instrument** genuegt nicht, um innerhalb eines
Instruments zu entscheiden.

---

## 15. Was die Grenzfall-Tests gefunden haben

Dieses Kapitel haelt nicht fest, was funktioniert, sondern was **nicht**
funktionierte. Jeder Punkt ist ein gefundener Fehler, kein geplantes Feature.

### 15.1 Ein Nachweisname, den das Modul nicht kennt, verschwand stillschweigend

`python3 -m examples.gutachten <modul> --alle-wahr --nachweis wirksame_beschwerde=false`
gab aus: *„Alle geprueften Voraussetzungen liegen vor."* Das Modul fragt aber
`wirksame_beschwerde_offen` — der uebergebene Wert landete nirgends, weil
`evidence.update()` jeden Schluessel akzeptiert.

Das ist die gefaehrlichste Form eines Fehlers: eine Ausgabe, die richtig
aussieht. Die CLI warnt jetzt und nennt die **bekannten** Nachweise, damit der
Tippfehler ohne Blick in die Datei auffindbar ist. Festgehalten in
[tests/test_gutachten_cli.py](file:///run/media/julian/ML6/code-as-law/tests/test_gutachten_cli.py).

### 15.2 `set()` ohne `sorted()` machte den Hash-Seed zur Datenquelle

`filing_audit` schrieb bei gleichem Input andere Bytes:

```python
for appno in set(re.findall(r"\b\d{4,5}/\d{2}\b", text)):
    ...
    unverified.append({"raw": appno})
```

`verified` wurde sortiert, `unverified` nicht. Die Iterationsreihenfolge eines
`set` haengt vom `PYTHONHASHSEED` ab. Ein Bericht, dessen Reihenfolge vom Seed
abhaengt, ist keine Messung.

[tests/test_bericht_determinismus.py](file:///run/media/julian/ML6/code-as-law/tests/test_bericht_determinismus.py)
laeuft die Generatoren mit `PYTHONHASHSEED=1` und `99` und vergleicht die
Inhalts-Hashes. Zeitstempel werden ausgeblendet — die Frage ist, ob derselbe
Input denselben Inhalt ergibt, nicht ob der Lauf eine Uhr hatte.

### 15.3 Drei Berichte waren aelter als der Korpus, den sie beschreiben

| Bericht | behauptete | tatsaechlich |
|---|---|---|
| `filing_audit_report.json` | 17 Instrumente / 3.459 Normen | 53 / 8.971 |
| `precedent_gap_report.json` | 2.657 distinkte Normen | 2.584 |
| `scenario_explorer_report.html` | KPI „Normtexte" = 12 | 53 gehasht |

Die dritte Zeile ist die lehrreichste: die KPI zaehlte nur die **Legacy**-
Population und liess 5 Appellationsgrundlagen, 33 EU/UN-Instrumente und
3 Ergaenzungen weg. Der Bericht war nicht falsch gerechnet, sondern falsch
benannt — und die Zahl 12 sah aus wie eine Aussage ueber den ganzen Korpus.

Jetzt: 53, mit benannten Populationen (12 Kern + 5 Appellation + 33 EU/UN +
3 Ergaenzung). Die Summe geht auf.

### 15.4 Die 2.584 sind eine Korrektur, keine Verkleinerung

Dass `precedent_gap` von 2.657 auf 2.584 faellt, sieht nach Verlust aus. Es ist
das Gegenteil: der Index-Guard entfernt **73 Phantom-Artikel** wie `§ 93c GG`
— gemeint ist BVerfGG § 93c. Weniger Normen, weniger falsche.

### 15.5 Ein Bericht, der nie geschrieben wurde

`corpus/governance_coverage.py` hatte eine `render_markdown()`-Funktion — und
`main()` rief sie **nie** auf. `GOVERNANCE_COVERAGE.md` war damit von Hand
gepflegt. Folge: der Bericht konnte veralten, ohne dass es auffiel, und keine
seiner Zahlen war aus einem Lauf reproduzierbar.

Dasselbe Muster wie in 15.3: die Zahl sah aus wie eine Messung, war aber ein
gepflegter Text. Jetzt schreibt `main()` beides — JSON und Markdown — und zwei
Laeufe ergeben denselben Hash.

Beim Nachziehen fiel ein zweiter Punkt auf: **Art. 140 GG stand als
`uebergangsrecht` in den Ausschluessen**, obwohl der Artikel sagt, die
WRV-Bestimmungen seien *Bestandteil des Grundgesetzes*. Er gilt fort. Neue
Kategorie `fortgeltend` mit eigener Begruendung; ein `counts`-Block, der nicht
zu den Eintraegen passt, wird jetzt getestet.

### 15.6 Was die Grenzfall-Tests **nicht** gefunden haben

- **Gutachten-Abbruch:** Bei zwei gleichzeitig fehlenden Nachweisen bricht die
  Pruefung am **ersten** ab und nennt die nicht geprueften Stufen als *offen*,
  nicht als negativ. Das ist richtig und war schon vorher so.
- **Ewigkeitgarantie:** `--nachweis ewigkeitsgarantie_beachtet=false` endet bei
  Schritt 4 mit `EWIGKEITSGARANTIE_VERLETZT`; die Gegenprobe mit `true` traegt
  den vollen Pfad. Beide Richtungen geprueft.
- **Beispiel-Skripte:** alle 12 laufen mit Exit 0 (zwei brauchen Argumente;
  Exit 2 von `argparse` ist kein Fehler).
- **CLIs:** `lex_upsilon.py check`, `lex_transpiler.py`, `lex_describe.py`
  laufen fehlerfrei.

> [!NOTE]
> Die Grenze dieser Testreihe: sie prueft, ob die Werkzeuge tun, was sie
> sagen. Sie prueft **nicht**, ob die Regeln juristisch richtig sind. Ein
> Gutachten, das an der richtigen Stelle abbricht, kann trotzdem die falsche
> Stelle sein.

---

## 16. Belegnaehe: wie nah steht die Regel am Gesetzestext?

Die Anforderung „wie Catala/Lexpedite" hat zwei Teile, und nur einer war
erfuellt. Der **Generator** ist da: `corpus/norm_rule_schema.json` wird zu
`.p2law`, byte-identisch und deterministisch. Was fehlte, ist die Frage, ob die
Stufe den Text, den sie nennt, auch **belegt**.

### 16.1 Die Ankerluecke (behoben)

Acht Stufen nannten eine Norm, die das Modul nicht als `target_norms` fuehrte —
der Gesetzestext-Auszug fehlte damit im erzeugten Modul:

| Modul | Stufe | Norm |
|---|---|---|
| `bundesregierung` | `ministeranklage` | `GG_Art_61` |
| `verwaltungsverfahren` | `bestimmtheit_und_form` | `VWVFG_Sec_37` |
| `grundrechte_charta` | `anwendungsbereich` | `GRCH_Art_51` |
| `gerichtsverfassung` | `verfassungsgericht_organstreit` | `GG_Art_93` |
| `bundestag_verfahren` | `berichte_petitionen` | `GG_Art_45c` |
| `verwaltung_verkehr_finanz` | 3 Stufen | `GG_Art_28`, `GG_Art_87d`, `GG_Art_89` |

Alle acht waren **im Korpus vorhanden** — es fehlte nur der Verweis. Ergaenzt,
sechs Module neu erzeugt, alle acht Gutachten laufen. Das ist ein Datenfehler,
kein Strukturproblem.

### 16.2 Die Wortlautluecke (offen)

Die zweite Frage ist die schwierigere: steht der Stufensatz im Normtext?

`corpus/belegnaehe.py` misst zwei Werte je Stufe:

- **Belegnaehe** — Anteil der Inhaltswoerter des Stufensatzes, die im Text
  vorkommen.
- **tragender Satz** — gibt es *einen Satz* im Text, der die Voraussetzung
  ausspricht?

Gemessen ueber 282 Stufen, **gegen den Volltext aus dem Korpus**:

| Mass | Volltext | 190-Zeichen-Auszug |
|---|---:|---:|
| Ankerluecke | **0** | 0 |
| Normtext nicht im Korpus | **0** | 0 |
| Belegnaehe >= 0,5 | **116** (41,1 %) | 54 (19,1 %) |
| tragender Satz >= 0,5 | **91** (32,3 %) | 47 (16,7 %) |
| mittlere Belegnaehe | **0,374** | — |
| Belegnaehe >= 0,6 | **47** (16,7 %) | — |
| Belegnaehe >= 0,8 | **8** (2,8 %) | — |
| Belegnaehe >= 0,9 | **3** (1,1 %) | — |

Die zwei Spalten sind der Punkt. Eine fruehere Fassung dieses Kapitels nannte
16,7 % als Anteil der belegten Stufen; das war der Wert **gegen den Auszug**.
Die Module zitieren 190 Zeichen (`statute_excerpt.MAX_EXCERPT_CHARS`), und 44
Stufen tragen ihren Beleg jenseits dieser Grenze. Der Unterschied zwischen
16,7 % und 32,3 % ist kein Textbefund, sondern der Zuschnitt des Zitats — ein
Fehler dieser Messung, nicht des Korpus.

Beide Zahlen bleiben im Bericht ([BELEGNAEHE.md](file:///run/media/julian/ML6/code-as-law/BELEGNAEHE.md)),
weil nur eine zu nennen eine Schoenung waere: wer ein Modul liest, sieht den
Auszug, also muss auch der Auszugswert dastehen.

### 16.3 Drei Messfehler, die den Befund verzerrt haetten

Alle drei sind hier festgehalten, weil sie den Unterschied zwischen „das
Framework kann es nicht" und „meine Messung konnte es nicht" ausmachen.

**Flexion.** Ohne Stamm-Normalisierung (erste 6 Zeichen) fiel der Anteil von
18,4 % auf **6,4 %**. „eingebracht" steht nicht in „eingebrachten" — der
Vergleich mass die Endung, nicht das Wort.

**Satzfilter.** Eine Satztrennung, die Saetze unter 20 Zeichen verwarf, meldete
fuer Art. 31 GG („Bundesrecht bricht Landesrecht.") *kein Satz gefunden*. Der
Auszug hat genau einen Satz, und der ist kurz. Der Befund war ein Artefakt der
Filterung.

**Zuschnitt.** Die Messung lief gegen den gekuerzten Auszug statt gegen den
Volltext und verlor damit 44 von 91 belegten Stufen. Bezeichnend: der Zuschnitt
war eine Entscheidung **dieses Frameworks** fuer den Lesefluss der Module; sie
galt ploetzlich als Eigenschaft des Gesetzestextes.

### 16.4 Was 32,3 % bedeuten

Nicht, dass 68 % der Stufen falsch sind. Die Stufen sind **juristische
Zusammenfassungen**, keine Zitate:

> Stufe: „Ein initiativberechtigtes Organ hat den Entwurf eingebracht"
> Art. 76 Abs. 1 GG: „Gesetzesvorlagen werden beim Bundestage durch die
> Bundesregierung, aus der Mitte des Bundestages oder durch den Bundesrat
> eingebracht."

Die Paraphrase ist richtig. Sie teilt nur wenige Woerter mit dem Text, weil sie
abstrahiert. **Das ist die Grenze des Ansatzes, und sie ist nicht durch eine
niedrigere Schwelle zu beheben.** Die strengere Lesart macht sie sichtbar: bei
einer Schwelle von 0,8 sind nur 8 Stufen wortnah, bei 0,9 nur 3. Wer
Wortgleichheit sehen will, findet sie bei einer Handvoll Stufen — nicht bei
einem Drittel.

> [!IMPORTANT]
> Wer aus dem Gesetzestext ableiten will — Catala/Lexpedite-Niveau — muss den
> Stufensatz **aus dem Text gewinnen**. Das ist die Arbeit, die dieses Framework
> noch nicht leistet. Die 282 Stufen sind von Hand geschrieben und nachtraeglich
> gegen den Text geprueft; sie sind nicht aus ihm erzeugt. Ein Test haelt fest,
> dass der Anteil unter 60 % bleibt — steigt er, wurde entweder das Schema
> umgeschrieben oder die Messung zu grosszuegig. Ein zweiter Test haelt fest,
> dass die Auszugsmessung nie ueber der Volltextmessung liegt: der Auszug ist
> eine Teilmenge, also kann er nicht mehr belegen.

### 16.5 `epoch` ist nicht die Zeitmaschine

Die Module tragen `epoch 1`. Das ist ein **Stabilitaetsgefrierpunkt** des
Dialekts (`EPOCH_FREEZE_VIOLATION` bei Schreibzugriff auf `℧.lex`), keine
Geltungszeit. Die Zeitmaschine ist `resolve_lex_temporis()` und arbeitet auf
`statute_epochs.json` — fuenf Instrumente, siehe Kapitel 13. Zwei verschiedene
Dinge mit demselben Wort; wer sie verwechselt, haelt ein Stabilitätsmerkmal fuer
eine historische Fassung.

### 16.6 Die Geltungsanordnung steht oft im Text

Die Luecke bei der Zeitachse wurde als „Daten nicht vorhanden" berichtet. Das
war zu pauschal. `corpus/geltungsanordnungen.py` liest die Schlussvorschriften
und trennt drei Dinge, die vorher eine Zahl waren:

| Befund | Instrumente |
|---|---:|
| eindeutiges absolutes Datum | **3** (DSGVO, DSA, IFG) |
| mehrdeutig (gestaffelt oder Fremdbezug) | **2** (AI Act, EUV) |
| nur relative Anordnung („zwanzigster Tag nach Veroeffentlichung") | **20** |
| gar keine Anordnung im Korpus | **34** |

Drei Instrumente klingt nach wenig, und es ist wenig. Der Befund liegt
daneben:

**Der AI Act hat vier Geltungsdaten.** Art. 113: in Kraft am zwanzigsten Tag
nach Veroeffentlichung, anwendbar ab 2. August 2026, Kapitel I/II ab
2. Februar 2025, Kapitel VII ab 2. August 2025, Art. 6 Abs. 1 ab
2. August 2027. Wer ein `valid_from` setzt, waehlt eines davon und verschweigt
drei. Das ist keine Datenluecke, sondern eine **Modellgrenze**: `valid_from`
je Norm ist zu grob fuer gestaffelte Geltung.

**Der EUV nennt zwei Daten und meint keines davon als seines.** Art. 54 sagt
1993 (Maastricht), Art. 55 verweist auf das Inkrafttreten des Vertrags von
Lissabon. Ein Parser, der das erste Datum nimmt, liegt zweimal daneben.

Der Rest ist relativ: „tritt am zwanzigsten Tag nach der Veroeffentlichung in
Kraft". Das Veroeffentlichungsdatum steht im selben Text — die Rechnung waere
eine Ableitung, die dieses Modul nicht verantwortet. Der Unterschied zwischen
„steht nicht im Korpus" und „steht nicht als Ziffer im Korpus" ist der Punkt:
25 Instrumente haben eine Anordnung, drei haben eine, die man ohne Rechnung
uebernehmen kann. Siehe [GELTUNGSANORDNUNGEN.md](file:///run/media/julian/ML6/code-as-law/GELTUNGSANORDNUNGEN.md).

> [!NOTE]
> Die drei eindeutigen Daten sind **nicht** in `statute_epochs.json`
> uebernommen. Der Grund ist derselbe, aus dem ich sie erhebe: sie sind
> `efficacy`, nicht `inforce` — „gilt ab" ist nicht „in Kraft ab". Wer sie als
> `valid_from` eintraegt, vergleicht spaeter Aelteres gegen Juengeres mit einem
> Datum, das eine andere Frage beantwortet.

### 16.7 Das Gutachten nennt jetzt seine Fassung

Ein Fund beim Durchlaufen eines echten Falls: Das Gutachten schrieb
„Fassung `p2-stable/1.2`, Epoche 1" — das ist die Fassung des **Moduls**,
nicht des **Gesetzes**. Zwei verschiedene Dinge mit demselben Wort, derselbe
Fehlertyp wie `epoch` in 16.5.

Der Korpus fuehrt je Instrument nur die aktuelle Fassung. Wer eine
Entscheidung von 2022 nachprueft, prueft gegen den Text von 2025. Das ist
keine Nebensache, sondern entscheidet, ob die Pruefung die Pruefung ist, die
das Gericht gemacht hat.

`examples/gutachten.py --entscheidungsdatum` setzt deshalb einen Hinweis in den
Kopf, wenn der belegte Fassungsstand juenger ist:

```bash
python3 examples/gutachten.py corpus/lex/generated/gr_ehe_familie_schule.p2law \
    --alle-wahr --entscheidungsdatum 2022-11-15
```

> [!WARNING]
> **Geprueft wird gegen die aktuelle Fassung, nicht gegen die damals
> geltende.** GG: Fassungsstand 2025-03-22, Entscheidung 2022-11-15, Abstand
> 858 Tage. Welche Norm sich geaendert hat, sagt der Fassungsstand nicht; er
> gilt fuer das ganze Instrument.

Das ist derselbe Befund wie in [FASSUNGSPRUEFUNG.md](file:///run/media/julian/ML6/code-as-law/FASSUNGSPRUEFUNG.md)
(21 von 46 Entscheidungen), nur an der Stelle, an der er zaehlt: im
Gutachten selbst. Ohne `--entscheidungsdatum` entsteht kein Hinweis — ein
erfundener Fassungsstand waere schlimmer als ein fehlender.

---

## 17. Status: die Luecken an einer Stelle

Jede Messung hatte ihren eigenen Bericht. Wer wissen wollte, wo das Framework
steht, musste sechs Dateien lesen und die Zahlen gegeneinander halten.
[corpus/status.py](file:///run/media/julian/ML6/code-as-law/corpus/status.py)
fuehrt sie zusammen — und ordnet sie nach der **Schwere der Luecke**, nicht nach
der Bequemlichkeit. Ergebnis in [STATUS.md](file:///run/media/julian/ML6/code-as-law/STATUS.md).

Die vier offenen Punkte, in der Reihenfolge, in der sie weh tun:

**1. Die Stufen sind nicht aus dem Text gewonnen.** 91 von 282 Stufen haben
einen tragenden Satz im Normtext (32,3 %; gegen den 190-Zeichen-Auszug der
Module gemessen waeren es 16,7 %). Das ist der Unterschied zu
Catala/Lexpedite: dort wird der Regeltext aus dem Gesetz erzeugt; hier ist er
von Hand geschrieben und nachtraeglich geprueft. Die 32,3 % heissen nicht, dass
68 % falsch sind — die Stufen sind juristische Zusammenfassungen. Aber wer
ableiten will, muss den Satz aus dem Text gewinnen. Das leistet das Framework
noch nicht.

**2. Die Zeitachse ist breiter als tief.** 28 Fassungsstaende, aber 5
Inkrafttretens-Epochen. Der Fassungsstand sagt „bis hierher sind Aenderungen
eingearbeitet", nicht „ab hier gilt". `lex posterior` kann nicht breiter werden,
ohne dass jemand die Inkrafttretens-Daten erschliesst.

**3. 31 Instrumente ohne Fassungsstand.** EU- und UN-Recht plus EMRK. Sie
kommen nicht aus BMJ-XML, tragen also kein `standangabe`. Eine echte Luecke,
kein fehlender Verweis — mit dem vorhandenen Material nicht zu schliessen.

**4. `inforce` vs `efficacy`.** Akoma Ntoso trennt „in Kraft" von „anwendbar".
Diese Umsetzung kennt nur den Fassungsstand. Rueckwirkung, Uebergangsrecht und
Aussetzung sind nicht abbildbar.

### Ein Fehler beim Bauen des Status

Der erste Lauf gab „47 von 282 (19,1 %)" aus. 47/282 sind **16,7 %**. Ich hatte
den Anteil der Belegnaehe ueber den ganzen Auszug (19,1 %) dem Anteil der Stufen
mit tragendem Satz zugeordnet. Zwei verschiedene Groessen, ein Feld.

Ein zweiter Fehler derselben Bauart: die Messung lief gegen den gekuerzten
Auszug, obwohl der Korpus den Volltext fuehrt. 44 Stufen galten dadurch als
unbelegt, die es nicht waren. Auch das war eine Zahl, die fuer die Sache
gehalten wurde — nur diesmal von mir selbst erzeugt, durch eine
Darstellungsentscheidung (190 Zeichen), die als Eigenschaft des Textes
auftrat.

Das ist derselbe Fehlertyp wie die 105 Fehltreffer und die erfundene
BVerfGG-Stufe: **eine plausible Zahl wurde fuer die richtige gehalten.** Ein
Test haelt jetzt fest, dass `satz_anteil` aus `satz_verankert / stufen` folgt,
dass die beiden Anteile nicht derselbe Wert sind — und dass die Auszugsmessung
nie ueber der Volltextmessung liegt.

> [!NOTE]
> Der Statusbericht ist keine Erfolgsmeldung. Er nennt die behobenen Fehler,
> weil ein Bericht, der nur offene Punkte zeigt, die Arbeit unsichtbar macht —
> und er nennt die Grenze der Tests: sie pruefen, ob die Werkzeuge tun, was sie
> behaupten, nicht ob die Regeln juristisch richtig sind.
