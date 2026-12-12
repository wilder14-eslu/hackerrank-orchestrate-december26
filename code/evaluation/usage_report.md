# Token usage and cost report

Run: the full 500-request run that produced the submitted `output.csv` (`python code/main.py`). Provider: Google Gemini API (AI Studio, free tier). Source: per-case traces in `traces/` plus the one-off Creative Inspector calls.

- Requests in the run: 500
- Case outcomes: llm_ok 500
- Model calls: 695 (of which served from the disk cache: 7)
- Input tokens: 5,380,120; output tokens (incl. thinking): 457,247; total: 5,837,367
- Average tokens per request: 11,675
- Estimated cost at paid-tier list prices: $1.7474 total, $0.003495 per request (models without a verified price are excluded; see table)
- Actual cost billed: $0 (free tier).

| Provider | Model | Role | Calls | Cached | Input tokens | Output tokens | Est. cost (USD) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Google | gemini-3.1-flash-lite | creative inspector (offline, once), planner | 300 | 6 | 2,242,107 | 288,942 | 0.9939 |
| Google | gemini-3.5-flash | planner | 1 | 0 | 14,047 | 1,812 | n/a |
| Google | gemini-3.5-flash-lite | planner | 361 | 1 | 3,076,036 | 147,281 | 0.6455 |
| Google | gemini-3.6-flash | creative inspector (offline, once) | 17 | 0 | 26,136 | 9,439 | 0.0550 |
| Google | gemini-3.7-flash | creative inspector (offline, once) | 2 | 0 | 2,376 | 826 | 0.0049 |
| Google | gemini-3.8-flash | creative inspector (offline, once) | 14 | 0 | 19,418 | 8,947 | 0.0481 |
| | **Total** | | 695 | 7 | 5,380,120 | 457,247 | 1.7474 |

Notes: deterministic nodes (parsing, evidence, optimizer, verifier, fallback) make 0 model calls. Cached calls reuse the stored response of an identical prompt and cost nothing; their token counts are those of the original call. Prices: `code/config.py` (PRICING_PER_MTOK).
