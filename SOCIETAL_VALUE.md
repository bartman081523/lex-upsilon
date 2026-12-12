# Gesellschaftlicher Nutzen und Systemgrenzen des `LEX-℧` AI-Governance-Kits

Die ausführbaren Szenarien in [societal_governance_scenarios.py](file:///run/media/julian/ML6/code-as-law/examples/societal_governance_scenarios.py) (verifiziert durch `test_07_societal_benefit_ai_governance_scenarios` in [test_dsl_adapters_and_edge_cases.py](file:///run/media/julian/ML6/code-as-law/tests/test_dsl_adapters_and_edge_cases.py)) zeigen vier konkrete Mechanismen, mit denen das Kit messbaren Mehrwert gegenüber isolierten Einzelsprachen oder unstrukturierten LLM-Prompts erzielt — sowie klare Grenzen, was Formalisierung allein **nicht** leisten kann.

---

## 1. Vier belegte gesellschaftliche Nutzenmechanismen

1. **Verhinderung stiller Exklusion in Sozialleistungs- und Teilhabesystemen (`Scenario 1`)**
   - **Problem:** Klassische Tarif- oder Leistungsrechner (z. B. in Catala) werfen bei ungedeckten Sonderfällen (etwa fehlende angemessene Vorkehrungen nach **Art. 5, 12 UN-BRK** / **Art. 3 Abs. 3 S. 2 GG**) Fehler oder lehnen stillschweigend ab.
   - **Beitrag des Kits:** `evaluate_catala_default_logic` unterscheidet explizit zwischen priorisiertem Regel-Vorgriff, ungeklärtem Normkonflikt (`CATALA_DEFAULT_CONFLICT`) und Regelungslücke (`CATALA_NO_APPLICABLE_DEFAULT`), bevor `LEX-℧` über `Superpose<Verdict>` eine begründete Schutzauflage (`OBLIGE_RIGHTS_SAFEGUARD`) erzwingt.

2. **Durchsetzung von Aufsichtsschranken im Kindes- und Bildungsbereich (`Scenario 2`)**
   - **Problem:** Hochrisiko-KI-Systeme (z. B. automatisierte Bewertung/Prognose für Minderjährige) umgehen ohne maschinenprüfbare Stopps **EU AI Act Art. 14** sowie **Art. 3, 12 UN-KRK** / **Art. 6 GG**.
   - **Beitrag des Kits:** Echte Rego-Richtlinien (`euaiact_article14_human_oversight.rego`) werden deterministisch gegen Systemmetadaten ausgewertet; fehlende `override_mechanism`- oder `human_in_loop_threshold`-Nachweise blockieren die Freigabe sofort über `BOTTOM(UNMITIGATED_FALLACY_GATE)`.

3. **Nachvollziehbarkeit von Verwaltungsentscheidungen & Entlarvung von Post-hoc-Rationalisierung (`Scenario 3`)**
   - **Problem:** Behördliche oder privatwirtschaftliche KI-Entscheidungen präsentieren oft nachträglich geglättete Scheinbegründungen ohne Offenlegung von Eigeninteressen (Verstoß gegen **Art. 19 Abs. 4, 20 Abs. 3 GG** und **Art. 14 IPbpR**).
   - **Beitrag des Kits:** `embedded_check` erzwingt `|We⟩` + `bias_disclosure = true`, `reflect` prüft Falsifizierbarkeit und Beweislast gegen die eigenen Axiome (`heterological_check`), und `introspective_delta` weist manipulierte oder nachträglich verschobene Schwellen als `post_hoc_warnings` offen im Prüfpfad aus.

4. **Harte Schutzplanken für autonome Verwaltungs-Agenten (`Scenario 4`)**
   - **Problem:** Agentische Systeme mit Werkzeugzugriff könnten existenzsichernde Leistungen (z. B. nach **Art. 11, 12 IPwskR / ICESCR**) ohne menschenwürde-wahrende Kontrolle einschränken.
   - **Beitrag des Kits:** `forbid-overrides-permit` (Cedar) und anfechtbare Defeasible-Logik (`Lexpedite/blawx` s(CASP)) sichern unveräußerliche Mindeststandards vor operativen Einzelentscheidungen ab (`forbid` überschreibt jede Einzel-Erlaubnis).

---

## 2. Was das Kit ausdrücklich NICHT löst (Grenzen & Anti-Hype)

- **Keine Ersetzung richterlicher oder demokratischer Abwägung:** Offene Rechtsbegriffe (*„Menschenwürde“*, *„Kindeswohl“*, *„angemessene Vorkehrung“*) erfordern juristische Auslegung und gesellschaftliche Rechtsetzung; die DSL macht Wertungsspielräume explizit, beseitigt sie aber nicht.
- **Keine Garantie gegen verzerrte Eingabedaten (Garbage-in, Garbage-out):** Wenn vorgelagerte Messwerte (`metrics.fairness`, `claim_grade`) fehlerhaft erhoben werden, dokumentiert `LEX-℧` zwar Beweisgrad (`Grade::A..E`) und Falsifikationslücken (`ε`), ersetzt aber keine reale empirische Sozial- oder Technikprüfung.
- **Korpus-Status transparent:** Für GG und UN-Konventionen existieren in öffentlichen Git-Repos keine offiziellen Catala/Rego/Blawx-Originale; daher trennt das Repository strikt zwischen **31 externen Upstream-DSL-Referenzen** (`corpus/dsl_raw/`) und **42 deterministisch aus den verifizierten Gesetzestexten generierten DSL-Artefakten** (`corpus/dsl_generated/`).
