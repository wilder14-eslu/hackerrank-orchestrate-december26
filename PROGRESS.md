# PROGRESS

Resume point for a new chat. Read this first, then `docs/ARCHITECTURE.md`.

## State

| Phase | Status | Notes |
| --- | --- | --- |
| F0 Setup | done | smoke test 6/6 models OK |
| F1 Evidence + parse_request + metrics | done | 37/37 sample allocations |
| F2 Optimizer + Verifier + fallback | done | |
| F3 Creative Inspector + planner prompt | done | 88/88 media inspected |
| F4 LangGraph + repair loop | done | |
| F5 Iteration on 37 samples | done | planner-v5; 37/37 llm_ok |
| F6 Three-layer evaluator | done (judge pending quota) | layer 1: 500 PASS, 0 FAIL |
| F7 Full run (500) | done early (approved) | 500/500 llm_ok |
| F9 Interview script | done | docs/INTERVIEW_SCRIPT.md |
| F8 Packaging | dry run done | final after 03:00 |

## After 03:00 Bogota (quota reset)

```powershell
.\.venv\Scripts\python code\evaluation\evaluate.py --judge 30
.\.venv\Scripts\python code\evaluation\usage_report.py
.\.venv\Scripts\python code\package_submission.py
```
Then agent-trace.zip (claude.ai export of the coding chat) and chat_transcript.zip per SUBMISSION.md.

## Decisions

- Coding assistant works through a Linux shell mounted on the repo (Python 3.10);
  code stays compatible with your Windows venv (Python 3.12). Calls that need the
  API key are run by you in PowerShell.
- Temperature left at default (Gemini 3 guidance: lowering it can cause looping or
  degraded reasoning). Reproducibility via disk cache. `thinking_level=low`.
- Cache key = sha256(model + generation config + system + prompt + media digests).
  Lookup tries every model of the chain first, so rotation never breaks reruns.
- No proactive RPM limiter. Per-minute 429 -> wait `retryDelay` (cap 65 s, 3 tries)
  -> rotate. Daily 429 -> model marked exhausted, rotate immediately.
- `planner` and `parser` share the same chain, therefore the same daily quota.
- Runtime state in `code/.runtime/` (ignored, not zipped). Scored traces in
  `code/traces/` (ignored by git, included in code.zip).

## Quota plan (worst case vs expected)

| Workload | Role (chain) | Expected calls | Worst case |
| --- | --- | ---: | ---: |
| 500 cases, plan | planner | 500 | 500 |
| 500 cases, repairs | planner | ~50 | 1000 |
| 500 cases, parse fallback | parser (= planner chain) | ~0-100 | 500 |
| 37 samples, ~3 iterations (partly cached) | planner | ~120 | 444 |
| Creative Inspector, 88 files | inspector | 88 | 264 (3 retries) |
| LLM-as-judge sample | judge | ~40 | 40 |
| **Planner chain total** | | **~670-770** | **2444** |

RPD per model is not fixed in config. During runs, `llm_client.summarize_usage()`
reports live calls per model and the 429s; the first daily-quota 429 per model
tells us its real RPD. If the planner chain cannot cover ~700 calls in one day,
the 500-case run starts before 03:00 with the remaining quota (resumable).

## Key files

- `code/config.py` paths, model chains, limits, pricing
- `code/llm_client.py` Gemini wrapper (retry, rotation, cache, usage log)
- `code/smoke_test.py` online check, one call per model (you run it)
- `code/tests/test_llm_client.py` offline tests (7 passing)
- `docs/ARCHITECTURE.md`

## Key files (F1-F4)

- `code/tools/evidence.py` as_of-aware loaders, effective ad limits, excluded records
- `code/tools/parse_request.py` regex families with literal spans
- `code/tools/metrics.py`, `code/tools/derived.py` per-pair metrics and derived figures
- `code/tools/optimizer.py` greedy caps + single-block mode
- `code/tools/verify.py` deterministic verifier incl. number grounding
- `code/tools/output_builder.py` deterministic columns + fallback row
- `code/tools/pack.py` Evidence Pack
- `code/agent/creative_inspector.py`, `code/agent/planner.py`, `code/prompts/planner_system.md`
- `code/agent/graph.py` LangGraph, `code/agent/assemble.py`, `code/main.py` (resumable runner)
- Dev helper: `code/tools/sample_check.py` (optimizer vs sample_output)

## Commands (PowerShell, repo root)

```powershell
.\.venv\Scripts\python code\smoke_test.py
.\.venv\Scripts\python code\agent\creative_inspector.py --limit 2
.\.venv\Scripts\python code\agent\creative_inspector.py
.\.venv\Scripts\python code\main.py --samples --cases case_01 --workers 1
.\.venv\Scripts\python code\main.py --samples
.\.venv\Scripts\python code\main.py
```

## Next step

Read smoke test + 2 inspections, then real case_01 end to end, then F5 on the 37
samples. In parallel: F6 deterministic evaluator layer (no LLM needed).
