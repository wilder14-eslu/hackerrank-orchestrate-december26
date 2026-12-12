# Evaluation report

Evaluator: `code/evaluation/evaluate.py` (outside the agent graph). Layer 1 recomputes metrics independently from the raw SQLite files; layer 2 compares against the 37 worked samples; layer 3 is an LLM judge on a random sample. The judge shares the Gemini family with the planner (self-preference bias), so deterministic checks are the primary signal.

## Summary

- Scored cases: 500; rows in output.csv: 500; header matches contract: True
- Layer 1 verdicts: PASS 500, WARN 0 (deterministic fallback text), FAIL 0
- Layer 2 (samples): allocations exact 37/37, unallocated exact 37/37, mean evidence recall 0.94, analyzed-comparison recall 1.00
- Layer 3 (LLM judge, 3 cases): PASS 3, mean scores evidence 5.00, reasoning 5.00, decision 5.00

## Checks per case

Steps reviewed for every case: evidence (scopes of the case, citations exist and are visible at as_of), reasoning (primary and secondary metrics recomputed from raw reports; comparison IDs; test feasibility), decision (eligible scope, campaign ad, confirmed primary, secondary limit, scope cap, effective ad limit, capacity x CPO, budget sum).

| case_id | verdict | reason | steps |
| --- | --- | --- | --- |
| case_36 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_37 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_38 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_41 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_43 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_44 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_46 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_47 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_48 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_49 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_50 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_52 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_54 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_55 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_57 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_58 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_59 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_60 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_61 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_62 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_63 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_64 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_65 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_67 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_68 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_70 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_71 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_72 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_73 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_74 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_75 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_76 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_77 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_78 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_80 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_81 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_82 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_83 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_85 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_86 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_87 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_88 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_89 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_90 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_91 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_93 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_94 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_99 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_100 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_101 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_102 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_103 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_106 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_107 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_109 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_111 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_112 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_113 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_114 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_115 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_116 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_117 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_118 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_119 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_121 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_122 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_123 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_124 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_126 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_127 | PASS | All deterministic checks passed. Judge: PASS (The plan precisely allocates the $145 budget to ad_197 within eligible scope_1122 matching the optimizer solution. Historical comparison numbers and secondary metric thresholds are accurately cited, and a valid follow-up A/B test with a clean single variable change and decision rule is proposed.) | status=llm_ok, llm_calls=1, repairs=0 |
| case_128 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_129 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_131 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_132 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_133 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_134 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_135 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_138 | PASS | All deterministic checks passed. Judge: PASS (The plan precisely allocates the budget according to the optimizer evidence and caps, properly disqualifies ad_23 in London due to the secondary metric limit, and fully designs a valid single-variable experiment using the remaining budget.) | status=llm_ok, llm_calls=1, repairs=0 |
| case_139 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_140 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_141 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_142 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_143 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_145 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_147 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_148 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_149 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_150 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_151 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_152 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_153 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_155 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_156 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_157 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_158 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_160 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_161 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_162 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_164 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_165 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_166 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_168 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_169 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_170 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_171 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_172 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_173 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_175 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_176 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_177 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_178 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_179 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_180 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_182 | PASS | All deterministic checks passed. Judge: PASS (The plan correctly funds the rollout placements up to their caps ($60 and $73), leaving $63 in budget. The proposed comparison in Northeast properly accounts for the required media and setup fees ($60 total), specifies clear switch criteria adhering to the secondary threshold, and fits within the remaining budget.) | status=llm_ok, llm_calls=1, repairs=0 |
| case_183 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_184 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_188 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_189 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_190 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_191 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_192 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_193 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_195 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_196 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_197 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_198 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_199 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_200 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_201 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_202 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_205 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_207 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_208 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_209 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_210 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_211 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_212 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_213 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_214 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_215 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_216 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_217 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_218 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_219 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_221 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_222 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_224 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_225 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_226 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_227 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_228 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_229 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_231 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_232 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_233 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_234 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_235 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_236 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_237 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_238 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_240 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_241 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_242 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_243 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_244 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_245 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_246 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_247 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_249 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_250 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_251 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_253 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_254 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_255 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_256 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_257 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_258 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_260 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_261 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_263 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_264 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_265 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_266 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_267 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_268 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_270 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_272 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_273 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_274 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_275 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_276 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_277 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_281 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_282 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_283 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_285 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_287 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_288 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_289 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_290 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_291 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_293 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_294 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_295 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_296 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_297 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_298 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_299 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_300 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_302 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_303 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_304 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_305 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_306 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_307 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_308 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_309 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_311 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_312 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_313 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_314 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_315 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_316 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_317 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_318 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_319 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_320 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_322 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_323 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_325 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_326 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_327 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_328 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_329 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_330 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_331 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_332 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_333 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_334 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_335 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_336 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_337 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_339 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_340 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_342 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_343 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_346 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_347 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_348 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_349 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_350 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_351 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_352 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_353 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_354 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_355 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_358 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_359 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_360 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_361 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_362 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_364 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_365 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_366 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_367 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_370 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_371 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_372 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_374 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_375 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_376 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_377 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_378 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_379 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_380 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_382 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_383 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_384 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_385 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_386 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_387 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_388 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_389 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_390 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_391 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_392 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_393 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_394 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_395 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_396 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_397 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_398 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_399 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_400 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_401 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_402 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_404 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_406 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_407 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_408 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_409 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_411 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_412 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_413 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_414 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_415 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_416 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_417 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_418 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_419 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_421 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_422 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_423 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_424 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_425 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_426 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_427 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_429 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_430 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_431 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_432 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_433 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_434 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_435 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_436 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_437 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_438 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_440 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_441 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_442 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_443 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_444 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_446 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_447 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_448 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_449 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_450 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_451 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_452 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_453 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_454 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_455 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_456 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_457 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_458 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_459 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_460 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_461 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_462 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_463 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_464 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_465 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_466 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_467 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_468 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_469 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_470 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_471 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_472 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_473 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_474 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_477 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_479 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_480 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_481 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_482 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_483 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_484 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_485 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_486 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_487 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_488 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_490 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_491 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_492 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_494 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_495 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_497 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_498 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_499 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_500 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_501 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_502 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_503 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_505 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_507 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_510 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_512 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_513 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_514 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_515 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_516 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_517 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_518 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_519 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_520 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_521 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_522 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_523 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_525 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_526 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_528 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_529 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_531 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_532 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_533 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_534 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_535 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_536 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_537 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_538 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_539 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_541 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_542 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_543 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_544 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_545 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_546 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_547 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_548 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_550 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_551 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_552 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_553 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_554 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_555 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_556 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_557 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_559 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_561 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_562 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_565 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_567 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_568 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_569 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_570 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_571 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_572 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_573 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_574 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_575 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_576 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_577 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_578 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_579 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_580 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_581 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_582 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_584 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_585 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_586 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_587 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_588 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_589 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_590 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_591 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_592 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_593 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_595 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_596 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_597 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_598 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_599 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_600 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_601 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_602 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_603 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_604 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_605 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_606 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_607 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_608 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_609 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_610 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_611 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_612 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_613 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_614 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_617 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_618 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_619 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_620 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_621 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_622 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_624 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_625 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_626 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_627 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_628 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_629 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_631 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_632 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_634 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_635 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_638 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_639 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=3, repairs=2 |
| case_640 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_641 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=1, repairs=0 |
| case_642 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |
| case_643 | PASS | All deterministic checks passed. | status=llm_ok, llm_calls=2, repairs=1 |

## Sample comparison (layer 2)

| case_id | allocation match | evidence recall | analyzed recall | proposed test expected/given |
| --- | --- | --- | --- | --- |
| case_01 | True | 0.92 | 1.0 | True/True |
| case_02 | True | 0.96 | 1.0 | False/False |
| case_03 | True | 0.96 | 1.0 | False/False |
| case_04 | True | 0.96 | 1.0 | False/False |
| case_05 | True | 1.0 | 1.0 | False/False |
| case_06 | True | 1.0 | 1.0 | False/False |
| case_07 | True | 1.0 | 1.0 | False/False |
| case_08 | True | 1.0 | 1.0 | False/False |
| case_09 | True | 1.0 | 1.0 | False/False |
| case_10 | True | 1.0 | 1.0 | False/False |
| case_11 | True | 0.95 | 1.0 | False/False |
| case_12 | True | 1.0 | 1.0 | False/False |
| case_13 | True | 0.9 | 1.0 | False/False |
| case_14 | True | 0.96 | 1.0 | False/False |
| case_15 | True | 0.95 | 1.0 | False/False |
| case_16 | True | 1.0 | 1.0 | False/False |
| case_17 | True | 0.89 | 1.0 | False/False |
| case_18 | True | 1.0 | 1.0 | False/False |
| case_19 | True | 0.95 | 1.0 | False/False |
| case_20 | True | 1.0 | 1.0 | False/False |
| case_21 | True | 1.0 | 1.0 | False/False |
| case_22 | True | 0.91 | 1.0 | False/False |
| case_23 | True | 0.96 | 1.0 | False/False |
| case_24 | True | 0.95 | 1.0 | False/False |
| case_25 | True | 1.0 | 1.0 | False/False |
| case_26 | True | 1.0 | 1.0 | False/False |
| case_27 | True | 1.0 | 1.0 | False/False |
| case_28 | True | 1.0 | 1.0 | False/False |
| case_29 | True | 0.95 | 1.0 | False/False |
| case_30 | True | 0.91 | 1.0 | True/True |
| case_31 | True | 1.0 | 1.0 | False/False |
| case_32 | True | 0.73 | 1.0 | True/False |
| case_33 | True | 0.75 | 1.0 | True/True |
| case_34 | True | 0.75 | 1.0 | True/True |
| case_35 | True | 0.75 | 1.0 | False/False |
| case_636 | True | 0.9 | 1.0 | True/True |
| case_637 | True | 0.8 | 1.0 | True/True |
