r"""Three-layer evaluator (outside the agent graph).

Layer 1  deterministic checks on every scored case, recomputed INDEPENDENTLY from
         the raw SQLite files (does not import the agent's metrics/optimizer).
Layer 2  comparison with dataset/sample_output.csv on the 37 sample requests.
Layer 3  LLM-as-judge on a sample of scored cases (judge chain in config.py).

Writes code/evaluation/evaluation.md (one verdict per scored case_id).

    .\.venv\Scripts\python code\evaluation\evaluate.py               # layers 1+2+3
    .\.venv\Scripts\python code\evaluation\evaluate.py --judge 0     # no LLM
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pydantic import BaseModel, Field  # noqa: E402

import config  # noqa: E402

csv.field_size_limit(10**8)


# ---------------------------------------------------------------- raw data
def _rows(db: str, sql: str, *args) -> list[dict]:
    conn = sqlite3.connect(f"file:{config.SQLITE_FILES[db].as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    out = [dict(r) for r in conn.execute(sql, args)]
    conn.close()
    return out


class Raw:
    def __init__(self) -> None:
        self.scopes = {r["scope_id"]: r for r in _rows("case_scopes", "SELECT * FROM case_scopes")}
        self.ads = {r["ad_id"]: r for r in _rows("ads", "SELECT * FROM ads")}
        self.deliveries = _rows("delivery_report", "SELECT * FROM delivery_report")
        self.outcomes = _rows("outcome_reports", "SELECT * FROM outcome_reports")
        self.secondary = _rows("secondary_reports", "SELECT * FROM secondary_reports")
        self.limits = _rows("ad_limits", "SELECT * FROM ad_limits")
        self.ab = _rows("ab_tests", "SELECT * FROM ab_tests")
        self.segments = _rows("video_segment_metrics", "SELECT * FROM video_segment_metrics")
        self.dates: dict[str, str] = {}
        for t, key, col in ((self.outcomes, "report_id", "reported_on"),
                            (self.secondary, "report_id", "reported_on"),
                            (self.limits, "limit_id", "reported_on"),
                            (self.ab, "comparison_id", "reported_on"),
                            (self.segments, "segment_report_id", "reported_on"),
                            (self.deliveries, "delivery_id", "delivery_date")):
            for r in t:
                self.dates[r[key]] = max(self.dates.get(r[key], ""), r[col])
        self.known = set(self.dates) | set(self.scopes) | set(self.ads)

    def pair_metrics(self, case: dict, ad_id: str, scope_id: str) -> dict:
        as_of = case["as_of"]
        dels = [d for d in self.deliveries if d["ad_id"] == ad_id and d["scope_id"] == scope_id
                and d["delivery_date"] <= as_of]
        spend = sum(d["spend_usd"] for d in dels)

        def latest(rows, did, key, name):
            cands = [r for r in rows if r["delivery_id"] == did and r[key] == name and r["reported_on"] <= as_of]
            return max(cands, key=lambda r: r["reported_on"]) if cands else None

        outs = [latest(self.outcomes, d["delivery_id"], "event", case["success_event"]) for d in dels]
        secs = [latest(self.secondary, d["delivery_id"], "metric", case["secondary_metric"]) for d in dels]
        confirmed_p = bool(dels) and all(o is not None and o["count"] is not None for o in outs)
        confirmed_s = bool(dels) and all(s is not None and s["numerator"] is not None for s in secs)
        n_out = sum(o["count"] for o in outs) if confirmed_p else None
        num = sum(s["numerator"] for s in secs) if confirmed_s else None
        den = sum(s["denominator"] for s in secs) if confirmed_s else None
        rate = 100 * num / den if confirmed_s and den else None
        lim = float(case["secondary_limit_pct"])
        meets = None if rate is None else (rate <= lim + 1e-9 if case["secondary_operator"] == "<=" else rate >= lim - 1e-9)
        return {"spend": spend, "outcomes": n_out, "cpo": spend / n_out if n_out else None,
                "rate": rate, "meets": meets, "primary_confirmed": confirmed_p}


# ---------------------------------------------------------------- layer 1
def check_case(raw: Raw, case: dict, row: dict, trace: dict | None) -> tuple[str, list[str], list[str]]:
    """Returns (verdict, problems, notes)."""
    problems, notes = [], []
    as_of = case["as_of"]
    try:
        cols = {k: json.loads(row[k]) for k in ("allocations_json", "decision_metrics_json",
                                                "creative_recommendations_json", "comparisons_json",
                                                "evidence_refs_json")}
        unalloc = float(row["unallocated_budget_usd"])
    except (ValueError, KeyError) as exc:
        return "FAIL", [f"unparseable row: {exc}"], notes
    for k, v in cols.items():
        if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
            problems.append(f"{k} is not an array of objects")

    # Decision
    budget = float(case["budget_usd"])
    total = sum(float(a["allocation_usd"]) for a in cols["allocations_json"])
    if abs(total + unalloc - budget) > 0.01:
        problems.append(f"allocations {total} + unallocated {unalloc} != budget {budget}")
    by_scope: Counter = Counter()
    for a in cols["allocations_json"]:
        sid, ad = a["scope"]["scope_id"], a["ad_variant_id"]
        sc = raw.scopes.get(sid)
        if not sc or sc["case_id"] != case["case_id"] or sc["eligible"] != 1:
            problems.append(f"{ad} funded in scope {sid} that is not an eligible scope of this case")
            continue
        if raw.ads.get(ad, {}).get("ad_source") != "campaign":
            problems.append(f"peer/unknown ad {ad} funded")
        by_scope[sid] += float(a["allocation_usd"])
        m = raw.pair_metrics(case, ad, sid)
        if not m["primary_confirmed"]:
            problems.append(f"{ad}/{sid} funded without a confirmed primary result at as_of")
        if m["meets"] is not True:
            problems.append(f"{ad}/{sid} funded but secondary {m['rate']} does not meet "
                            f"{case['secondary_operator']} {case['secondary_limit_pct']}")
        lims = [x for x in raw.limits if x["scope_id"] == sid and x["ad_id"] == ad
                and x["reported_on"] <= as_of and x["effective_on"] <= as_of]
        if lims:
            cur = max(lims, key=lambda x: (x["effective_on"], x["reported_on"], x["limit_id"]))
            if cur["max_spend_usd"] is not None and float(a["allocation_usd"]) > cur["max_spend_usd"] + 0.01:
                problems.append(f"{ad}/{sid} exceeds effective ad limit {cur['limit_id']}")
            if cur["remaining_capacity"] is not None and m["cpo"]:
                if float(a["allocation_usd"]) > cur["remaining_capacity"] * m["cpo"] + 0.01:
                    problems.append(f"{ad}/{sid} exceeds remaining capacity x CPO")
    for sid, amt in by_scope.items():
        cap = raw.scopes[sid]["max_spend_usd"]
        if cap is not None and amt > cap + 0.01:
            problems.append(f"scope {sid} total {amt} exceeds cap {cap}")

    # Reasoning: reported metrics vs independent recomputation
    for dm in cols["decision_metrics_json"]:
        m = raw.pair_metrics(case, dm["ad_variant_id"], dm["scope"]["scope_id"])
        sec = dm.get("secondary", {})
        if sec.get("status") == "confirmed" and m["rate"] is not None and sec.get("value") is not None:
            if abs(float(sec["value"]) - m["rate"]) > 0.06:
                problems.append(f"secondary for {dm['ad_variant_id']}/{dm['scope']['scope_id']} "
                                f"reported {sec['value']} vs recomputed {m['rate']:.2f}")
        pr = dm.get("primary", {})
        if case["objective"] == "cost_per_outcome" and pr.get("status") == "confirmed" and m["cpo"]:
            if abs(float(pr["value"]) - m["cpo"]) > 0.06:
                problems.append(f"CPO for {dm['ad_variant_id']}/{dm['scope']['scope_id']} reported "
                                f"{pr['value']} vs recomputed {m['cpo']:.2f}")

    # Evidence: cited IDs exist and were visible at as_of
    for r in cols["evidence_refs_json"]:
        sid = r.get("source_id")
        if sid == case["case_id"] or (isinstance(sid, str) and sid.startswith("media/")):
            continue
        if sid not in raw.known:
            problems.append(f"cites unknown source {sid}")
        elif raw.dates.get(sid) and raw.dates[sid] > as_of and not _also_visible(raw, sid, as_of):
            problems.append(f"cites {sid} dated after as_of {as_of}")
    for c in cols["comparisons_json"]:
        if c.get("status") == "proposed" and "estimated_cost_usd" in c:
            if bool(c.get("fits_budget")) != (float(c["available_for_test_usd"]) >= float(c["estimated_cost_usd"])):
                problems.append("proposed test fits_budget inconsistent with its cost and availability")
        if c.get("status") == "analyzed" and c.get("comparison_id") not in {a["comparison_id"] for a in raw.ab}:
            problems.append(f"analyzed comparison {c.get('comparison_id')} does not exist")
    if not str(row.get("rationale", "")).strip():
        problems.append("empty rationale")

    if trace:
        notes.append(f"status={trace.get('status')}, llm_calls={trace.get('llm_calls')}, "
                     f"repairs={trace.get('repairs')}")
        if trace.get("status") == "fallback":
            notes.append(f"fallback: {trace.get('fallback_reason')}")
    verdict = "FAIL" if problems else ("WARN" if trace and trace.get("status") == "fallback" else "PASS")
    return verdict, problems, notes


def _also_visible(raw: Raw, sid: str, as_of: str) -> bool:
    """A report ID that has a visible version (same id) is fine; IDs are unique, so no."""
    return False


# ---------------------------------------------------------------- layer 2
def compare_samples(sample_rows: dict[str, dict]) -> dict:
    exp = {r["case_id"]: r for r in csv.DictReader(config.SAMPLE_OUTPUT_CSV.open(encoding="utf-8"))}
    res = {"cases": 0, "alloc_exact": 0, "unalloc_exact": 0, "evidence_recall": [], "comparison_id_recall": [],
           "per_case": {}}
    for cid, e in exp.items():
        g = sample_rows.get(cid)
        if not g:
            continue
        res["cases"] += 1
        ea = {(a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"])) for a in json.loads(e["allocations_json"])}
        ga = {(a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"])) for a in json.loads(g["allocations_json"])}
        res["alloc_exact"] += ea == ga
        res["unalloc_exact"] += abs(float(e["unallocated_budget_usd"]) - float(g["unallocated_budget_usd"])) < 0.01
        ee = {r["source_id"] for r in json.loads(e["evidence_refs_json"])}
        ge = {r["source_id"] for r in json.loads(g["evidence_refs_json"])}
        rec = len(ee & ge) / len(ee) if ee else 1.0
        res["evidence_recall"].append(rec)
        ec = {c.get("comparison_id") for c in json.loads(e["comparisons_json"]) if c.get("status") == "analyzed"}
        gc = {c.get("comparison_id") for c in json.loads(g["comparisons_json"]) if c.get("status") == "analyzed"}
        crec = len(ec & gc) / len(ec) if ec else 1.0
        res["comparison_id_recall"].append(crec)
        ep = any(c.get("status") == "proposed" for c in json.loads(e["comparisons_json"]))
        gp = any(c.get("status") == "proposed" for c in json.loads(g["comparisons_json"]))
        res["per_case"][cid] = {"alloc": ea == ga, "evidence_recall": round(rec, 2),
                                "analyzed_recall": round(crec, 2), "proposed_expected": ep, "proposed_given": gp}
    return res


# ---------------------------------------------------------------- layer 3
class JudgeVerdict(BaseModel):
    evidence_score: int = Field(ge=1, le=5)
    reasoning_score: int = Field(ge=1, le=5)
    decision_score: int = Field(ge=1, le=5)
    answers_question: bool
    verdict: str = Field(description="PASS or FAIL")
    reason: str = Field(description="one or two sentences")


JUDGE_SYSTEM = (
    "You are a strict reviewer of marketing budget plans. Judge only against the request, the "
    "evidence summary and the plan given. Score 1-5: evidence (right records, visible by as_of), "
    "reasoning (claims follow from the numbers; comparisons credit only what they isolate; proposed "
    "tests change one element and state a switch rule), decision (objective, eligibility, budget and "
    "secondary limit respected). Do not reward length. Do not recompute numbers yourself."
)


def judge_cases(case_ids: list[str], requests: dict, rows: dict, traces_dir: Path) -> dict[str, dict]:
    from llm_client import LLMClient, LLMOutputError, QuotaExhausted
    client = LLMClient()
    out = {}
    for cid in case_ids:
        tp = traces_dir / f"{cid}.json"
        trace = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else {}
        evidence = {"optimizer": (trace.get("plan") or {}).get("allocations"),
                    "rejected_candidates": [c for c in ((trace.get("plan") or {}).get("candidates") or [])
                                            if not c.get("fundable")][:12]}
        prompt = ("REQUEST:\n" + json.dumps(requests[cid], ensure_ascii=False) +
                  "\nEVIDENCE SUMMARY:\n" + json.dumps(evidence, ensure_ascii=False, default=str) +
                  "\nPLAN ROW:\n" + json.dumps(rows[cid], ensure_ascii=False))
        try:
            res = client.generate("judge", prompt, system=JUDGE_SYSTEM, response_model=JudgeVerdict,
                                  case_id=cid, call_tag="judge")
            out[cid] = res.parsed.model_dump() | {"model": res.model}
        except (QuotaExhausted, LLMOutputError) as exc:
            out[cid] = {"error": type(exc).__name__}
            if isinstance(exc, QuotaExhausted):
                break
    return out


# ---------------------------------------------------------------- report
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", type=int, default=30, help="number of scored cases for LLM-as-judge (0 = off)")
    ap.add_argument("--seed", type=int, default=26)
    args = ap.parse_args()

    raw = Raw()
    reqs = {r["case_id"]: r for r in csv.DictReader(config.REQUESTS_CSV.open(encoding="utf-8"))}
    rows = {r["case_id"]: r for r in csv.DictReader(config.OUTPUT_CSV.open(encoding="utf-8"))}
    header = next(csv.reader(config.OUTPUT_CSV.open(encoding="utf-8")))
    header_ok = header == config.OUTPUT_COLUMNS

    results = {}
    for cid, req in reqs.items():
        tp = config.TRACES_DIR / f"{cid}.json"
        trace = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else None
        if cid not in rows:
            results[cid] = ("FAIL", ["missing from output.csv"], [])
        else:
            results[cid] = check_case(raw, req, rows[cid], trace)

    sample_path = config.RUNTIME_DIR / "sample_output.csv"
    sample_cmp = None
    if sample_path.exists():
        sample_rows = {r["case_id"]: r for r in csv.DictReader(sample_path.open(encoding="utf-8"))}
        sample_cmp = compare_samples(sample_rows)

    judged = {}
    if args.judge:
        rng = random.Random(args.seed)
        pick = sorted(rng.sample(sorted(rows), min(args.judge, len(rows))))
        judged = judge_cases(pick, reqs, rows, config.TRACES_DIR)

    counts = Counter(v[0] for v in results.values())
    lines = ["# Evaluation report", "",
             "Evaluator: `code/evaluation/evaluate.py` (outside the agent graph). Layer 1 recomputes "
             "metrics independently from the raw SQLite files; layer 2 compares against the 37 worked "
             "samples; layer 3 is an LLM judge on a random sample. The judge shares the Gemini family "
             "with the planner (self-preference bias), so deterministic checks are the primary signal.", "",
             "## Summary", "",
             f"- Scored cases: {len(reqs)}; rows in output.csv: {len(rows)}; header matches contract: {header_ok}",
             f"- Layer 1 verdicts: PASS {counts['PASS']}, WARN {counts['WARN']} (deterministic fallback text), "
             f"FAIL {counts['FAIL']}"]
    if sample_cmp:
        n = sample_cmp["cases"] or 1
        lines += [f"- Layer 2 (samples): allocations exact {sample_cmp['alloc_exact']}/{n}, unallocated exact "
                  f"{sample_cmp['unalloc_exact']}/{n}, mean evidence recall "
                  f"{sum(sample_cmp['evidence_recall']) / n:.2f}, analyzed-comparison recall "
                  f"{sum(sample_cmp['comparison_id_recall']) / n:.2f}"]
    if judged:
        ok = [j for j in judged.values() if "verdict" in j]
        if ok:
            lines += [f"- Layer 3 (LLM judge, {len(ok)} cases): PASS {sum(j['verdict'].upper() == 'PASS' for j in ok)}, "
                      f"mean scores evidence {sum(j['evidence_score'] for j in ok) / len(ok):.2f}, reasoning "
                      f"{sum(j['reasoning_score'] for j in ok) / len(ok):.2f}, decision "
                      f"{sum(j['decision_score'] for j in ok) / len(ok):.2f}"]
    lines += ["", "## Checks per case", "",
              "Steps reviewed for every case: evidence (scopes of the case, citations exist and are visible at "
              "as_of), reasoning (primary and secondary metrics recomputed from raw reports; comparison IDs; "
              "test feasibility), decision (eligible scope, campaign ad, confirmed primary, secondary limit, "
              "scope cap, effective ad limit, capacity x CPO, budget sum).", "",
              "| case_id | verdict | reason | steps |", "| --- | --- | --- | --- |"]
    for cid in reqs:
        verdict, problems, notes = results[cid]
        j = judged.get(cid)
        jtxt = f" Judge: {j['verdict']} ({j['reason']})" if j and "verdict" in j else ""
        reason = "; ".join(problems) if problems else "All deterministic checks passed." + jtxt
        lines.append(f"| {cid} | {verdict} | {reason.replace('|', '/')} | {'; '.join(notes).replace('|', '/')} |")
    if sample_cmp:
        lines += ["", "## Sample comparison (layer 2)", "", "| case_id | allocation match | evidence recall | "
                  "analyzed recall | proposed test expected/given |", "| --- | --- | --- | --- | --- |"]
        for cid, v in sample_cmp["per_case"].items():
            lines.append(f"| {cid} | {v['alloc']} | {v['evidence_recall']} | {v['analyzed_recall']} | "
                         f"{v['proposed_expected']}/{v['proposed_given']} |")
    config.EVAL_DIR.mkdir(parents=True, exist_ok=True)
    (config.EVAL_DIR / "evaluation.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (config.RUNTIME_DIR / "evaluation_summary.json").write_text(json.dumps(
        {"layer1": dict(counts), "samples": {k: v for k, v in (sample_cmp or {}).items() if k != "per_case"},
         "judge": judged}, indent=1, default=str), encoding="utf-8")
    print("\n".join(lines[:12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
