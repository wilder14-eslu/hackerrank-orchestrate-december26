r"""Generate output.csv: one plan per request, through the per-case LangGraph.

Repo root, PowerShell:
    .\.venv\Scripts\python code\main.py                 # 500 scored requests -> output.csv
    .\.venv\Scripts\python code\main.py --samples       # 37 samples -> code/.runtime/sample_output.csv
    .\.venv\Scripts\python code\main.py --cases case_36 case_37 --workers 1

Resumable: a case whose trace has status llm_ok and the current prompt version is
skipped. output.csv is pre-filled with deterministic fallback rows, then each case
row is replaced as soon as it finishes, so the file always has every case_id.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import config  # noqa: E402
from agent.graph import build_graph, pack_digest, run_case  # noqa: E402
from agent.planner import PROMPT_VERSION  # noqa: E402
from llm_client import LLMClient, summarize_usage  # noqa: E402
from tools.evidence import load_evidence, load_requests  # noqa: E402
from tools.metrics import compute_pair_metrics  # noqa: E402
from tools.optimizer import optimize  # noqa: E402
from tools.output_builder import fallback_row, to_csv_row  # noqa: E402
from tools.parse_request import parse_request  # noqa: E402

_lock = threading.Lock()


def deterministic_fallback(req: dict) -> dict:
    parsed = parse_request(req)
    ev = load_evidence(req, parsed.reference_deliveries)
    mets = compute_pair_metrics(ev, parsed.unit_values)
    plan = optimize(ev, mets, parsed)
    return fallback_row(ev, parsed, mets, plan, "pre-filled before the LLM run")


def write_csv(path: Path, rows: dict[str, dict], order: list[str]) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=config.OUTPUT_COLUMNS, lineterminator="\n")
        w.writeheader()
        for cid in order:
            w.writerow(to_csv_row(rows[cid]))
    # Windows: the target can be briefly locked (editor preview, antivirus, indexer).
    for attempt in range(20):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            time.sleep(0.5 * (attempt + 1))
    raise PermissionError(f"could not replace {path}; close any program that has it open")


def trace_ok(path: Path) -> bool:
    if not path.exists():
        return False
    t = json.loads(path.read_text(encoding="utf-8"))
    return t.get("status") == "llm_ok" and t.get("prompt_version") == PROMPT_VERSION


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", action="store_true", help="run the 37 sample requests")
    ap.add_argument("--cases", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-llm", action="store_true", help="deterministic fallback rows only")
    ap.add_argument("--rerun", action="store_true", help="ignore existing llm_ok traces")
    args = ap.parse_args()

    if args.samples:
        reqs = load_requests(config.SAMPLE_REQUESTS_CSV)
        out_csv = config.RUNTIME_DIR / "sample_output.csv"
        traces = config.SAMPLE_TRACES_DIR
    else:
        reqs = load_requests(config.REQUESTS_CSV)
        out_csv = config.OUTPUT_CSV
        traces = config.TRACES_DIR
    traces.mkdir(parents=True, exist_ok=True)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    order = [r["case_id"] for r in reqs]

    # 1) pre-fill every row (keep LLM rows from previous runs)
    rows: dict[str, dict] = {}
    for r in reqs:
        tp = traces / f"{r['case_id']}.json"
        if tp.exists():
            t = json.loads(tp.read_text(encoding="utf-8"))
            if t.get("row"):
                rows[r["case_id"]] = t["row"]
                continue
        rows[r["case_id"]] = deterministic_fallback(r)
    write_csv(out_csv, rows, order)
    if args.no_llm:
        print(f"Wrote {len(rows)} deterministic rows to {out_csv}")
        return 0

    todo = [r for r in reqs if (args.cases is None or r["case_id"] in args.cases)]
    if not args.rerun:
        todo = [r for r in todo if not trace_ok(traces / f"{r['case_id']}.json")]
    if args.limit:
        todo = todo[: args.limit]
    print(f"{len(reqs)} requests, {len(todo)} to run, workers={args.workers}")

    client = LLMClient()
    graph = build_graph(client)
    counts = {"llm_ok": 0, "fallback": 0, "error": 0}
    t0 = time.time()

    def work(req: dict):
        st = run_case(graph, req)
        trace = {
            "case_id": req["case_id"], "status": st.status, "fallback_reason": st.fallback_reason,
            "prompt_version": PROMPT_VERSION, "llm_calls": st.llm_calls, "repairs": st.repairs,
            "extra_evidence_used": st.extra_evidence_used, "pack_digest": pack_digest(st.pack or {}),
            "parsed": st.parsed.as_dict() if st.parsed else None,
            "plan": st.plan.as_dict() if st.plan else None,
            "plan_text": st.plan_text, "final_errors": st.errors, "steps": st.steps, "row": st.row,
            "request": req,
        }
        (traces / f"{req['case_id']}.json").write_text(
            json.dumps(trace, ensure_ascii=False, indent=1, default=str), encoding="utf-8", newline="\n")
        return req["case_id"], st

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(work, r): r["case_id"] for r in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            cid = futs[fut]
            try:
                cid, st = fut.result()
                counts[st.status if st.status in counts else "error"] += 1
                with _lock:
                    rows[cid] = st.row
                    write_csv(out_csv, rows, order)
                tag = st.status if st.status == "llm_ok" else f"fallback ({st.fallback_reason})"
                print(f"[{i}/{len(todo)}] {cid}: {tag} calls={st.llm_calls} repairs={st.repairs}")
            except Exception as exc:  # noqa: BLE001 - keep the run going, row stays pre-filled
                counts["error"] += 1
                print(f"[{i}/{len(todo)}] {cid}: ERROR {type(exc).__name__}: {exc}")

    summary = {"requests": len(reqs), "ran": len(todo), **counts,
               "elapsed_s": round(time.time() - t0, 1), "usage_by_model": summarize_usage(),
               "output": str(out_csv)}
    (config.RUNTIME_DIR / ("run_summary_samples.json" if args.samples else "run_summary.json")).write_text(
        json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
