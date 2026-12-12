# Generated from verified corpus: Charter of the United Nations (UN_CHARTER)
package lex_upsilon.corpus.un_charter

import rego.v1

instrument_id := "UN_CHARTER"
article_count := 111
registered_articles := ["UN_CHARTER_Art_1", "UN_CHARTER_Art_2", "UN_CHARTER_Art_3", "UN_CHARTER_Art_4", "UN_CHARTER_Art_5", "UN_CHARTER_Art_6", "UN_CHARTER_Art_7", "UN_CHARTER_Art_8", "UN_CHARTER_Art_9", "UN_CHARTER_Art_10", "UN_CHARTER_Art_11", "UN_CHARTER_Art_12", "UN_CHARTER_Art_13", "UN_CHARTER_Art_14", "UN_CHARTER_Art_15", "UN_CHARTER_Art_16", "UN_CHARTER_Art_17", "UN_CHARTER_Art_18", "UN_CHARTER_Art_19", "UN_CHARTER_Art_20", "UN_CHARTER_Art_21", "UN_CHARTER_Art_22", "UN_CHARTER_Art_23", "UN_CHARTER_Art_24", "UN_CHARTER_Art_25", "UN_CHARTER_Art_26", "UN_CHARTER_Art_27", "UN_CHARTER_Art_28", "UN_CHARTER_Art_29", "UN_CHARTER_Art_30", "UN_CHARTER_Art_31", "UN_CHARTER_Art_32", "UN_CHARTER_Art_33", "UN_CHARTER_Art_34", "UN_CHARTER_Art_35", "UN_CHARTER_Art_36", "UN_CHARTER_Art_37", "UN_CHARTER_Art_38", "UN_CHARTER_Art_39", "UN_CHARTER_Art_40", "UN_CHARTER_Art_41", "UN_CHARTER_Art_42", "UN_CHARTER_Art_43", "UN_CHARTER_Art_44", "UN_CHARTER_Art_45", "UN_CHARTER_Art_46", "UN_CHARTER_Art_47", "UN_CHARTER_Art_48", "UN_CHARTER_Art_49", "UN_CHARTER_Art_50", "UN_CHARTER_Art_51", "UN_CHARTER_Art_52", "UN_CHARTER_Art_53", "UN_CHARTER_Art_54", "UN_CHARTER_Art_55", "UN_CHARTER_Art_56", "UN_CHARTER_Art_57", "UN_CHARTER_Art_58", "UN_CHARTER_Art_59", "UN_CHARTER_Art_60", "UN_CHARTER_Art_61", "UN_CHARTER_Art_62", "UN_CHARTER_Art_63", "UN_CHARTER_Art_64", "UN_CHARTER_Art_65", "UN_CHARTER_Art_66", "UN_CHARTER_Art_67", "UN_CHARTER_Art_68", "UN_CHARTER_Art_69", "UN_CHARTER_Art_70", "UN_CHARTER_Art_71", "UN_CHARTER_Art_72", "UN_CHARTER_Art_73", "UN_CHARTER_Art_74", "UN_CHARTER_Art_75", "UN_CHARTER_Art_76", "UN_CHARTER_Art_77", "UN_CHARTER_Art_78", "UN_CHARTER_Art_79", "UN_CHARTER_Art_80", "UN_CHARTER_Art_81", "UN_CHARTER_Art_82", "UN_CHARTER_Art_83", "UN_CHARTER_Art_84", "UN_CHARTER_Art_85", "UN_CHARTER_Art_86", "UN_CHARTER_Art_87", "UN_CHARTER_Art_88", "UN_CHARTER_Art_89", "UN_CHARTER_Art_90", "UN_CHARTER_Art_91", "UN_CHARTER_Art_92", "UN_CHARTER_Art_93", "UN_CHARTER_Art_94", "UN_CHARTER_Art_95", "UN_CHARTER_Art_96", "UN_CHARTER_Art_97", "UN_CHARTER_Art_98", "UN_CHARTER_Art_99", "UN_CHARTER_Art_100", "UN_CHARTER_Art_101", "UN_CHARTER_Art_102", "UN_CHARTER_Art_103", "UN_CHARTER_Art_104", "UN_CHARTER_Art_105", "UN_CHARTER_Art_106", "UN_CHARTER_Art_107", "UN_CHARTER_Art_108", "UN_CHARTER_Art_109", "UN_CHARTER_Art_110", "UN_CHARTER_Art_111"]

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
  msg := "UN_CHARTER: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "UN_CHARTER: Discrimination invariant violated"
}
