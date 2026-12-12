# Generated from verified corpus: International Covenant on Civil and Political Rights (ICCPR)
package lex_upsilon.corpus.iccpr

import rego.v1

instrument_id := "ICCPR"
article_count := 53
registered_articles := ["ICCPR_Art_1", "ICCPR_Art_2", "ICCPR_Art_3", "ICCPR_Art_4", "ICCPR_Art_5", "ICCPR_Art_6", "ICCPR_Art_7", "ICCPR_Art_8", "ICCPR_Art_9", "ICCPR_Art_10", "ICCPR_Art_11", "ICCPR_Art_12", "ICCPR_Art_13", "ICCPR_Art_14", "ICCPR_Art_15", "ICCPR_Art_16", "ICCPR_Art_17", "ICCPR_Art_18", "ICCPR_Art_19", "ICCPR_Art_20", "ICCPR_Art_21", "ICCPR_Art_22", "ICCPR_Art_23", "ICCPR_Art_24", "ICCPR_Art_25", "ICCPR_Art_26", "ICCPR_Art_27", "ICCPR_Art_28", "ICCPR_Art_29", "ICCPR_Art_30", "ICCPR_Art_31", "ICCPR_Art_32", "ICCPR_Art_33", "ICCPR_Art_34", "ICCPR_Art_35", "ICCPR_Art_36", "ICCPR_Art_37", "ICCPR_Art_38", "ICCPR_Art_39", "ICCPR_Art_40", "ICCPR_Art_41", "ICCPR_Art_42", "ICCPR_Art_43", "ICCPR_Art_44", "ICCPR_Art_45", "ICCPR_Art_46", "ICCPR_Art_47", "ICCPR_Art_48", "ICCPR_Art_49", "ICCPR_Art_50", "ICCPR_Art_51", "ICCPR_Art_52", "ICCPR_Art_53"]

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
  msg := "ICCPR: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "ICCPR: Discrimination invariant violated"
}
