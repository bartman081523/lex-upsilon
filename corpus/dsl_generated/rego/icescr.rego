# Generated from verified corpus: International Covenant on Economic, Social and Cultural Rights (ICESCR)
package lex_upsilon.corpus.icescr

import rego.v1

instrument_id := "ICESCR"
article_count := 31
registered_articles := ["ICESCR_Art_1", "ICESCR_Art_2", "ICESCR_Art_3", "ICESCR_Art_4", "ICESCR_Art_5", "ICESCR_Art_6", "ICESCR_Art_7", "ICESCR_Art_8", "ICESCR_Art_9", "ICESCR_Art_10", "ICESCR_Art_11", "ICESCR_Art_12", "ICESCR_Art_13", "ICESCR_Art_14", "ICESCR_Art_15", "ICESCR_Art_16", "ICESCR_Art_17", "ICESCR_Art_18", "ICESCR_Art_19", "ICESCR_Art_20", "ICESCR_Art_21", "ICESCR_Art_22", "ICESCR_Art_23", "ICESCR_Art_24", "ICESCR_Art_25", "ICESCR_Art_26", "ICESCR_Art_27", "ICESCR_Art_28", "ICESCR_Art_29", "ICESCR_Art_30", "ICESCR_Art_31"]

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
  msg := "ICESCR: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "ICESCR: Discrimination invariant violated"
}
