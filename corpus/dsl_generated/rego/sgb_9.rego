# Generated from verified corpus: German Social Code Book IX - Rehabilitation and Participation of Persons with Disabilities (SGB_IX)
package lex_upsilon.corpus.sgb_9

import rego.v1

instrument_id := "SGB_IX"
article_count := 249
registered_articles := ["SGB_IX_Sec_1", "SGB_IX_Sec_2", "SGB_IX_Sec_3", "SGB_IX_Sec_4", "SGB_IX_Sec_5", "SGB_IX_Sec_6", "SGB_IX_Sec_7", "SGB_IX_Sec_8", "SGB_IX_Sec_9", "SGB_IX_Sec_10", "SGB_IX_Sec_11", "SGB_IX_Sec_12", "SGB_IX_Sec_13", "SGB_IX_Sec_14", "SGB_IX_Sec_15", "SGB_IX_Sec_16", "SGB_IX_Sec_17", "SGB_IX_Sec_18", "SGB_IX_Sec_19", "SGB_IX_Sec_20", "SGB_IX_Sec_21", "SGB_IX_Sec_22", "SGB_IX_Sec_23", "SGB_IX_Sec_24", "SGB_IX_Sec_25", "SGB_IX_Sec_26", "SGB_IX_Sec_27", "SGB_IX_Sec_28", "SGB_IX_Sec_29", "SGB_IX_Sec_30", "SGB_IX_Sec_31", "SGB_IX_Sec_32", "SGB_IX_Sec_33", "SGB_IX_Sec_34", "SGB_IX_Sec_35", "SGB_IX_Sec_36", "SGB_IX_Sec_37", "SGB_IX_Sec_37a", "SGB_IX_Sec_38", "SGB_IX_Sec_39", "SGB_IX_Sec_40", "SGB_IX_Sec_41", "SGB_IX_Sec_42", "SGB_IX_Sec_43", "SGB_IX_Sec_44", "SGB_IX_Sec_45", "SGB_IX_Sec_46", "SGB_IX_Sec_47", "SGB_IX_Sec_47a", "SGB_IX_Sec_48", "SGB_IX_Sec_49", "SGB_IX_Sec_50", "SGB_IX_Sec_51", "SGB_IX_Sec_52", "SGB_IX_Sec_53", "SGB_IX_Sec_54", "SGB_IX_Sec_55", "SGB_IX_Sec_56", "SGB_IX_Sec_57", "SGB_IX_Sec_58", "SGB_IX_Sec_59", "SGB_IX_Sec_60", "SGB_IX_Sec_61", "SGB_IX_Sec_61a", "SGB_IX_Sec_62", "SGB_IX_Sec_63", "SGB_IX_Sec_64", "SGB_IX_Sec_65", "SGB_IX_Sec_66", "SGB_IX_Sec_67", "SGB_IX_Sec_68", "SGB_IX_Sec_69", "SGB_IX_Sec_70", "SGB_IX_Sec_71", "SGB_IX_Sec_72", "SGB_IX_Sec_73", "SGB_IX_Sec_74", "SGB_IX_Sec_75", "SGB_IX_Sec_76", "SGB_IX_Sec_77", "SGB_IX_Sec_78", "SGB_IX_Sec_79", "SGB_IX_Sec_80", "SGB_IX_Sec_81", "SGB_IX_Sec_82", "SGB_IX_Sec_83", "SGB_IX_Sec_84", "SGB_IX_Sec_85", "SGB_IX_Sec_86", "SGB_IX_Sec_87", "SGB_IX_Sec_88", "SGB_IX_Sec_89", "SGB_IX_Sec_90", "SGB_IX_Sec_91", "SGB_IX_Sec_92", "SGB_IX_Sec_93", "SGB_IX_Sec_94", "SGB_IX_Sec_95", "SGB_IX_Sec_96", "SGB_IX_Sec_97", "SGB_IX_Sec_98", "SGB_IX_Sec_99", "SGB_IX_Sec_100", "SGB_IX_Sec_101", "SGB_IX_Sec_102", "SGB_IX_Sec_103", "SGB_IX_Sec_104", "SGB_IX_Sec_105", "SGB_IX_Sec_106", "SGB_IX_Sec_107", "SGB_IX_Sec_108", "SGB_IX_Sec_109", "SGB_IX_Sec_110", "SGB_IX_Sec_111", "SGB_IX_Sec_112", "SGB_IX_Sec_113", "SGB_IX_Sec_114", "SGB_IX_Sec_115", "SGB_IX_Sec_116", "SGB_IX_Sec_117", "SGB_IX_Sec_118", "SGB_IX_Sec_119", "SGB_IX_Sec_120", "SGB_IX_Sec_121", "SGB_IX_Sec_122", "SGB_IX_Sec_123", "SGB_IX_Sec_124", "SGB_IX_Sec_125", "SGB_IX_Sec_126", "SGB_IX_Sec_127", "SGB_IX_Sec_128", "SGB_IX_Sec_129", "SGB_IX_Sec_130", "SGB_IX_Sec_131", "SGB_IX_Sec_132", "SGB_IX_Sec_133", "SGB_IX_Sec_134", "SGB_IX_Sec_135", "SGB_IX_Sec_136", "SGB_IX_Sec_137", "SGB_IX_Sec_138", "SGB_IX_Sec_139", "SGB_IX_Sec_140", "SGB_IX_Sec_141", "SGB_IX_Sec_142", "SGB_IX_Sec_143", "SGB_IX_Sec_144", "SGB_IX_Sec_145", "SGB_IX_Sec_146", "SGB_IX_Sec_147", "SGB_IX_Sec_148", "SGB_IX_Sec_149", "SGB_IX_Sec_150", "SGB_IX_Sec_150a", "SGB_IX_Sec_151", "SGB_IX_Sec_152", "SGB_IX_Sec_153", "SGB_IX_Sec_153a", "SGB_IX_Sec_154", "SGB_IX_Sec_155", "SGB_IX_Sec_156", "SGB_IX_Sec_157", "SGB_IX_Sec_158", "SGB_IX_Sec_159", "SGB_IX_Sec_160", "SGB_IX_Sec_161", "SGB_IX_Sec_162", "SGB_IX_Sec_163", "SGB_IX_Sec_164", "SGB_IX_Sec_165", "SGB_IX_Sec_166", "SGB_IX_Sec_167", "SGB_IX_Sec_168", "SGB_IX_Sec_169", "SGB_IX_Sec_170", "SGB_IX_Sec_171", "SGB_IX_Sec_172", "SGB_IX_Sec_173", "SGB_IX_Sec_174", "SGB_IX_Sec_175", "SGB_IX_Sec_176", "SGB_IX_Sec_177", "SGB_IX_Sec_178", "SGB_IX_Sec_179", "SGB_IX_Sec_180", "SGB_IX_Sec_181", "SGB_IX_Sec_182", "SGB_IX_Sec_183", "SGB_IX_Sec_184", "SGB_IX_Sec_185", "SGB_IX_Sec_185a", "SGB_IX_Sec_186", "SGB_IX_Sec_187", "SGB_IX_Sec_188", "SGB_IX_Sec_189", "SGB_IX_Sec_190", "SGB_IX_Sec_191", "SGB_IX_Sec_192", "SGB_IX_Sec_193", "SGB_IX_Sec_194", "SGB_IX_Sec_195", "SGB_IX_Sec_196", "SGB_IX_Sec_197", "SGB_IX_Sec_198", "SGB_IX_Sec_199", "SGB_IX_Sec_200", "SGB_IX_Sec_201", "SGB_IX_Sec_202", "SGB_IX_Sec_203", "SGB_IX_Sec_204", "SGB_IX_Sec_205", "SGB_IX_Sec_206", "SGB_IX_Sec_207", "SGB_IX_Sec_208", "SGB_IX_Sec_209", "SGB_IX_Sec_210", "SGB_IX_Sec_211", "SGB_IX_Sec_212", "SGB_IX_Sec_213", "SGB_IX_Sec_214", "SGB_IX_Sec_215", "SGB_IX_Sec_216", "SGB_IX_Sec_217", "SGB_IX_Sec_218", "SGB_IX_Sec_219", "SGB_IX_Sec_220", "SGB_IX_Sec_221", "SGB_IX_Sec_222", "SGB_IX_Sec_223", "SGB_IX_Sec_224", "SGB_IX_Sec_225", "SGB_IX_Sec_226", "SGB_IX_Sec_227", "SGB_IX_Sec_228", "SGB_IX_Sec_229", "SGB_IX_Sec_230", "SGB_IX_Sec_231", "SGB_IX_Sec_232", "SGB_IX_Sec_233", "SGB_IX_Sec_234", "SGB_IX_Sec_235", "SGB_IX_Sec_236", "SGB_IX_Sec_237", "SGB_IX_Sec_237a", "SGB_IX_Sec_237b", "SGB_IX_Sec_238", "SGB_IX_Sec_239", "SGB_IX_Sec_240", "SGB_IX_Sec_241"]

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
  msg := "SGB_IX: Dignity baseline violated"
}

deny contains msg if {
  not input.evidence.non_discrimination_invariant
  msg := "SGB_IX: Discrimination invariant violated"
}
