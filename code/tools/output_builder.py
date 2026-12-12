"""Deterministic parts of the output row, the Evidence Pack and the safe fallback.

Numbers in allocations_json, unallocated_budget_usd, decision_metrics_json, the
arm results of analyzed comparisons and the test-feasibility fields are always
produced here, never by the LLM.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from typing import Any

from tools.evidence import Evidence
from tools.metrics import PairMetrics, compare
from tools.optimizer import Plan, money
from tools.parse_request import ParsedRequest


def _metric_status(status: str) -> str:
    return status if status in ("confirmed", "pending", "unavailable") else "unavailable"


def decision_metrics(ev: Evidence, metrics: list[PairMetrics]) -> list[dict]:
    rows = []
    for m in metrics:
        if ev.ads.get(m.ad_id, {}).get("ad_source") != "campaign":
            continue
        rows.append({
            "ad_variant_id": m.ad_id,
            "scope": {"scope_id": m.scope_id},
            "primary": {"name": m.primary_name, "value": m.primary_value, "unit": m.primary_unit,
                        "status": _metric_status(m.primary_status)},
            "secondary": {"name": m.secondary_name, "value": m.secondary_value, "unit": "percent",
                          "status": _metric_status(m.secondary_status), "operator": m.operator,
                          "limit": money(m.limit), "meets_limit": m.meets_limit,
                          "numerator": m.secondary_numerator, "denominator": m.secondary_denominator},
            "spend_usd": money(m.spend_usd),
            "qualifying_outcomes": m.outcomes,
        })
    return rows


def allocations_json(plan: Plan) -> list[dict]:
    return [{"ad_variant_id": a.ad_id, "scope": {"scope_id": a.scope_id},
             "allocation_usd": money(a.amount_usd)} for a in plan.allocations]


def arm_results(ev: Evidence, parsed: ParsedRequest) -> list[dict]:
    """Pooled per-arm metrics for every completed comparison visible at as_of."""
    out_by = {(o["delivery_id"], o["event"]): o for o in ev.outcomes}
    sec_by = {(s["delivery_id"], s["metric"]): s for s in ev.secondary}
    dels = {d["delivery_id"]: d for d in ev.deliveries}
    comps: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for row in ev.ab_tests:
        comps[row["comparison_id"]][row["arm_id"]].append(row)
    result = []
    for cid in sorted(comps):
        arms = []
        for arm_id in sorted(comps[cid]):
            rows = comps[cid][arm_id]
            d_ids = [r["delivery_id"] for r in rows]
            spend = sum(dels[d]["spend_usd"] for d in d_ids if d in dels)
            counts = [out_by.get((d, parsed.success_event)) for d in d_ids]
            pending_p = any(c is None or c["count"] is None for c in counts)
            outcomes = None if pending_p else sum(c["count"] for c in counts)
            secs = [sec_by.get((d, parsed.secondary_metric)) for d in d_ids]
            pending_s = any(s is None or s["numerator"] is None for s in secs)
            num = None if pending_s else sum(s["numerator"] for s in secs)
            den = None if pending_s else sum(s["denominator"] for s in secs)
            rate = round(100 * num / den, 2) if (num is not None and den) else None
            ads = sorted({dels[d]["ad_id"] for d in d_ids if d in dels})
            scopes = sorted({dels[d]["scope_id"] for d in d_ids if d in dels})
            arms.append({
                "arm_id": arm_id, "deliveries": d_ids, "ad_ids": ads, "scope_ids": scopes,
                "spend_usd": money(spend), "qualifying_outcomes": outcomes,
                "cost_per_outcome": round(spend / outcomes, 2) if outcomes else None,
                "primary_status": "pending" if pending_p else "confirmed",
                "secondary_value": rate, "secondary_numerator": num, "secondary_denominator": den,
                "secondary_status": "pending" if pending_s else ("confirmed" if den else "unavailable"),
                "meets_limit": compare(rate, parsed.operator, parsed.limit_pct) if rate is not None else None,
                "changed_element": rows[0]["changed_element"], "held_fixed_text": rows[0]["held_fixed"],
                "assignment_method": rows[0]["assignment_method"],
                "outcome_reports": [c["report_id"] for c in counts if c],
                "secondary_reports": [s["report_id"] for s in secs if s],
            })
        result.append({"comparison_id": cid, "arms": arms})
    return result


def test_feasibility(parsed: ParsedRequest, plan: Plan, ev: Evidence | None = None) -> dict | None:
    """Cost and feasibility of a proposed test, from the request or a signed test quote."""
    available = float(plan.unallocated_usd)
    if parsed.test_cost:
        tc = parsed.test_cost
        cost = tc["per_arm"] * tc["arms"] + tc["fee"]
        per_arm_affordable = math.floor(max(available - tc["fee"], 0) / tc["arms"] * 100) / 100
        return {"estimated_cost_usd": money(cost), "available_for_test_usd": money(available),
                "fits_budget": available + 1e-9 >= cost,
                "per_arm_minimum_usd": money(tc["per_arm"]), "one_time_fee_usd": money(tc["fee"]),
                "affordable_per_arm_usd": money(per_arm_affordable),
                "shortfall_usd": money(max(cost - available, 0))}
    if ev is None:
        return None
    from tools.test_terms import parse_test_terms
    options = parse_test_terms(ev)
    if not options:
        return None
    for o in options:
        if o["estimated_cost_usd"] is not None:
            o["fits_budget"] = available + 1e-9 >= o["estimated_cost_usd"]
    ok = [o for o in options if o.get("enough_people", True) and o.get("fits_deadline", True)
          and o.get("fits_budget", True)]
    best = max(ok, key=lambda o: (o.get("needed_per_arm") or 0)) if ok else options[0]
    out = {"estimated_cost_usd": money(best["estimated_cost_usd"]) if best["estimated_cost_usd"] is not None else None,
           "available_for_test_usd": money(available), "fits_budget": best.get("fits_budget"),
           "shortfall_usd": money(max((best["estimated_cost_usd"] or 0) - available, 0))}
    for k in ("fits_deadline", "result_date", "deadline", "needed_per_arm", "available_per_arm",
              "delivery_days", "review_days", "start_date", "option", "limit_id"):
        if best.get(k) is not None:
            out[k] = best[k]
    out["options"] = options
    return out


def proposed_fields(feas: dict) -> dict:
    keys = ("estimated_cost_usd", "available_for_test_usd", "fits_budget", "fits_deadline", "result_date",
            "needed_per_arm", "available_per_arm", "option")
    out = {k: feas[k] for k in keys if feas.get(k) is not None}
    if feas.get("shortfall_usd"):
        out["shortfall_usd"] = feas["shortfall_usd"]
        if feas.get("affordable_per_arm_usd") is not None:
            out["affordable_per_arm_usd"] = feas["affordable_per_arm_usd"]
    return out


def _fmt_money(x: float | None) -> str:
    if x is None:
        return "n/a"
    return f"${money(x)}"


def analyzed_comparisons_fallback(arms: list[dict], parsed: ParsedRequest) -> list[dict]:
    out = []
    for comp in arms:
        parts = []
        for a in comp["arms"]:
            sec = f"{a['secondary_value']}%" if a["secondary_value"] is not None else a["secondary_status"]
            parts.append(f"{a['arm_id']} ({', '.join(a['ad_ids'])}): {_fmt_money(a['spend_usd'])} spend, "
                         f"{a['qualifying_outcomes'] if a['qualifying_outcomes'] is not None else 'pending'} "
                         f"qualifying outcomes, cost per outcome {_fmt_money(a['cost_per_outcome'])}, "
                         f"{parsed.secondary_metric} {sec}")
        out.append({"status": "analyzed", "comparison_id": comp["comparison_id"],
                    "arms": [a["arm_id"] for a in comp["arms"]],
                    "varied": [comp["arms"][0]["changed_element"]],
                    "held_fixed": [comp["arms"][0]["held_fixed_text"]],
                    "finding": "; ".join(parts) + "."})
    return out


def baseline_evidence_refs(ev: Evidence, parsed: ParsedRequest, plan: Plan) -> list[dict]:
    """Deterministic citations with factual details for every record behind the plan."""
    refs = [{"source_id": ev.case_id,
             "detail": f"Budget ${money(parsed.budget_usd)}, objective {parsed.objective}, "
                       f"{parsed.secondary_metric} {parsed.operator} {money(parsed.limit_pct)}%."}]
    seen = {ev.case_id}

    def add(sid: str, detail: str) -> None:
        if sid and sid not in seen:
            seen.add(sid)
            refs.append({"source_id": sid, "detail": detail})

    scopes = {s["scope_id"]: s for s in ev.scopes}
    for s in ev.scopes:
        where = ", ".join(x for x in (s["country"], s["region"], s["audience"], s["channel"]) if x)
        cap = f"cap ${money(s['max_spend_usd'])}" if s["max_spend_usd"] is not None else "no cap"
        add(s["scope_id"], f"{where}: {'eligible' if s['eligible'] == 1 else 'not eligible'}, {cap}.")
    for lim in ev.limit_history:
        if lim.get("status") == "effective":
            parts = []
            if lim["max_spend_usd"] is not None:
                parts.append(f"max ${money(lim['max_spend_usd'])}")
            if lim["remaining_capacity"] is not None:
                parts.append(f"remaining capacity {lim['remaining_capacity']} units")
            add(lim["limit_id"], f"Effective {lim['effective_on']} limit for {lim['ad_id']} in {lim['scope_id']}: "
                                 f"{', '.join(parts)}.")
    dels = {d["delivery_id"]: d for d in ev.deliveries}
    for o in ev.outcomes:
        if o["event"] != parsed.success_event or o["delivery_id"] not in dels:
            continue
        d = dels[o["delivery_id"]]
        val = f"{o['count']} qualifying outcomes" if o["count"] is not None else f"pending until {o['settles_on']}"
        add(o["report_id"], f"{d['ad_id']} in {d['scope_id']} ({o['delivery_id']}): {val}, reported {o['reported_on']}.")
    for x in ev.secondary:
        if x["metric"] != parsed.secondary_metric or x["delivery_id"] not in dels:
            continue
        d = dels[x["delivery_id"]]
        val = (f"{x['numerator']} of {x['denominator']} reviewed" if x["numerator"] is not None
               else f"pending until {x['settles_on']} ({x['denominator']} under review)")
        add(x["report_id"], f"{d['ad_id']} in {d['scope_id']} {parsed.secondary_metric}: {val}.")
    for a in plan.allocations:
        for did in a.sources:
            if did in dels:
                d = dels[did]
                add(did, f"{d['ad_id']} ran in {d['scope_id']} on {d['delivery_date']}: ${money(d['spend_usd'])} spend, "
                         f"{d['impressions']} impressions, {d['clicks']} clicks.")
    for cid in sorted({a["comparison_id"] for a in ev.ab_tests}):
        add(cid, f"Completed comparison {cid} visible at as_of.")
    return refs


def fallback_row(ev: Evidence, parsed: ParsedRequest, metrics: list[PairMetrics], plan: Plan,
                 reason: str) -> dict[str, Any]:
    arms = arm_results(ev, parsed)
    comps = analyzed_comparisons_fallback(arms, parsed)
    feas = test_feasibility(parsed, plan, ev)
    if feas:
        comps.append({"status": "proposed", "comparison_id": None,
                      "arms": ["current creative", "single-element variant"],
                      "varied": ["one creative element"], "held_fixed": ["audience", "placement", "offer", "CTA"],
                      "decision_rule": f"Switch only if the variant lowers cost per qualifying outcome and "
                                       f"{parsed.secondary_metric} stays {parsed.operator} {money(parsed.limit_pct)}%.",
                      **proposed_fields(feas)})
    funded = ", ".join(f"{a.ad_id} in {a.scope_id} (${money(a.amount_usd)})" for a in plan.allocations) or "nothing"
    rationale = (f"Funded {funded}; ${money(plan.unallocated_usd)} stays unallocated. Only eligible scopes with "
                 f"confirmed results that meet {parsed.secondary_metric} {parsed.operator} "
                 f"{money(parsed.limit_pct)}% were funded, capped by scope, ad and budget limits.")
    return {
        "case_id": ev.case_id,
        "allocations_json": allocations_json(plan),
        "unallocated_budget_usd": money(plan.unallocated_usd),
        "decision_metrics_json": decision_metrics(ev, metrics),
        "creative_recommendations_json": [],
        "comparisons_json": comps,
        "evidence_refs_json": baseline_evidence_refs(ev, parsed, plan),
        "rationale": rationale,
        "_fallback_reason": reason,
    }


def to_csv_row(row: dict[str, Any]) -> dict[str, str]:
    def dump(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    return {
        "case_id": row["case_id"],
        "allocations_json": dump(row["allocations_json"]),
        "unallocated_budget_usd": str(money(row["unallocated_budget_usd"])),
        "decision_metrics_json": dump(row["decision_metrics_json"]),
        "creative_recommendations_json": dump(row["creative_recommendations_json"]),
        "comparisons_json": dump(row["comparisons_json"]),
        "evidence_refs_json": dump(row["evidence_refs_json"]),
        "rationale": " ".join(str(row["rationale"]).split()),
    }
