# Generated from verified corpus: German Social Code Book VIII - Child and Youth Welfare (SGB_VIII)
package lex_upsilon.corpus.sgb_8

import rego.v1

instrument_id := "SGB_VIII"
article_count := 166
registered_articles := ["SGB_VIII_Sec_1", "SGB_VIII_Sec_2", "SGB_VIII_Sec_3", "SGB_VIII_Sec_4", "SGB_VIII_Sec_4a", "SGB_VIII_Sec_5", "SGB_VIII_Sec_6", "SGB_VIII_Sec_7", "SGB_VIII_Sec_8", "SGB_VIII_Sec_8a", "SGB_VIII_Sec_8b", "SGB_VIII_Sec_9", "SGB_VIII_Sec_9a", "SGB_VIII_Sec_9b", "SGB_VIII_Sec_10", "SGB_VIII_Sec_10a", "SGB_VIII_Sec_10b", "SGB_VIII_Sec_11", "SGB_VIII_Sec_12", "SGB_VIII_Sec_13", "SGB_VIII_Sec_13a", "SGB_VIII_Sec_14", "SGB_VIII_Sec_15", "SGB_VIII_Sec_16", "SGB_VIII_Sec_17", "SGB_VIII_Sec_18", "SGB_VIII_Sec_19", "SGB_VIII_Sec_20", "SGB_VIII_Sec_21", "SGB_VIII_Sec_22", "SGB_VIII_Sec_22a", "SGB_VIII_Sec_23", "SGB_VIII_Sec_24", "SGB_VIII_Sec_24a", "SGB_VIII_Sec_25", "SGB_VIII_Sec_26", "SGB_VIII_Sec_27", "SGB_VIII_Sec_28", "SGB_VIII_Sec_29", "SGB_VIII_Sec_30", "SGB_VIII_Sec_31", "SGB_VIII_Sec_32", "SGB_VIII_Sec_33", "SGB_VIII_Sec_34", "SGB_VIII_Sec_35", "SGB_VIII_Sec_35a", "SGB_VIII_Sec_36", "SGB_VIII_Sec_36a", "SGB_VIII_Sec_36b", "SGB_VIII_Sec_37", "SGB_VIII_Sec_37a", "SGB_VIII_Sec_37b", "SGB_VIII_Sec_37c", "SGB_VIII_Sec_38", "SGB_VIII_Sec_39", "SGB_VIII_Sec_40", "SGB_VIII_Sec_41", "SGB_VIII_Sec_41a", "SGB_VIII_Sec_42", "SGB_VIII_Sec_42a", "SGB_VIII_Sec_42b", "SGB_VIII_Sec_42c", "SGB_VIII_Sec_42d", "SGB_VIII_Sec_42e", "SGB_VIII_Sec_42f", "SGB_VIII_Sec_43", "SGB_VIII_Sec_44", "SGB_VIII_Sec_45", "SGB_VIII_Sec_45a", "SGB_VIII_Sec_46", "SGB_VIII_Sec_47", "SGB_VIII_Sec_48", "SGB_VIII_Sec_48a", "SGB_VIII_Sec_49", "SGB_VIII_Sec_50", "SGB_VIII_Sec_51", "SGB_VIII_Sec_52", "SGB_VIII_Sec_52a", "SGB_VIII_Sec_53", "SGB_VIII_Sec_53a", "SGB_VIII_Sec_54", "SGB_VIII_Sec_55", "SGB_VIII_Sec_56", "SGB_VIII_Sec_57", "SGB_VIII_Sec_58", "SGB_VIII_Sec_59", "SGB_VIII_Sec_60", "SGB_VIII_Sec_61", "SGB_VIII_Sec_62", "SGB_VIII_Sec_63", "SGB_VIII_Sec_64", "SGB_VIII_Sec_65", "SGB_VIII_Sec_66", "SGB_VIII_Sec_67", "SGB_VIII_Sec_68", "SGB_VIII_Sec_69", "SGB_VIII_Sec_70", "SGB_VIII_Sec_71", "SGB_VIII_Sec_72", "SGB_VIII_Sec_72a", "SGB_VIII_Sec_73", "SGB_VIII_Sec_74", "SGB_VIII_Sec_74a", "SGB_VIII_Sec_75", "SGB_VIII_Sec_76", "SGB_VIII_Sec_77", "SGB_VIII_Sec_78", "SGB_VIII_Sec_78a", "SGB_VIII_Sec_78b", "SGB_VIII_Sec_78c", "SGB_VIII_Sec_78d", "SGB_VIII_Sec_78e", "SGB_VIII_Sec_78f", "SGB_VIII_Sec_78g", "SGB_VIII_Sec_79", "SGB_VIII_Sec_79a", "SGB_VIII_Sec_80", "SGB_VIII_Sec_81", "SGB_VIII_Sec_82", "SGB_VIII_Sec_83", "SGB_VIII_Sec_84", "SGB_VIII_Sec_85", "SGB_VIII_Sec_86", "SGB_VIII_Sec_86a", "SGB_VIII_Sec_86b", "SGB_VIII_Sec_86c", "SGB_VIII_Sec_86d", "SGB_VIII_Sec_87", "SGB_VIII_Sec_87a", "SGB_VIII_Sec_87b", "SGB_VIII_Sec_87c", "SGB_VIII_Sec_87d", "SGB_VIII_Sec_87e", "SGB_VIII_Sec_88", "SGB_VIII_Sec_88a", "SGB_VIII_Sec_89", "SGB_VIII_Sec_89a", "SGB_VIII_Sec_89b", "SGB_VIII_Sec_89c", "SGB_VIII_Sec_89d", "SGB_VIII_Sec_89e", "SGB_VIII_Sec_89f", "SGB_VIII_Sec_89g", "SGB_VIII_Sec_89h", "SGB_VIII_Sec_90", "SGB_VIII_Sec_91", "SGB_VIII_Sec_92", "SGB_VIII_Sec_93", "SGB_VIII_Sec_94", "SGB_VIII_Sec_95", "SGB_VIII_Sec_96", "SGB_VIII_Sec_97", "SGB_VIII_Sec_97a", "SGB_VIII_Sec_97b", "SGB_VIII_Sec_97c", "SGB_VIII_Sec_98", "SGB_VIII_Sec_99", "SGB_VIII_Sec_100", "SGB_VIII_Sec_101", "SGB_VIII_Sec_102", "SGB_VIII_Sec_103", "SGB_VIII_Sec_104", "SGB_VIII_Sec_105", "SGB_VIII_Sec_106", "SGB_VIII_Sec_107", "SGB_VIII_Sec_108"]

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
  msg := "SGB_VIII: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "SGB_VIII: Discrimination invariant violated"
}
