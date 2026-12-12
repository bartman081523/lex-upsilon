# Generated from verified corpus: German Act on Equal Opportunities for Persons with Disabilities (BGG)
package lex_upsilon.corpus.bgg

import rego.v1

instrument_id := "BGG"
article_count := 31
registered_articles := ["BGG_Sec_1", "BGG_Sec_2", "BGG_Sec_3", "BGG_Sec_4", "BGG_Sec_5", "BGG_Sec_6", "BGG_Sec_7", "BGG_Sec_8", "BGG_Sec_9", "BGG_Sec_10", "BGG_Sec_11", "BGG_Sec_12", "BGG_Sec_12a", "BGG_Sec_12b", "BGG_Sec_12c", "BGG_Sec_12d", "BGG_Sec_12e", "BGG_Sec_12f", "BGG_Sec_12g", "BGG_Sec_12h", "BGG_Sec_12i", "BGG_Sec_12j", "BGG_Sec_12k", "BGG_Sec_12l", "BGG_Sec_13", "BGG_Sec_14", "BGG_Sec_15", "BGG_Sec_16", "BGG_Sec_17", "BGG_Sec_18", "BGG_Sec_19"]

default allow := false

allow if {
  input.lex.dignity_inviolable == true
  input.evidence.non_discrimination_invariant == true
  not missing_safeguard
}

missing_safeguard if {
  input.evidence.state_or_system_is_party == true
  input.evidence.claim_grade == "E"
}

deny contains msg if {
  not input.lex.dignity_inviolable
  msg := "BGG: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "BGG: Discrimination invariant violated"
}
