"""Central configuration: paths, model chains, limits and pricing.

Models are defined only here. The rest of the code refers to roles
("planner", "parser", "inspector", "judge"), never to model IDs.
"""
from __future__ import annotations

from pathlib import Path

# --- Paths -----------------------------------------------------------------
CODE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CODE_DIR.parent
DATASET_DIR = REPO_ROOT / "dataset"
MEDIA_DIR = DATASET_DIR / "media"
BRIEFS_DIR = DATASET_DIR / "campaign_briefs"

REQUESTS_CSV = DATASET_DIR / "marketing_requests.csv"
SAMPLE_REQUESTS_CSV = DATASET_DIR / "sample_marketing_requests.csv"
SAMPLE_OUTPUT_CSV = DATASET_DIR / "sample_output.csv"
OUTPUT_TEMPLATE_CSV = DATASET_DIR / "output.csv"
OUTPUT_CSV = REPO_ROOT / "output.csv"  # submission file (generated, not versioned)

ENV_FILE = REPO_ROOT / ".env"  # loaded by llm_client; never read or printed elsewhere

CACHE_DIR = CODE_DIR / "cache"                 # versioned artifacts (creatives.json)
CREATIVES_CACHE = CACHE_DIR / "creatives.json"
RUNTIME_DIR = CODE_DIR / ".runtime"            # not versioned, not zipped
LLM_CACHE_DIR = RUNTIME_DIR / "llm_cache"
USAGE_LOG = RUNTIME_DIR / "usage_log.jsonl"
TRACES_DIR = CODE_DIR / "traces"               # scored agent traces (go into code.zip)
SAMPLE_TRACES_DIR = RUNTIME_DIR / "sample_traces"
EVAL_DIR = CODE_DIR / "evaluation"
PROMPTS_DIR = CODE_DIR / "prompts"

SQLITE_FILES = {
    "case_scopes": DATASET_DIR / "case_scopes.sqlite",
    "ad_limits": DATASET_DIR / "ad_limits.sqlite",
    "ads": DATASET_DIR / "ads.sqlite",
    "delivery_report": DATASET_DIR / "delivery_report.sqlite",
    "outcome_reports": DATASET_DIR / "outcome_reports.sqlite",
    "secondary_reports": DATASET_DIR / "secondary_reports.sqlite",
    "ab_tests": DATASET_DIR / "ab_tests.sqlite",
    "video_segment_metrics": DATASET_DIR / "video_segment_metrics.sqlite",
}

OUTPUT_COLUMNS = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]

# --- Models (quota is per model: rotate along the chain on 429) -------------
MODEL_CHAINS: dict[str, list[str]] = {
    "planner": ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"],
    "parser": ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"],
    "inspector": ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.1-flash-lite"],
    "judge": ["gemini-3.6-flash", "gemini-3.7-flash"],
}
# Known-bad IDs for this key (404 / permanent 429). Never used.
BLOCKED_MODELS = {"gemini-omni-flash-preview"}
BLOCKED_MODEL_PREFIXES = ("gemini-2.5-",)

# Gemini 3 docs recommend keeping temperature at its default (1.0); lowering it
# can cause looping or degraded reasoning. Reproducibility comes from the disk
# cache instead. None = do not send the parameter.
TEMPERATURE: float | None = None
THINKING_LEVEL: dict[str, str] = {
    "planner": "low",
    "parser": "low",
    "inspector": "low",
    "judge": "low",
}
MAX_OUTPUT_TOKENS: dict[str, int] = {
    "planner": 4096,
    "parser": 1024,
    "inspector": 4096,
    "judge": 1024,
}

# --- Call policy ------------------------------------------------------------
REQUEST_TIMEOUT_S = 60
MAX_RETRIES_PER_MODEL = 3          # transient errors / per-minute 429 before rotating
MAX_RETRY_SLEEP_S = 65             # cap on a server-suggested retry delay
BACKOFF_BASE_S = 2.0

# --- Graph limits -----------------------------------------------------------
MAX_REPAIRS = 2
MAX_EXTRA_EVIDENCE = 1
MAX_LLM_CALLS_PER_CASE = 4         # parse fallback 1 + plan 1 + repairs 2

# --- Pricing (USD per 1M tokens, paid-tier list price) ----------------------
# Used only to ESTIMATE cost in usage_report.md (the run uses the free tier).
# None = price not verified; the report marks the estimate as unavailable.
PRICING_PER_MTOK: dict[str, dict[str, float | None]] = {
    "gemini-3.8-flash": {"input": 0.75, "output": 3.75},   # introductory price to 2026-12-31
    "gemini-3.1-flash-lite": {"input": 0.25, "output": 1.50},
    "gemini-3.5-flash-lite": {"input": 0.15, "output": 1.25},
    "gemini-3.5-flash": {"input": None, "output": None},
    "gemini-3.7-flash": {"input": 0.75, "output": 3.75},  # introductory price to 2026-12-31
    "gemini-3.6-flash": {"input": 0.75, "output": 3.75},  # introductory price to 2026-12-31
}

# Daily quota resets at midnight Pacific (03:00 Bogota).
QUOTA_RESET_TZ = "America/Los_Angeles"
