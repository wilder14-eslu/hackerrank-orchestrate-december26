# AI interview script: "Are the Campaigns Working?"

Not part of code.zip. Talking points for the AI Judge interview (about 30 minutes).

## 1. Pitch (60 seconds)

"I built a LangGraph agent that plans media budgets for 500 client requests. The core
decision is that the LLM never produces a number. Allocations, unallocated budget,
metrics, test costs and deadlines are computed by deterministic tools over the SQLite
files, respecting the `as_of` cutoff. Gemini only writes the explanation layer: the
rationale, creative recommendations and A/B write-ups, over a compact Evidence Pack. A
deterministic verifier rejects any citation that is not visible at the cutoff and any
dollar or percent figure that is not in the evidence, and sends explicit errors back for
repair. Result: 499 of 500 cases written and verified by the LLM, 1 deterministic
fallback, the optimizer matches all 37 worked samples exactly, and the independent
evaluator finds 0 failures."

## 2. Architecture walk-through

`parse_request -> load_evidence -> attach_creatives -> optimize -> plan -> verify -> write_output`

- parse_request: CSV columns first, then regex families found by mining the 500 questions
  (per-ad unit values with effective dates, shared caps across two ads with dated
  versions, "require at least N outcomes", single complete blocks, test cost per arm and
  fees, reference deliveries). Each value keeps its literal span.
- load_evidence: latest report per delivery and event visible at `as_of`; later reports go
  to an `excluded` list with the reason; ad limits resolved by `effective_on` and
  `reported_on`.
- optimize: eligible scopes, campaign ads only, confirmed primary and secondary, limit
  check with the right operator, greedy by objective with
  `min(scope room, ad limit, remaining_capacity x CPO, shared cap, budget)`.
  Single-block mode: `floor(price x outcomes / spend)`, positive net value.
- plan: one Gemini call (gemini-3.5-flash-lite), about 10k input tokens.
- verify -> repair (max 2) -> fallback. Per-case budget of 4 LLM calls.
- Creative Inspector: offline, once per media file (88), Gemini with native video and
  audio; scenes with timestamps checked against ffprobe durations (0 out of range).

## 3. Dataset traps and how each is handled

| Trap | Handling |
| --- | --- |
| Reports published after `as_of` | Never evidence; listed as excluded; verifier rejects citing them |
| Pending settlements | Status `pending`, never fundable, explained in rationale |
| Superseded / future ad limits | Latest with `effective_on` and `reported_on` on or before `as_of` |
| `remaining_capacity` in units | Converted with the pair's cost per outcome |
| Ineligible scopes, peer ads | Filtered in the optimizer and re-checked by verifier and evaluator |
| Multi-element A/B tests | `changed_element` / `held_fixed` passed through; credit the whole ad |
| Funnel vs outcome events | Primary uses the request's success event; funnel counts only as context |
| Values only in the question | Regex with literal spans, verified verbatim |
| Objectives and operators | cost per outcome, outcomes per $, net value per $; `<=` and `>=` |
| Signed test quotes inside ad limits | `tools/test_terms.py`: cost, sample per arm, delivery and review days, result date vs deadline |

## 4. Numbers to remember

- Samples: 37/37 allocations and unallocated amounts exact; evidence recall 0.94;
  analyzed-comparison recall 1.00; proposed tests 6-7/7 with 0 extras.
- Full run: 499/500 llm_ok, 1 fallback; repairs: ~80% of cases needed none.
- Evaluator layer 1 (independent recomputation from raw SQLite): 0 FAIL.
- Quotas found empirically from 429 payloads: 500 RPD for gemini-3.5-flash-lite, 20 RPD for
  the 3.x flash models, 15 RPM and 250k input TPM.
- Tokens and cost: see `code/evaluation/usage_report.md` (free tier, $0 billed).

## 5. Iterations worth telling (what went wrong, what I changed)

1. v1 creative timestamp pointed at the wrong segment -> segments now flag the highest CTA
   rate per delivery, and the reference must point at the recommended moment.
2. A "volume leader" question got the wrong ad -> leaders per scope and region are now
   computed deterministically, split into eligible-only and all-scope groups.
3. A $0-budget case described funding -> a fixed plan summary the rationale must start from.
4. 25 unrequested proposed tests -> tests and creative items only when asked or decision
   relevant (0 extras afterwards).
5. Most repairs were citations of Evidence Pack section names -> the assembler drops
   non-record citations; records are always cited from the deterministic baseline.
6. The LLM judge flagged a missed signed test quote -> parsed test terms from ad limits.
7. Quota: the inspector chain hit 20 RPD per model -> quota logging, an extra fallback
   model, resumable runs, and the 500-case run started early with approval.

## 6. Likely questions

- *Why not let the LLM allocate?* Allocation is constrained optimisation with hard limits;
  a deterministic solver is exact, auditable and testable. The LLM adds value in
  explanation and creative judgement.
- *How do you know the numbers are right?* Unit tests on known cases, 37/37 sample
  matches, and an evaluator that recomputes metrics without importing the agent's code.
- *What about hallucinated text?* Number grounding against the Evidence Pack, citation
  visibility checks, comparison and arm ID checks, repair loop, deterministic fallback.
- *Nondeterminism?* Temperature stays at the Gemini 3 default (Google's guidance); the disk
  cache keyed by model, config, prompt and media makes reruns identical and free. Numbers
  are deterministic regardless.
- *Weaknesses?* Regex parsing covers the templated families, not arbitrary phrasing; 2
  cases with fixed booking bundles use the standard optimizer; the judge shares the model
  family; mixed planner models across cases because of daily quotas.
- *Next steps?* An LLM span-extraction fallback for unseen phrasings, a knapsack mode for
  bundle options, a judge from a different provider, batch API for the full run.
