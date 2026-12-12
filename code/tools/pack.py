"""Evidence Pack: the only context the planner sees. Built deterministically."""
from __future__ import annotations

import json
from typing import Any

import config
from tools.derived import pair_derived, rankings, segment_derived
from tools.evidence import Evidence
from tools.metrics import PairMetrics
from tools.optimizer import Plan, money
from tools.output_builder import arm_results, decision_metrics, test_feasibility
from tools.parse_request import ParsedRequest


def load_creatives() -> dict[str, Any]:
    if config.CREATIVES_CACHE.exists():
        return json.loads(config.CREATIVES_CACHE.read_text(encoding="utf-8"))
    return {}


BRIEF_KEYS = ("summary", "first_frame_or_opening", "product_shown", "cta_shown", "offer_or_price",
              "duration_s", "status")


def creatives_for(ev: Evidence, cache: dict[str, Any]) -> list[dict]:
    """Full inspection for ads that ran in this case or are named in the question; short for the rest."""
    active = {d["ad_id"] for d in ev.deliveries} | set(ev.request.get("_mentioned_ads", []))
    active |= {a for a in ev.ads if a in ev.request.get("question", "")}
    out = []
    for ad in ev.ads.values():
        full = ad["ad_id"] in active
        paths = [x.strip() for x in (ad["media_path"] or "").splitlines() if x.strip()]
        kind = ("text_only" if not paths else "video" if paths[0].endswith(".mp4")
                else "carousel" if len(paths) > 1 else "image")
        out.append({
            "ad_id": ad["ad_id"], "ad_source": ad["ad_source"], "brand": ad["brand"],
            "ad_copy": ad["ad_copy"], "cta": ad["cta"], "media_type": kind,
            "media": [{"source_id": p, "card": i + 1 if kind == "carousel" else None,
                       "inspection": (_slim(cache.get(p)) if full else _brief(cache.get(p)))
                       or {"status": "not_inspected"}}
                      for i, p in enumerate(paths)],
        })
    return out


def _slim(entry: dict | None) -> dict | None:
    if not entry:
        return None
    return {k: v for k, v in entry.items() if k not in ("model", "prompt_version") and v not in ("", [], None)}


def _plan_summary(plan: Plan, region: dict[str, str]) -> str:
    if not plan.allocations:
        return (f"NOTHING is funded today: all ${money(plan.budget_usd)} stays unallocated. "
                "Do not describe any allocation as funded.")
    why = {"scope_room": "the placement cap", "ad_limit": "the ad's signed limit",
           "capacity_x_cpo": "the remaining capacity", "shared_cap": "the shared cap",
           "budget": "the remaining budget", "block_price": "the full block price"}
    parts = [f"${money(a.amount_usd)} to {a.ad_id} in {region.get(a.scope_id) or a.scope_id} ({a.scope_id}), "
             f"limited by {why.get(a.binding, a.binding)}" for a in plan.allocations]
    return f"Fund {'; '.join(parts)}. ${money(plan.unallocated_usd)} stays unallocated."


def _feas_with_note(feas: dict | None) -> dict | None:
    if not feas or "options" not in feas:
        return feas
    return dict(feas, note=("Signed test quote terms computed by the system. Propose the test on the option "
                            "shown first-level here; in the rationale say whether it fits the budget "
                            "(fits_budget) and whether both arms report by the deadline (result_date vs "
                            "deadline, fits_deadline). If no option fits, say which inventory or timing "
                            "change would make it possible."))


def _brief(entry: dict | None) -> dict | None:
    if not entry:
        return None
    return {k: entry[k] for k in BRIEF_KEYS if entry.get(k) not in (None, "", [])}


def build_pack(ev: Evidence, parsed: ParsedRequest, metrics: list[PairMetrics], plan: Plan,
               creatives: dict[str, Any] | None = None) -> dict[str, Any]:
    by_pair = {(m.ad_id, m.scope_id): m for m in metrics}
    case_ads = {m.ad_id for m in metrics}
    peer_perf = []
    for d in ev.peer_deliveries:
        peer_perf.append({"delivery_id": d["delivery_id"], "ad_id": d["ad_id"], "scope_id": d["scope_id"],
                          "spend_usd": d["spend_usd"], "impressions": d["impressions"], "clicks": d["clicks"]})
    return {
        "request": {
            "case_id": ev.case_id, "question": ev.request["question"], "as_of": ev.as_of,
            "decision_deadline": parsed.decision_deadline, "budget_usd": money(parsed.budget_usd),
            "objective": parsed.objective, "success_event": parsed.success_event,
            "secondary_metric": parsed.secondary_metric, "operator": parsed.operator,
            "limit_pct": money(parsed.limit_pct), "outcome_value_usd": parsed.outcome_value_usd,
            "incentive_cost_usd": parsed.incentive_cost_usd,
            "parsed_from_question": {
                "unit_values": parsed.unit_values, "shared_cap": parsed.shared_cap,
                "min_outcomes": parsed.min_outcomes, "single_block": parsed.single_block,
                "test_cost": parsed.test_cost, "zero_count_test_ad": parsed.zero_count_test_ad,
                "notes": parsed.notes,
            },
        },
        "brief": ev.brief,
        "scopes": ev.scopes,
        "plan": {
            "mode": plan.mode,
            "allocations": [{"ad_id": a.ad_id, "scope_id": a.scope_id, "amount_usd": a.amount_usd,
                             "binding_cap": a.binding, "caps": a.caps,
                             "projected_outcomes": a.projected_outcomes,
                             "projected_net_usd": a.projected_net_usd} for a in plan.allocations],
            "unallocated_usd": plan.unallocated_usd,
            "candidates": plan.candidates,
            "blocks": plan.blocks,
            "allocated_total_usd": money(sum(a.amount_usd for a in plan.allocations)),
        },
        "plan_summary": _plan_summary(plan, {x["scope_id"]: x["region"] for x in ev.scopes}),
        "decision_metrics": decision_metrics(ev, metrics),
        "rankings": rankings(ev, metrics, parsed),
        "derived": [pair_derived(m, parsed, ev) for m in metrics],
        "deliveries": [{k: d[k] for k in ("delivery_id", "ad_id", "scope_id", "delivery_date", "impressions",
                                          "clicks", "interactions", "video_starts", "spend_usd")}
                       for d in ev.deliveries],
        "outcome_reports": ev.outcomes,
        "secondary_reports": ev.secondary,
        "ad_limits": ev.limit_history,
        "completed_comparisons": arm_results(ev, parsed),
        "test_feasibility": _feas_with_note(test_feasibility(parsed, plan, ev)),
        "video_segments": segment_derived(ev),
        "creatives": creatives_for(ev, creatives if creatives is not None else load_creatives()),
        "peer_deliveries": peer_perf[:10],
        "reference_deliveries": ev.references,
        "not_visible_at_as_of": ev.excluded,
    }
