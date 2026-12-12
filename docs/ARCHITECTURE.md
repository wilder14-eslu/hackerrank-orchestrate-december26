# Architecture

Agent for "Are the Campaigns Working?" (HackerRank Orchestrate, December 2026).

**Principle:** the LLM reasons and writes; every number comes from a tool.
Allocations, unallocated budget, metrics, test costs and limit checks are computed
deterministically. The LLM only writes rationale, creative recommendations and
A/B text on top of an Evidence Pack, and every claim must cite a `source_id`
that exists in the case trace.

## Planes

```text
DEVELOPMENT PLANE
  You --prompt--> Claude (coding assistant) --writes--> code/ --> tests & runs
   ^                   |                                         |
   |                   +--> log.txt (append-only)                |
   |                   +--> PROGRESS.md (resume point)           |
   +---- git commit / push (you) <---- review <------------------+

RUNTIME PLANE (python code/main.py, resumable)

  [Offline, once]
  dataset/media (60 jpg + 28 mp4) --> Creative Inspector --> code/cache/creatives.json
                                      gemini-3.8-flash (video + audio, thinking low)
                                      fallback: 3.7-flash -> 3.6-flash

  [Per case, LangGraph, max 4 LLM calls]
  marketing_requests.csv
        |
        v
  parse_request --> load_evidence --> attach_creatives --> optimize --> plan --> verify --> write_output
  (regex + CSV;     (SQL, as_of,      (reads cache,        (all numbers: (1 LLM    (schema,     (output.csv
   LLM fallback      source_ids,       0 LLM calls)         caps, limits, call,     budget, IDs, pre-filled,
   returns spans     0 LLM calls)                           unallocated)  text      as_of,       + traces)
   only)                 ^                                                only)     spans)
                         |                                                 |  ^        |
                         +------ extra evidence (max 1) -------------------+  |        |
                                                                              +--------+
                                                  repair (max 2) with explicit errors
                                                  budget or quota exhausted --> safe fallback

  planner: gemini-3.5-flash-lite -> 3.1-flash-lite -> 3.5-flash (rotate on 429)
  cache key: hash(model_id + generation_config + prompt + media digests)

EVALUATION PLANE (outside the graph)
  deterministic checks (500) --+
  vs sample_output (37) -------+--> evaluation.md + usage_report.md
  LLM-as-judge (sample) -------+    judge: gemini-3.6-flash -> 3.7-flash
```

## Nodes

| Node | LLM calls | Responsibility |
| --- | --- | --- |
| `parse_request` | 0 (fallback 1) | Budget, objective, operator, limit, prices, fees, dates and per-ad values from CSV columns and regex. LLM fallback returns literal spans only; a deterministic parser converts them. |
| `load_evidence` | 0 | `as_of`-aware SQL over `dataset/*.sqlite`. Every row keeps its `source_id`. Drops reports published after `as_of`, marks pending settlements, resolves superseded `ad_limits`. |
| `attach_creatives` | 0 | Reads `code/cache/creatives.json` for the case's ads. |
| `optimize` | 0 | Eligible scopes only, confirmed secondary metric meeting the limit, ranking by objective, `cap = min(scope.max_spend_usd, effective ad_limit, remaining_capacity x CPO, remaining budget)`. Produces every number in the output. |
| `plan` | 1 | Writes rationale, creative recommendations and A/B text over the Evidence Pack. Never creates or changes numbers. May request extra evidence once. |
| `verify` | 0 | Schema, budget sums, allowed IDs only (no peer ads funded), `source_id`s exist in the trace, no evidence after `as_of`, parsed spans exist verbatim in the question. Errors go back to `plan` (max 2 repairs). |
| `fallback` | 0 | Verified allocations only, rest unallocated, template rationale. Used when repairs, the call budget or the quota run out. |
| `write_output` | 0 | Overwrites the case row in the pre-filled `output.csv` and writes the case trace. |

## Runtime LLM

- Gemini free tier through `code/llm_client.py` (google-genai `generate_content`).
- 429 handling: per-minute 429 waits for the server `retryDelay`, then retries;
  daily-quota 429 marks the model exhausted and rotates to the next one.
- 60 s timeout per call, exponential backoff for transient errors.
- Disk cache: a rerun with identical inputs costs zero calls and gives identical text.
- Temperature: left at the Gemini 3 default (1.0), as recommended by Google;
  reproducibility comes from the cache. `thinking_level=low` for all roles.

## Runs

- Resumable: a case with a valid trace is skipped.
- `output.csv` is pre-filled with 500 fallback rows and overwritten per case, so it
  always contains every `case_id`.
