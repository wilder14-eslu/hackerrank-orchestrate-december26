"""Merge the planner's text layer with the deterministic columns."""
from __future__ import annotations

from typing import Any

from agent.planner import PlanText
from tools.evidence import Evidence
from tools.metrics import PairMetrics
from tools.optimizer import Plan, money
from tools.output_builder import (allocations_json, baseline_evidence_refs, decision_metrics,
                                  proposed_fields, test_feasibility)
from tools.parse_request import ParsedRequest
from tools.verify import allowed_source_ids


def assemble_row(ev: Evidence, parsed: ParsedRequest, metrics: list[PairMetrics], plan: Plan,
                 text: PlanText) -> dict[str, Any]:
    feas = test_feasibility(parsed, plan, ev)
    comps: list[dict] = []
    visible_tests = {a["comparison_id"] for a in ev.ab_tests}
    for c in text.analyzed_comparisons:
        if c.comparison_id not in visible_tests:
            continue  # no completed test with that ID is visible at as_of; never report an invented one
        comps.append({"status": "analyzed", "comparison_id": c.comparison_id, "arms": c.arms,
                      "varied": c.varied, "held_fixed": c.held_fixed, "finding": c.finding})
    for c in text.proposed_comparisons:
        entry = {"status": "proposed", "comparison_id": None, "arms": c.arms, "varied": c.varied,
                 "held_fixed": c.held_fixed, "decision_rule": c.decision_rule}
        if feas:
            entry.update(proposed_fields(feas))
        comps.append(entry)

    refs: list[dict] = []
    seen: set[str] = set()
    allowed = allowed_source_ids(ev)
    for r in text.evidence_refs:
        if r.source_id not in allowed:
            continue  # e.g. a pack section name; real records are added from the baseline below
        if r.source_id not in seen:
            seen.add(r.source_id)
            refs.append({"source_id": r.source_id, "detail": r.detail})
    for r in baseline_evidence_refs(ev, parsed, plan):  # make sure allocation sources are cited
        if r["source_id"] not in seen:
            seen.add(r["source_id"])
            refs.append(r)

    creatives = []
    for cr in text.creative_recommendations:
        item = {"ad_variant_id": cr.ad_variant_id, "element": cr.element,
                "proposed_change": cr.proposed_change}
        if cr.reference:
            item["reference"] = cr.reference
        item["reason"] = cr.reason
        if cr.source_id:
            item["source_id"] = cr.source_id
            if cr.source_id not in seen:
                seen.add(cr.source_id)
                refs.append({"source_id": cr.source_id,
                             "detail": f"Creative evidence for the {cr.element} recommendation."})
        creatives.append(item)

    return {
        "case_id": ev.case_id,
        "allocations_json": allocations_json(plan),
        "unallocated_budget_usd": money(plan.unallocated_usd),
        "decision_metrics_json": decision_metrics(ev, metrics),
        "creative_recommendations_json": creatives,
        "comparisons_json": comps,
        "evidence_refs_json": refs,
        "rationale": " ".join(text.rationale.split()),
    }
