# Are the Campaigns Working? (HackerRank Orchestrate, December 2026)

A LangGraph agent that recommends, for each marketing request, which ads to fund, where
and how much, plus creative recommendations, A/B comparisons and evidence; and a
three-layer evaluator that gives one verdict per scored case.

**Design principle: the LLM reasons and writes; every number comes from a tool.**
Allocations, unallocated budget, metrics, derived figures, test costs and feasibility are
computed deterministically from the SQLite files. The LLM (Gemini) writes only the
rationale, creative recommendations and comparison text, over a compact Evidence Pack,
and a deterministic verifier rejects any citation or number that is not in the evidence.

## Setup

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r code/requirements.txt
cp .env.example .env        # then set GEMINI_API_KEY (Google AI Studio)
```

The repository layout expected by the commands is the challenge checkout: `dataset/`
at the repository root and this folder as `code/`.

## Reproduce output.csv (one command)

```bash
python code/main.py
```

Writes `output.csv` at the repository root (500 rows) and one trace per case in
`code/traces/`. The run is resumable: cases with a valid trace for the current prompt
version are skipped, and `output.csv` is pre-filled with deterministic rows so it always
contains every `case_id`. Useful flags: `--samples` (37 worked samples), `--cases ...`,
`--workers N`, `--no-llm` (deterministic rows only, no API key needed).

Other commands:

```bash
python code/agent/creative_inspector.py     # one-off: inspect the 88 media files (cached)
python code/evaluation/evaluate.py          # evaluation/evaluation.md
python code/evaluation/usage_report.py      # evaluation/usage_report.md
python -m pytest code/tests                 # offline tests (no API calls)
```

## Architecture

```text
parse_request -> load_evidence -> attach_creatives -> optimize -> plan -> verify -> write_output
                      ^                                            |  ^       |
                      +-------- extra evidence (max 1) ------------+  +-------+ repair (max 2)
                                                  repairs / call budget / quota exhausted -> safe fallback
```

| Node | LLM calls | What it does |
| --- | --- | --- |
| parse_request | 0 | CSV columns plus regex over the question (per-ad unit values with effective dates, shared caps, minimum outcomes, single-block bookings, test cost per arm and fees, reference deliveries). Every value keeps its literal span; the verifier checks the span exists verbatim. |
| load_evidence | 0 | `as_of`-aware SQL. Latest report visible at the cutoff per delivery and event/metric; reports published later are excluded (and listed); pending settlements stay pending; ad limits resolved as the latest one with `effective_on` and `reported_on` on or before `as_of` (superseded and not-yet-effective versions kept for explanation). |
| attach_creatives | 0 | Reads `cache/creatives.json`, produced once by the Creative Inspector (Gemini over every image and video with native audio: scenes with timestamps, verbatim on-screen text, voice-over, product reveal). |
| optimize | 0 | Fundable pairs = eligible scope of the case, campaign ad (peer ads never), confirmed primary result, confirmed secondary result meeting the operator and limit, minimum outcomes if requested. Greedy by objective (cost per outcome, outcomes per $, net value per $) with `min(scope room, effective ad limit, remaining_capacity x CPO, shared cap, remaining budget)`, floored to whole dollars; indivisible signed blocks are all-or-nothing. Single-block mode projects `floor(price x outcomes / historical spend)` and books the best block (positive net value for net-value requests, using the signed contribution and the request incentive). |
| plan | 1 | Gemini writes the text layer over the Evidence Pack (plan summary, metrics, derived figures, leaders per scope and region, arm results, video segments, creative inspections, test feasibility). |
| verify | 0 | Allocations equal the optimizer plan, budget sum, eligibility, citations visible at `as_of`, comparison and arm IDs exist, proposed tests have a decision rule, and every `$`/`%` in LLM text exists in the Evidence Pack. Errors are sent back to the planner for repair. |
| fallback | 0 | Deterministic row (verified allocations, metrics, analyzed comparisons, evidence) if repairs, the per-case call budget (4) or the quota run out. |

### How comparison results are used

Completed A/B tests visible at `as_of` are pooled per arm deterministically (spend,
qualifying outcomes, cost per outcome, secondary counts and rate, limit check, pending
status). The planner reports both arms and credits a single element only when the test
isolates it (`changed_element` / `held_fixed`). Proposed tests change one element, hold
audience, placement, offer, CTA and spend per arm fixed, and state a switch rule on the
primary metric and the secondary limit. Test cost and feasibility (per-arm media, one-time
fees, budget left after the rollout, sample per arm, delivery and review days, result date
vs deadline) are computed by `tools/output_builder.py` and `tools/test_terms.py`, never by
the LLM. `unallocated_budget_usd` comes from the rollout allocations alone.

### How the evaluator reviews decisions

`evaluation/evaluate.py` runs outside the graph:
1. Deterministic checks on all 500 cases, recomputing metrics independently from the raw
   SQLite files (it does not import the agent's metrics or optimizer): eligibility, campaign
   ad, confirmed primary, secondary limit, scope cap, effective ad limit, capacity x CPO,
   budget sum, citations exist and are visible at the cutoff, comparison IDs, test budget
   consistency.
2. Comparison with the 37 worked samples (allocations, unallocated budget, evidence and
   comparison recall).
3. LLM-as-judge on a random sample (evidence, reasoning, decision scores). The judge shares
   the Gemini family with the planner (self-preference bias), so layer 1 is the primary
   signal.

## Models, cost and nondeterminism

- Provider: Google Gemini API, free tier. Planner chain `gemini-3.5-flash-lite ->
  gemini-3.1-flash-lite -> gemini-3.5-flash`, rotated on daily-quota 429s; per-minute
  429s wait for the server retry delay. Creative Inspector: `gemini-3.8-flash ->
  gemini-3.7-flash -> gemini-3.6-flash -> gemini-3.1-flash-lite`. Judge: `gemini-3.6-flash
  -> gemini-3.7-flash`. Models live only in `config.py`.
- Free-tier limits observed: 500 requests/day for gemini-3.5-flash-lite, 20/day for
  gemini-3.5/3.6/3.7/3.8-flash, 15 requests and 250,000 input tokens per minute.
- Temperature stays at the Gemini 3 default (Google recommends not lowering it), so text
  can vary between runs. Reproducibility comes from the disk cache (key = model +
  generation config + prompt + media digests): a rerun with identical inputs makes zero
  calls and returns identical text. Numbers never vary: they are deterministic.
- Because of daily quotas, a run can mix planner models; each trace records the model that
  wrote the case. Tokens and estimated costs: `evaluation/usage_report.md`.

## Layout

```text
code/
  main.py                 entry point (resumable runner)
  config.py               paths, model chains, limits, pricing
  llm_client.py           Gemini wrapper: retry, rotation, cache, usage log
  agent/                  graph.py, planner.py, assemble.py, creative_inspector.py
  tools/                  evidence, parse_request, metrics, derived, optimizer, verify,
                          output_builder, pack, test_terms
  prompts/planner_system.md
  cache/creatives.json    creative inspections (88 media files)
  evaluation/             evaluate.py, usage_report.py, evaluation.md, usage_report.md
  traces/                 one JSON trace per scored case
  tests/                  offline tests
```
