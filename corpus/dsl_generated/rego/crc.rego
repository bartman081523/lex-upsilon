# Generated from verified corpus: Convention on the Rights of the Child (CRC)
package lex_upsilon.corpus.crc

import rego.v1

instrument_id := "CRC"
article_count := 54
registered_articles := ["CRC_Art_1", "CRC_Art_2", "CRC_Art_3", "CRC_Art_4", "CRC_Art_5", "CRC_Art_6", "CRC_Art_7", "CRC_Art_8", "CRC_Art_9", "CRC_Art_10", "CRC_Art_11", "CRC_Art_12", "CRC_Art_13", "CRC_Art_14", "CRC_Art_15", "CRC_Art_16", "CRC_Art_17", "CRC_Art_18", "CRC_Art_19", "CRC_Art_20", "CRC_Art_21", "CRC_Art_22", "CRC_Art_23", "CRC_Art_24", "CRC_Art_25", "CRC_Art_26", "CRC_Art_27", "CRC_Art_28", "CRC_Art_29", "CRC_Art_30", "CRC_Art_31", "CRC_Art_32", "CRC_Art_33", "CRC_Art_34", "CRC_Art_35", "CRC_Art_36", "CRC_Art_37", "CRC_Art_38", "CRC_Art_39", "CRC_Art_40", "CRC_Art_41", "CRC_Art_42", "CRC_Art_43", "CRC_Art_44", "CRC_Art_45", "CRC_Art_46", "CRC_Art_47", "CRC_Art_48", "CRC_Art_49", "CRC_Art_50", "CRC_Art_51", "CRC_Art_52", "CRC_Art_53", "CRC_Art_54"]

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
  msg := "CRC: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "CRC: Discrimination invariant violated"
}
