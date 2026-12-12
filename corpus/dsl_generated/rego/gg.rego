# Generated from verified corpus: Basic Law for the Federal Republic of Germany (GG)
package lex_upsilon.corpus.gg

import rego.v1

instrument_id := "GG"
article_count := 201
registered_articles := ["GG_Art_1", "GG_Art_2", "GG_Art_3", "GG_Art_4", "GG_Art_5", "GG_Art_6", "GG_Art_7", "GG_Art_8", "GG_Art_9", "GG_Art_10", "GG_Art_11", "GG_Art_12", "GG_Art_12a", "GG_Art_13", "GG_Art_14", "GG_Art_15", "GG_Art_16", "GG_Art_16a", "GG_Art_17", "GG_Art_17a", "GG_Art_18", "GG_Art_19", "GG_Art_20", "GG_Art_20a", "GG_Art_21", "GG_Art_22", "GG_Art_23", "GG_Art_24", "GG_Art_25", "GG_Art_26", "GG_Art_27", "GG_Art_28", "GG_Art_29", "GG_Art_30", "GG_Art_31", "GG_Art_32", "GG_Art_33", "GG_Art_34", "GG_Art_35", "GG_Art_36", "GG_Art_37", "GG_Art_38", "GG_Art_39", "GG_Art_40", "GG_Art_41", "GG_Art_42", "GG_Art_43", "GG_Art_44", "GG_Art_45", "GG_Art_45a", "GG_Art_45b", "GG_Art_45c", "GG_Art_45d", "GG_Art_46", "GG_Art_47", "GG_Art_48", "GG_Art_49", "GG_Art_50", "GG_Art_51", "GG_Art_52", "GG_Art_53", "GG_Art_53a", "GG_Art_54", "GG_Art_55", "GG_Art_56", "GG_Art_57", "GG_Art_58", "GG_Art_59", "GG_Art_59a", "GG_Art_60", "GG_Art_61", "GG_Art_62", "GG_Art_63", "GG_Art_64", "GG_Art_65", "GG_Art_65a", "GG_Art_66", "GG_Art_67", "GG_Art_68", "GG_Art_69", "GG_Art_70", "GG_Art_71", "GG_Art_72", "GG_Art_73", "GG_Art_74", "GG_Art_76", "GG_Art_77", "GG_Art_78", "GG_Art_79", "GG_Art_80", "GG_Art_80a", "GG_Art_81", "GG_Art_82", "GG_Art_83", "GG_Art_84", "GG_Art_85", "GG_Art_86", "GG_Art_87", "GG_Art_87a", "GG_Art_87b", "GG_Art_87c", "GG_Art_87d", "GG_Art_87e", "GG_Art_87f", "GG_Art_88", "GG_Art_89", "GG_Art_90", "GG_Art_91", "GG_Art_91a", "GG_Art_91b", "GG_Art_91c", "GG_Art_91d", "GG_Art_91e", "GG_Art_92", "GG_Art_93", "GG_Art_94", "GG_Art_95", "GG_Art_96", "GG_Art_97", "GG_Art_98", "GG_Art_99", "GG_Art_100", "GG_Art_101", "GG_Art_102", "GG_Art_103", "GG_Art_104", "GG_Art_104a", "GG_Art_104b", "GG_Art_104c", "GG_Art_104d", "GG_Art_105", "GG_Art_106", "GG_Art_106a", "GG_Art_106b", "GG_Art_107", "GG_Art_108", "GG_Art_109", "GG_Art_109a", "GG_Art_110", "GG_Art_111", "GG_Art_112", "GG_Art_113", "GG_Art_114", "GG_Art_115", "GG_Art_115a", "GG_Art_115b", "GG_Art_115c", "GG_Art_115d", "GG_Art_115e", "GG_Art_115f", "GG_Art_115g", "GG_Art_115h", "GG_Art_115i", "GG_Art_115k", "GG_Art_115l", "GG_Art_116", "GG_Art_117", "GG_Art_118", "GG_Art_118a", "GG_Art_119", "GG_Art_120", "GG_Art_120a", "GG_Art_121", "GG_Art_122", "GG_Art_123", "GG_Art_124", "GG_Art_125", "GG_Art_125a", "GG_Art_125b", "GG_Art_125c", "GG_Art_126", "GG_Art_127", "GG_Art_128", "GG_Art_129", "GG_Art_130", "GG_Art_131", "GG_Art_132", "GG_Art_133", "GG_Art_134", "GG_Art_135", "GG_Art_135a", "GG_Art_136", "GG_Art_137", "GG_Art_138", "GG_Art_139", "GG_Art_140", "GG_Art_141", "GG_Art_142", "GG_Art_142a", "GG_Art_143", "GG_Art_143a", "GG_Art_143b", "GG_Art_143c", "GG_Art_143d", "GG_Art_143e", "GG_Art_143f", "GG_Art_143g", "GG_Art_143h", "GG_Art_144", "GG_Art_145", "GG_Art_146"]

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
  msg := "GG: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "GG: Discrimination invariant violated"
}
