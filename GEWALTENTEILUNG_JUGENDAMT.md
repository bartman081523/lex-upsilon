# Gewaltenteilung in Deutschland, Doppelrolle des Jugendamts & Autopoiesis-Analyse

Verankert in den SHA-256-verifizierten Originaltexten ([manifest.json](file:///run/media/julian/ML6/code-as-law/corpus/manifest.json), [statutory_manifest.json](file:///run/media/julian/ML6/code-as-law/corpus/statutory_manifest.json)) und ausführbar modelliert in [gewaltenteilung_jugendamt.p2law](file:///run/media/julian/ML6/code-as-law/corpus/lex/gewaltenteilung_jugendamt.p2law) sowie [gewaltenteilung_jugendamt_audit.py](file:///run/media/julian/ML6/code-as-law/examples/gewaltenteilung_jugendamt_audit.py).

---

## 1. Verfassungsrechtliche & gesetzliche Architektur

1. **Gewaltenteilung (Art. 20 Abs. 2 S. 2, Art. 92, 97, 19 Abs. 4 GG):**
   - **Jugendamt = Exekutive:** Organisiert als zweigliedrige Kommunalbehörde aus Jugendhilfeausschuss und Verwaltung des Jugendamts (**§ 70 SGB VIII**).
   - **Familiengericht = Judikative:** Unabhängige rechtsprechende Gewalt (**Art. 92, 97 GG**). Nur das Familiengericht darf Eingriffe in das Elternrecht (**Art. 6 Abs. 2, 3 GG**) nach **§§ 1666, 1666a BGB** anordnen; dazu verpflichtet **§ 26 FamFG** zur eigenständigen **Amtsermittlung**.

2. **Die strukturelle Doppel- und Dreifachrolle des Jugendamts:**
   - **Leistungs- & Vertrauensmandat (`§§ 16–41 SGB VIII`):** Beratung, Unterstützung und Hilfe zur Erziehung auf Kooperations- und Vertrauensbasis.
   - **Schutz- & Eil-Eingriffsmandat (`§§ 8a, 42 SGB VIII`):** Risikoabschätzung bei gewichtigen Anhaltspunkten und vorläufige **Inobhutnahme** bei dringender Gefahr (§ 42 Abs. 1 Nr. 2 SGB VIII), jedoch streng zeitlich begrenzt unter **unverzüglichem Richtervorbehalt** bei Widerspruch der Sorgeberechtigten (§ 42 Abs. 3 S. 2 Nr. 2 SGB VIII).
   - **Verfahrensmitwirkung & Beteiligtenstellung (`§ 50 SGB VIII`, `§ 162 FamFG`):** Das Jugendamt unterstützt und informiert das Familiengericht, wird angehört (§ 162 Abs. 1 FamFG), ist in §§ 1666/1666a-Verfahren zwingend **Verfahrensbeteiligter** (§ 162 Abs. 2 FamFG) und besitzt ein eigenes **Beschwerderecht** (§ 162 Abs. 3 S. 2 FamFG). Zugleich wird es häufig nach Beschluss als vollziehende oder begleitende Stelle tätig.

---

## 2. Entstehung autopoietischer Systeme (Luhmann/Teubner-Modellierung & `LEX-℧`)

Nach der systemtheoretischen Rechtssoziologie (Maturana & Varela, 1980; Luhmann, *Das Recht der Gesellschaft*, 1993; Teubner, *Recht als autopoietisches System*, 1989) entsteht **Autopoiesis (operative Schließung)** dort, wo die Outputs eines institutionellen Subsystems fortlaufend wieder als eigene Entscheidungsprämissen eingespeist werden, sodass externe Irritationen (Gegenbeweise, Rechtsmittel, empirische Falsifikation) das System nicht mehr korrigieren, sondern nur noch intern umgedeutet werden.

Die Multi-DSL- und `LEX-℧`-Simulation ([gewaltenteilung_jugendamt_audit.py](file:///run/media/julian/ML6/code-as-law/examples/gewaltenteilung_jugendamt_audit.py)) unterscheidet drei empirisch testbare Regime:

| Regime | Rechtlich-institutionelle Bedingungen | Autopoiesis-Score (`[0,1]`) | Ergebnis im `LEX-℧` + DSL-Verbund |
|---|---|---:|---|
| **A. Offene Gewaltenteilung** | Interne Rollen-Trennung (Catala), unverzüglicher Richtervorbehalt (Blawx), echte § 26 FamFG-Amtsermittlung & unabhängiger Gutachter (Rego), `λ` offengelegt (`\|We⟩`), `Steelman` (§ 1666a BGB) | **`0.0300`** (`OPEN_SEPARATION_CONTRACTIVE`, Bias-Persistenz `0.0`) | `OK` (`wick_converged=True`, `heterological_pass=True`, `UPHOLD_PARENTAL_CARE_AND_SUPPORT_SGB8`) |
| **B. Rollenkonflikt & § 42-Verzögerung** | Beratungs- & Eingriffsrolle ungetrennt (Catala `true`), § 42-Fortdauer trotz Widerspruch ohne Gerichtsanrufung (Blawx `rechtswidrige_fortdauer`), fehlende § 26-Amtsermittlung (Rego Deny) | **`0.3278`** (`ROLE_CONFLICT_COUPLED_DRIFT`, Persistenz `0.3319`) | `BLOCKED`: `BOTTOM(UNMITIGATED_FALLACY_GATE: Unabhängige Amtsermittlung (§ 26 FamFG) fehlt)` |
| **C. Autopoietische Schließung** | Exekutive Akten-Zirkularität (`circular_citation_ratio = 0.95`), Sachverständigen-Präformierung (Art. 97 GG verletzt), **Rechtsschutz/Widerspruch wird als „mangelnde Einsicht/Bindungstoleranz“ umgedeutet** (Art. 19 Abs. 4 GG verletzt), `90` Tage ohne Prüfung (`temporal_lock_in=True`), `Γ = 5`, `Grade::E` | **`0.9822`** (`AUTOPOIETIC_CLOSURE_DETECTED`, Persistenz `0.993`) | `BLOCKED`: Alle 3 Rego-Denies + Catala-Konflikt + Blawx-Defeat + `BOTTOM(UNMITIGATED_FALLACY_GATE: Zirkulärer Fehlschluss ...)` |

### Zentrale Erkenntnis aus den Falsifikationstests

1. **Autopoiesis ist kein metaphysisches Konstrukt, sondern strukturell messbar:** Sobald Widerspruch/Rechtsschutz (`Art. 19 Abs. 4 GG`) systemintern als Bestätigung der Ausgangsthese umgerechnet wird, verliert exogene Prüfung (`w_ext`) ihre kontraktive Wirkung — der Systemzustand verriegelt sich bei `0.993` nahe an der Ausgangsbehauptung `1.0`.
2. **Doppelrolle ohne `|We⟩`-Offenlegung erzeugt Verdeckungsrisiko:** Selbst wenn harte Gate-Grenzen (`Γ < 4`, `Grade::C`) noch nicht überschritten sind (`Case D` in [test_gewaltenteilung_jugendamt.py](file:///run/media/julian/ML6/code-as-law/tests/test_gewaltenteilung_jugendamt.py)), decken `embedded_check` (`bias_disclosure=False`), `reflect` (`heterological_pass=False`) und `introspective_delta` (`post_hoc_warnings`) die immunisierte Selbstreferenz offen im Trace auf.
3. **Formale Begrenzung:** Die Analyse bildet normlogische und rückkopplungsdynamische Risikomuster ab; sie ersetzt keine einzelfallbezogene Beweisaufnahme vor realen Familiengerichten.
