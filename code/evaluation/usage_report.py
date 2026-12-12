r"""Token usage and cost report for the run that produced output.csv.

Built from the scored traces in code/traces/ (each plan step records the model,
input/output tokens and whether it was served from the disk cache), plus the
Creative Inspector entries used by those cases.

    .\.venv\Scripts\python code\evaluation\usage_report.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import config  # noqa: E402


def cost(model: str, tin: int, tout: int) -> float | None:
    p = config.PRICING_PER_MTOK.get(model)
    if not p or p["input"] is None or p["output"] is None:
        return None
    return tin / 1e6 * p["input"] + tout / 1e6 * p["output"]


def main() -> int:
    reqs = [r["case_id"] for r in csv.DictReader(config.REQUESTS_CSV.open(encoding="utf-8"))]
    per = defaultdict(lambda: {"calls": 0, "cached": 0, "in": 0, "out": 0, "role": set()})
    status = defaultdict(int)
    for cid in reqs:
        tp = config.TRACES_DIR / f"{cid}.json"
        if not tp.exists():
            status["no_trace (deterministic pre-fill)"] += 1
            continue
        t = json.loads(tp.read_text(encoding="utf-8"))
        status[t.get("status", "unknown")] += 1
        for s in t.get("steps", []):
            if s.get("node") == "plan" and s.get("model"):
                d = per[s["model"]]
                d["calls"] += 1
                d["cached"] += bool(s.get("cached"))
                d["in"] += s.get("input_tokens", 0)
                d["out"] += s.get("output_tokens", 0)
                d["role"].add("planner")
    if config.CREATIVES_CACHE.exists():
        # inspector tokens are in the usage log (one call per media file, cached afterwards)
        if config.USAGE_LOG.exists():
            seen = set()
            for line in config.USAGE_LOG.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                if r.get("role") == "inspector" and r.get("status") == "ok" and not r.get("cached") \
                        and r.get("tag") not in seen:
                    seen.add(r.get("tag"))
                    d = per[r["model"]]
                    d["calls"] += 1
                    d["in"] += r.get("input_tokens", 0)
                    d["out"] += r.get("output_tokens", 0)
                    d["role"].add("creative inspector (offline, once)")

    n = len(reqs)
    tot_in = sum(d["in"] for d in per.values())
    tot_out = sum(d["out"] for d in per.values())
    tot_calls = sum(d["calls"] for d in per.values())
    costs = [cost(m, d["in"], d["out"]) for m, d in per.items()]
    known = [c for c in costs if c is not None]
    lines = ["# Token usage and cost report", "",
             "Run: the full 500-request run that produced the submitted `output.csv` "
             "(`python code/main.py`). Provider: Google Gemini API (AI Studio, free tier). "
             "Source: per-case traces in `traces/` plus the one-off Creative Inspector calls.", "",
             f"- Requests in the run: {n}",
             f"- Case outcomes: " + ", ".join(f"{k} {v}" for k, v in sorted(status.items())),
             f"- Model calls: {tot_calls} (of which served from the disk cache: {sum(d['cached'] for d in per.values())})",
             f"- Input tokens: {tot_in:,}; output tokens (incl. thinking): {tot_out:,}; total: {tot_in + tot_out:,}",
             f"- Average tokens per request: {(tot_in + tot_out) / n:,.0f}",
             f"- Estimated cost at paid-tier list prices: "
             + (f"${sum(known):.4f} total, ${sum(known) / n:.6f} per request" if known else "unavailable")
             + ("" if len(known) == len(costs) else " (models without a verified price are excluded; see table)"),
             "- Actual cost billed: $0 (free tier).", "",
             "| Provider | Model | Role | Calls | Cached | Input tokens | Output tokens | Est. cost (USD) |",
             "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for m, d in sorted(per.items()):
        c = cost(m, d["in"], d["out"])
        lines.append(f"| Google | {m} | {', '.join(sorted(d['role']))} | {d['calls']} | {d['cached']} | "
                     f"{d['in']:,} | {d['out']:,} | {'n/a' if c is None else f'{c:.4f}'} |")
    lines.append(f"| | **Total** | | {tot_calls} | {sum(d['cached'] for d in per.values())} | {tot_in:,} | "
                 f"{tot_out:,} | {sum(known):.4f} |")
    lines += ["", "Notes: deterministic nodes (parsing, evidence, optimizer, verifier, fallback) make 0 model "
              "calls. Cached calls reuse the stored response of an identical prompt and cost nothing; their "
              "token counts are those of the original call. Prices: `code/config.py` (PRICING_PER_MTOK)."]
    (config.EVAL_DIR / "usage_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
