# Generated from verified corpus: Convention on the Rights of Persons with Disabilities (CRPD)
package lex_upsilon.corpus.crpd

import rego.v1

instrument_id := "CRPD"
article_count := 50
registered_articles := ["CRPD_Art_1", "CRPD_Art_2", "CRPD_Art_3", "CRPD_Art_4", "CRPD_Art_5", "CRPD_Art_6", "CRPD_Art_7", "CRPD_Art_8", "CRPD_Art_9", "CRPD_Art_10", "CRPD_Art_11", "CRPD_Art_12", "CRPD_Art_13", "CRPD_Art_14", "CRPD_Art_15", "CRPD_Art_16", "CRPD_Art_17", "CRPD_Art_18", "CRPD_Art_19", "CRPD_Art_20", "CRPD_Art_21", "CRPD_Art_22", "CRPD_Art_23", "CRPD_Art_24", "CRPD_Art_25", "CRPD_Art_26", "CRPD_Art_27", "CRPD_Art_28", "CRPD_Art_29", "CRPD_Art_30", "CRPD_Art_31", "CRPD_Art_32", "CRPD_Art_33", "CRPD_Art_34", "CRPD_Art_35", "CRPD_Art_36", "CRPD_Art_37", "CRPD_Art_38", "CRPD_Art_39", "CRPD_Art_40", "CRPD_Art_41", "CRPD_Art_42", "CRPD_Art_43", "CRPD_Art_44", "CRPD_Art_45", "CRPD_Art_46", "CRPD_Art_47", "CRPD_Art_48", "CRPD_Art_49", "CRPD_Art_50"]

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
  msg := "CRPD: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "CRPD: Discrimination invariant violated"
}
