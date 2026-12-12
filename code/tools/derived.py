"""Pre-computed derived figures that questions commonly ask for.

The planner may quote these numbers but never computes its own. 0 LLM calls.
"""
from __future__ import annotations

import math

from tools.evidence import Evidence
from tools.metrics import PairMetrics, compare
from tools.parse_request import ParsedRequest


def _rate(n: int, d: int) -> float | None:
    return round(100.0 * n / d, 2) if d else None


def pair_derived(m: PairMetrics, parsed: ParsedRequest, ev: Evidence) -> dict:
    d: dict = {"ad_id": m.ad_id, "scope_id": m.scope_id}
    n, den = m.secondary_numerator, m.secondary_denominator
    if n is not None and den:
        rate = 100.0 * n / den
        d["secondary_cushion_pp"] = round(
            (parsed.limit_pct - rate) if parsed.operator in ("<=", "<") else (rate - parsed.limit_pct), 2)
        d["secondary_rate_if_one_more_event"] = _rate(n + 1, den)
        d["meets_limit_if_one_more_event"] = compare(100.0 * (n + 1) / den, parsed.operator, parsed.limit_pct)
        if n > 0:
            d["secondary_rate_if_one_fewer_event"] = _rate(n - 1, den)
            d["meets_limit_if_one_fewer_event"] = compare(100.0 * (n - 1) / den, parsed.operator, parsed.limit_pct)
        if parsed.operator in ("<=", "<"):
            max_n = math.floor(parsed.limit_pct * den / 100.0 + 1e-9)
            if parsed.operator == "<" and abs(100.0 * max_n / den - parsed.limit_pct) < 1e-9:
                max_n -= 1
            d["max_secondary_events_within_limit"] = max_n
        else:
            min_n = math.ceil(parsed.limit_pct * den / 100.0 - 1e-9)
            d["min_secondary_successes_for_limit"] = min_n
            d["secondary_rate_if_one_success_fails"] = _rate(n - 1, den) if n > 0 else None
            d["complement_rate_pct"] = _rate(den - n, den)
    if m.outcomes is not None and m.spend_usd:
        d["outcomes_per_100_usd"] = round(100.0 * m.outcomes / m.spend_usd, 2)
    if m.unit_value is not None and m.outcomes is not None:
        net = m.outcomes * (m.unit_value - m.incentive) - m.spend_usd
        d["observed_net_contribution_usd"] = round(net, 2)
        d["net_contribution_per_usd"] = round(net / m.spend_usd, 4) if m.spend_usd else None
        d["net_impact_of_one_reversal_usd"] = round(-(m.unit_value - m.incentive), 2)
        if m.outcomes > 0:
            d["observed_net_if_one_reversal_usd"] = round(net - (m.unit_value - m.incentive), 2)
    # funnel: outcomes vs each funnel event on the same deliveries
    funnel = {}
    for o in ev.outcomes:
        if o["delivery_id"] in m.deliveries and o["stage"] == "funnel" and o["count"] is not None:
            funnel[o["event"]] = funnel.get(o["event"], 0) + o["count"]
    if funnel:
        d["funnel_counts"] = funnel
        if m.outcomes is not None:
            d["outcome_share_of_funnel_pct"] = {k: _rate(m.outcomes, v) for k, v in funnel.items() if v}
        dels = [x for x in ev.deliveries if x["delivery_id"] in m.deliveries]
        clicks = sum(x["clicks"] for x in dels)
        impressions = sum(x["impressions"] for x in dels)
        d["clicks"], d["impressions"] = clicks, impressions
        d["ctr_pct"] = _rate(clicks, impressions)
        d["cost_per_funnel_event_usd"] = {k: round(m.spend_usd / v, 2) for k, v in funnel.items() if v}
    return d


def segment_derived(ev: Evidence) -> list[dict]:
    best: dict[str, float] = {}
    for s in ev.segments:
        if s["cta_clicks"] is not None and s["playbacks_at_start"]:
            r = s["cta_clicks"] / s["playbacks_at_start"]
            best[s["delivery_id"]] = max(best.get(s["delivery_id"], -1), r)
    out = []
    for s in sorted(ev.segments, key=lambda x: (x["delivery_id"], x["segment_start_ms"])):
        start = s["playbacks_at_start"]
        out.append({
            "segment_report_id": s["segment_report_id"], "delivery_id": s["delivery_id"],
            "window": f"{_ts(s['segment_start_ms'])}-{_ts(s['segment_end_ms'])}",
            "start_ms": s["segment_start_ms"], "end_ms": s["segment_end_ms"],
            "playbacks_at_start": start, "playbacks_at_end": s["playbacks_at_end"],
            "retention_pct": _rate(s["playbacks_at_end"], start),
            "cta_clicks": s["cta_clicks"],
            "cta_clicks_per_100_playbacks_at_start": _rate(s["cta_clicks"], start) if s["cta_clicks"] is not None else None,
            "highest_cta_rate_in_delivery": bool(s["cta_clicks"] is not None and start and
                                                 abs(s["cta_clicks"] / start - best.get(s["delivery_id"], -2)) < 1e-12),
        })
    return out


def _ts(ms: int) -> str:
    sec = ms / 1000.0
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:05.2f}".rstrip("0").rstrip(".") if sec % 1 else f"{int(m):02d}:{int(s):02d}"


def rankings(ev: Evidence, metrics: list[PairMetrics], parsed: ParsedRequest) -> list[dict]:
    """Leaders per scope and per region: who has the most outcomes / funnel events, the
    cheapest cost, and whether each leader meets the secondary limit. Answers questions
    like "the volume leader", "the install leader", "the apparent winner"."""
    scopes = {s["scope_id"]: s for s in ev.scopes}
    groups: dict[str, list[PairMetrics]] = {}
    for m in metrics:
        if ev.ads.get(m.ad_id, {}).get("ad_source") != "campaign":
            continue
        s = scopes.get(m.scope_id, {})
        elig = "eligible" if s.get("eligible") == 1 else "NOT eligible"
        groups.setdefault(f"scope {m.scope_id} ({s.get('region')}, {elig})", []).append(m)
        if s.get("region"):
            if s.get("eligible") == 1:
                groups.setdefault(f"region {s['region']} - eligible scopes only", []).append(m)
            groups.setdefault(f"region {s['region']} - all scopes incl. not eligible", []).append(m)
    funnel: dict[tuple[str, str], dict[str, int]] = {}
    for o in ev.outcomes:
        if o["stage"] == "funnel" and o["count"] is not None:
            d = next((x for x in ev.deliveries if x["delivery_id"] == o["delivery_id"]), None)
            if d:
                k = (d["ad_id"], d["scope_id"])
                funnel.setdefault(k, {})
                funnel[k][o["event"]] = funnel[k].get(o["event"], 0) + o["count"]
    out = []
    for name, ms in sorted(groups.items()):
        entry: dict = {"group": name, "pairs": len(ms)}
        conf = [m for m in ms if m.outcomes is not None]
        if conf:
            lead = max(conf, key=lambda m: (m.outcomes, -(m.cost_per_outcome or 0)))
            entry["most_qualifying_outcomes"] = {"ad_id": lead.ad_id, "scope_id": lead.scope_id,
                                                 "outcomes": lead.outcomes, "secondary_value": lead.secondary_value,
                                                 "secondary_status": lead.secondary_status,
                                                 "meets_limit": lead.meets_limit}
        priced = [m for m in ms if m.cost_per_outcome is not None]
        if priced:
            low = min(priced, key=lambda m: m.cost_per_outcome)
            entry["lowest_cost_per_outcome"] = {"ad_id": low.ad_id, "scope_id": low.scope_id,
                                                "cost_per_outcome": low.cost_per_outcome,
                                                "secondary_value": low.secondary_value,
                                                "secondary_status": low.secondary_status,
                                                "meets_limit": low.meets_limit}
        events = {e for m in ms for e in funnel.get((m.ad_id, m.scope_id), {})}
        for e in sorted(events):
            best = max(ms, key=lambda m: funnel.get((m.ad_id, m.scope_id), {}).get(e, -1))
            entry[f"most_{e}"] = {"ad_id": best.ad_id, "scope_id": best.scope_id,
                                  "count": funnel[(best.ad_id, best.scope_id)].get(e),
                                  "meets_limit": best.meets_limit, "secondary_status": best.secondary_status}
        out.append(entry)
    return out
