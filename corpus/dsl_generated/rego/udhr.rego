# Generated from verified corpus: Universal Declaration of Human Rights (UDHR)
package lex_upsilon.corpus.udhr

import rego.v1

instrument_id := "UDHR"
article_count := 30
registered_articles := ["UDHR_Art_1", "UDHR_Art_2", "UDHR_Art_3", "UDHR_Art_4", "UDHR_Art_5", "UDHR_Art_6", "UDHR_Art_7", "UDHR_Art_8", "UDHR_Art_9", "UDHR_Art_10", "UDHR_Art_11", "UDHR_Art_12", "UDHR_Art_13", "UDHR_Art_14", "UDHR_Art_15", "UDHR_Art_16", "UDHR_Art_17", "UDHR_Art_18", "UDHR_Art_19", "UDHR_Art_20", "UDHR_Art_21", "UDHR_Art_22", "UDHR_Art_23", "UDHR_Art_24", "UDHR_Art_25", "UDHR_Art_26", "UDHR_Art_27", "UDHR_Art_28", "UDHR_Art_29", "UDHR_Art_30"]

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
  msg := "UDHR: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "UDHR: Discrimination invariant violated"
}
