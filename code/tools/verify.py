"""Deterministic verifier for a candidate output row. Returns explicit errors.

Errors go back to the planner for repair (max 2); if they persist the case
falls back to the deterministic row. 0 LLM calls.
"""
from __future__ import annotations

import re
from typing import Any

from tools.evidence import Evidence
from tools.optimizer import Plan, money
from tools.parse_request import ParsedRequest, verify_spans

JSON_COLS = ["allocations_json", "decision_metrics_json", "creative_recommendations_json",
             "comparisons_json", "evidence_refs_json"]
NUM_RE = re.compile(r"(\$\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?%)")


def allowed_source_ids(ev: Evidence) -> set[str]:
    hidden = {e["source_id"] for e in ev.excluded}
    visible = ev.source_ids() - hidden
    # a hidden later report of a visible record (same ID) cannot happen; keep visible IDs
    return visible | {ev.case_id}


def _numbers_in(obj: Any, acc: set[float]) -> None:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        acc.add(round(float(obj), 2))
    elif isinstance(obj, str):
        for tok in re.findall(r"\d[\d,]*(?:\.\d+)?", obj):
            try:
                acc.add(round(float(tok.replace(",", "")), 2))
            except ValueError:
                pass
    elif isinstance(obj, dict):
        for v in obj.values():
            _numbers_in(v, acc)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            _numbers_in(v, acc)


def grounded_numbers(pack: dict) -> set[float]:
    acc: set[float] = set()
    _numbers_in(pack, acc)
    more = set()
    for x in acc:  # accept natural roundings of grounded values
        more |= {round(x), round(x, 1), round(x, 2), float(int(x))}
    return acc | more


def ungrounded(text: str, allowed: set[float]) -> list[str]:
    bad = []
    for tok in NUM_RE.findall(text or ""):
        val = float(re.sub(r"[^\d.]", "", tok.replace(",", "")) or 0)
        if round(val, 2) not in allowed and round(val, 1) not in allowed and round(val) not in allowed:
            bad.append(tok.strip())
    return bad


def verify_row(row: dict, ev: Evidence, parsed: ParsedRequest, plan: Plan, pack: dict) -> list[str]:
    errors: list[str] = []
    for col in JSON_COLS:
        v = row.get(col)
        if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
            errors.append(f"{col} must be an array of objects")
    if errors:
        return errors

    # allocations must be exactly the optimizer's
    got = sorted((a["ad_variant_id"], a["scope"]["scope_id"], money(a["allocation_usd"]))
                 for a in row["allocations_json"])
    exp = sorted((a.ad_id, a.scope_id, money(a.amount_usd)) for a in plan.allocations)
    if got != exp:
        errors.append("allocations_json differs from the optimizer plan")
    total = sum(float(a["allocation_usd"]) for a in row["allocations_json"])
    if abs(total + float(row["unallocated_budget_usd"]) - parsed.budget_usd) > 0.01:
        errors.append("allocations + unallocated != budget")
    elig = {s["scope_id"]: s for s in ev.scopes if s["eligible"] == 1}
    for a in row["allocations_json"]:
        if a["scope"]["scope_id"] not in elig:
            errors.append(f"allocation to ineligible scope {a['scope']['scope_id']}")
        if ev.ads.get(a["ad_variant_id"], {}).get("ad_source") != "campaign":
            errors.append(f"allocation to peer/unknown ad {a['ad_variant_id']}")

    allowed = allowed_source_ids(ev)
    for r in row["evidence_refs_json"]:
        if r.get("source_id") not in allowed:
            errors.append(f"evidence_refs_json cites unknown or post-cutoff source_id {r.get('source_id')!r}")
        if not str(r.get("detail") or "").strip():
            errors.append(f"evidence ref {r.get('source_id')} has an empty detail")
    cited = {r.get("source_id") for r in row["evidence_refs_json"]}

    ab_ids = {a["comparison_id"] for a in ev.ab_tests}
    arm_ids = {(a["comparison_id"], a["arm_id"]) for a in ev.ab_tests}
    for c in row["comparisons_json"]:
        st = c.get("status")
        for key in ("arms", "varied", "held_fixed"):
            if not isinstance(c.get(key), list) or not all(isinstance(x, str) for x in c.get(key, [])):
                errors.append(f"comparison {c.get('comparison_id')}: {key} must be a list of strings")
        if st == "analyzed":
            if c.get("comparison_id") not in ab_ids:
                errors.append(f"analyzed comparison_id {c.get('comparison_id')!r} is not a visible completed test")
            for arm in c.get("arms", []):
                if (c.get("comparison_id"), arm) not in arm_ids:
                    errors.append(f"arm {arm!r} not in {c.get('comparison_id')}")
            if not str(c.get("finding") or "").strip():
                errors.append(f"analyzed comparison {c.get('comparison_id')} needs a finding")
        elif st == "proposed":
            if c.get("comparison_id") is not None:
                errors.append("proposed comparison must have comparison_id null")
            if not str(c.get("decision_rule") or "").strip():
                errors.append("proposed comparison needs a decision_rule")
        else:
            errors.append(f"comparison status must be analyzed or proposed, got {st!r}")

    for cr in row["creative_recommendations_json"]:
        ad = cr.get("ad_variant_id")
        if ad is not None and ev.ads.get(ad, {}).get("ad_source") != "campaign":
            errors.append(f"creative recommendation ad_variant_id {ad!r} must be a campaign ad or null")
        if not str(cr.get("element") or "").strip() or not str(cr.get("proposed_change") or "").strip():
            errors.append("creative recommendation needs element and proposed_change")
        sid = cr.get("source_id")
        if sid is not None and sid not in allowed:
            errors.append(f"creative recommendation cites unknown source_id {sid!r}")
        if cr.get("reference") and sid is not None and sid not in cited:
            errors.append(f"creative reference source {sid} must also appear in evidence_refs_json")

    if not str(row.get("rationale") or "").strip():
        errors.append("rationale is empty")

    # number grounding for LLM-written text
    nums = grounded_numbers(pack)
    texts = [("rationale", row.get("rationale", ""))]
    texts += [(f"finding {c.get('comparison_id')}", c.get("finding", "")) for c in row["comparisons_json"]]
    texts += [("decision_rule", c.get("decision_rule", "")) for c in row["comparisons_json"]]
    texts += [(f"evidence detail {r.get('source_id')}", r.get("detail", "")) for r in row["evidence_refs_json"]]
    texts += [("creative proposed_change", cr.get("proposed_change", "")) for cr in row["creative_recommendations_json"]]
    for where, text in texts:
        bad = ungrounded(str(text), nums)
        if bad:
            errors.append(f"{where}: numbers not found in the Evidence Pack: {', '.join(bad[:5])}")

    errors += verify_spans(parsed, parsed_question(ev))
    return errors


def parsed_question(ev: Evidence) -> str:
    return ev.request["question"]
