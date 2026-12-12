"""Deterministic metrics per (ad, scope) from visible evidence. 0 LLM calls."""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from typing import Any

from tools.evidence import Evidence


@dataclass
class PairMetrics:
    ad_id: str
    scope_id: str
    deliveries: list[str]
    spend_usd: float
    outcomes: int | None
    primary_name: str
    primary_value: float | None
    primary_unit: str
    primary_status: str                  # confirmed | pending | unavailable
    secondary_name: str
    secondary_numerator: int | None
    secondary_denominator: int | None
    secondary_value: float | None        # percent
    secondary_status: str
    operator: str
    limit: float
    meets_limit: bool | None
    cost_per_outcome: float | None
    rank_value: float | None             # higher is better for every objective
    unit_value: float | None = None      # net_value: contribution per outcome before incentive
    incentive: float = 0.0
    sources: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _num(x: str | None) -> float | None:
    if x is None or str(x).strip() == "":
        return None
    return float(x)


def compare(value: float, operator: str, limit: float) -> bool:
    if operator == "<=":
        return value <= limit + 1e-9
    if operator == ">=":
        return value >= limit - 1e-9
    if operator == "<":
        return value < limit
    if operator == ">":
        return value > limit
    raise ValueError(f"unknown operator {operator}")


CONTRIBUTION_RE = re.compile(r"Contribution is \$(\d+(?:\.\d+)?) per qualifying")


def limit_contributions(ev: Evidence) -> dict[tuple[str, str], tuple[float, str]]:
    """Signed per-outcome contribution stated in an effective ad limit: (scope, ad) -> (value, limit_id)."""
    out = {}
    for lim in ev.limits:
        m = CONTRIBUTION_RE.search(lim["reason"] or "")
        if m:
            out[(lim["scope_id"], lim["ad_id"])] = (float(m.group(1)), lim["limit_id"])
    return out


def compute_pair_metrics(ev: Evidence, unit_values: dict[str, float] | None = None,
                         incentive_override: float | None = None) -> list[PairMetrics]:
    req = ev.request
    event = req["success_event"]
    sec_metric = req["secondary_metric"]
    operator = req["secondary_operator"]
    limit = float(req["secondary_limit_pct"])
    objective = req["objective"]
    default_value = _num(req.get("outcome_value_usd"))
    incentive = (incentive_override if incentive_override is not None
                 else _num(req.get("incentive_cost_usd"))) or 0.0
    unit_values = unit_values or {}
    contributions = limit_contributions(ev)

    out_by = {(o["delivery_id"], o["event"]): o for o in ev.outcomes}
    sec_by = {(s["delivery_id"], s["metric"]): s for s in ev.secondary}

    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for d in ev.deliveries:
        groups[(d["ad_id"], d["scope_id"])].append(d)

    result: list[PairMetrics] = []
    for (ad_id, scope_id), dels in sorted(groups.items()):
        spend = round(sum(d["spend_usd"] for d in dels), 2)
        sources = [d["delivery_id"] for d in dels]
        notes: list[str] = []

        # primary: qualifying outcome counts
        counts, p_status = [], "confirmed"
        for d in dels:
            o = out_by.get((d["delivery_id"], event))
            if o is None:
                p_status = "unavailable" if p_status == "confirmed" else p_status
                notes.append(f"{d['delivery_id']}: no visible {event} report")
                continue
            sources.append(o["report_id"])
            if o["count"] is None:
                p_status = "pending"
                notes.append(f"{d['delivery_id']}: {event} pending until {o['settles_on']}")
            else:
                counts.append(o["count"])
        outcomes = sum(counts) if p_status == "confirmed" else None
        cpo = round(spend / outcomes, 2) if outcomes else None

        # secondary
        nums, dens, s_status = [], [], "confirmed"
        for d in dels:
            s = sec_by.get((d["delivery_id"], sec_metric))
            if s is None:
                s_status = "unavailable" if s_status == "confirmed" else s_status
                notes.append(f"{d['delivery_id']}: no visible {sec_metric} report")
                continue
            sources.append(s["report_id"])
            if s["numerator"] is None:
                s_status = "pending"
                notes.append(f"{d['delivery_id']}: {sec_metric} pending until {s['settles_on']}")
            else:
                nums.append(s["numerator"])
                dens.append(s["denominator"])
        num = sum(nums) if s_status == "confirmed" else None
        den = sum(dens) if s_status == "confirmed" else None
        if s_status == "confirmed" and not den:
            s_status = "unavailable"
        sec_value = round(100.0 * num / den, 2) if s_status == "confirmed" else None
        meets = compare(100.0 * num / den, operator, limit) if s_status == "confirmed" else None

        # objective-specific primary
        unit_value = unit_values.get(ad_id, default_value)
        if (scope_id, ad_id) in contributions:
            unit_value, lim_id = contributions[(scope_id, ad_id)]
            sources.append(lim_id)
            notes.append(f"signed contribution {unit_value} per outcome from {lim_id}")
        if objective == "cost_per_outcome":
            p_name, p_unit, p_value = "cost_per_outcome", "USD", cpo
            rank = -cpo if cpo is not None else None
        elif objective == "max_confirmed_outcomes":
            p_name, p_unit = "confirmed_outcomes_per_100_usd", "outcomes per 100 USD"
            p_value = round(100.0 * outcomes / spend, 2) if (outcomes is not None and spend) else None
            rank = p_value
        elif objective == "net_value":
            p_name, p_unit = "net_value_per_usd", "USD per USD"
            if outcomes is not None and spend and unit_value is not None:
                net = outcomes * (unit_value - incentive) - spend
                p_value = round(net / spend, 4)
            else:
                p_value = None
                if unit_value is None:
                    notes.append("no unit value for net_value")
            rank = p_value
        else:
            raise ValueError(f"unknown objective {objective}")
        if p_value is None and p_status == "confirmed":
            p_status = "unavailable"

        result.append(PairMetrics(
            ad_id=ad_id, scope_id=scope_id, deliveries=[d["delivery_id"] for d in dels],
            spend_usd=spend, outcomes=outcomes, primary_name=p_name, primary_value=p_value,
            primary_unit=p_unit, primary_status=p_status, secondary_name=sec_metric,
            secondary_numerator=num, secondary_denominator=den, secondary_value=sec_value,
            secondary_status=s_status, operator=operator, limit=limit, meets_limit=meets,
            cost_per_outcome=cpo, rank_value=rank, sources=sources, notes=notes,
            unit_value=unit_value if objective == "net_value" else None, incentive=incentive))
    return result
