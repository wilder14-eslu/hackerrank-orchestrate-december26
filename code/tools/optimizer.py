"""Deterministic budget allocation. Produces every number of the plan. 0 LLM calls.

Standard mode: fundable (ad, scope) pairs are ranked by the objective and filled
greedily; each allocation is
    min(scope room, effective ad limit, remaining_capacity x CPO,
        shared-cap room, remaining budget), floored to whole dollars.
Single-block mode ("book at most one complete block"): each fundable pair with a
signed block price is projected as floor(price x outcomes / historical spend);
the best block is booked at its full price or nothing is booked.
"""
from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from tools.evidence import Evidence
from tools.metrics import PairMetrics
from tools.parse_request import ParsedRequest

INDIVISIBLE_RE = re.compile(r"indivisible|No partial|full \$\d[\d,.]* booking|full block", re.IGNORECASE)


@dataclass
class Allocation:
    ad_id: str
    scope_id: str
    amount_usd: float
    binding: str
    caps: dict[str, float | None]
    sources: list[str]
    projected_outcomes: int | None = None
    projected_net_usd: float | None = None


@dataclass
class Plan:
    budget_usd: float
    allocations: list[Allocation]
    unallocated_usd: float
    mode: str
    candidates: list[dict] = field(default_factory=list)
    blocks: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def money(x: float) -> float:
    x = round(float(x), 2)
    return int(x) if x.is_integer() else x


def _eligibility(ev: Evidence, m: PairMetrics, parsed: ParsedRequest,
                 limits: dict) -> list[str]:
    scope = next((s for s in ev.scopes if s["scope_id"] == m.scope_id), None)
    ad = ev.ads.get(m.ad_id)
    reasons = []
    if scope is None or scope["eligible"] != 1:
        reasons.append("scope not eligible")
    if ad is None or ad["ad_source"] != "campaign":
        reasons.append("peer or unknown ad")
    if m.primary_status != "confirmed" or m.rank_value is None:
        reasons.append(f"primary {m.primary_status}")
    if m.secondary_status != "confirmed":
        reasons.append(f"secondary {m.secondary_status}")
    elif not m.meets_limit:
        reasons.append("secondary misses limit")
    if parsed.min_outcomes is not None and (m.outcomes or 0) < parsed.min_outcomes:
        reasons.append(f"only {m.outcomes} confirmed outcomes (< {parsed.min_outcomes} required)")
    lim = limits.get((m.scope_id, m.ad_id))
    if lim is not None and lim["max_spend_usd"] is not None and lim["max_spend_usd"] <= 0:
        reasons.append(f"ad limit {lim['limit_id']} is zero")
    if lim is not None and lim["remaining_capacity"] == 0:
        reasons.append(f"ad limit {lim['limit_id']} has no remaining capacity")
    return reasons


def optimize(ev: Evidence, metrics: list[PairMetrics], parsed: ParsedRequest) -> Plan:
    budget = float(parsed.budget_usd)
    scopes = {s["scope_id"]: s for s in ev.scopes}
    limits = {(lim["scope_id"], lim["ad_id"]): lim for lim in ev.limits}

    candidates, fundable = [], []
    for m in metrics:
        reasons = _eligibility(ev, m, parsed, limits)
        candidates.append({"ad_id": m.ad_id, "scope_id": m.scope_id, "fundable": not reasons,
                           "reasons": reasons, "rank_value": m.rank_value,
                           "primary": m.primary_value, "secondary": m.secondary_value})
        if not reasons:
            fundable.append(m)

    if parsed.single_block:
        return _single_block(ev, fundable, parsed, limits, scopes, budget, candidates)

    if parsed.objective == "net_value":
        fundable = [m for m in fundable if m.rank_value is not None and m.rank_value > 0]

    fundable.sort(key=lambda m: (-m.rank_value, m.scope_id, m.ad_id))
    remaining = budget
    scope_room = {sid: (s["max_spend_usd"] if s["max_spend_usd"] is not None else math.inf)
                  for sid, s in scopes.items()}
    shared = parsed.shared_cap
    shared_room = shared["amount"] if shared else None
    allocations: list[Allocation] = []
    for m in fundable:
        if remaining <= 0:
            break
        lim = limits.get((m.scope_id, m.ad_id))
        caps: dict[str, float | None] = {
            "scope_room": scope_room[m.scope_id],
            "ad_limit": lim["max_spend_usd"] if lim and lim["max_spend_usd"] is not None else None,
            "capacity_x_cpo": (lim["remaining_capacity"] * m.cost_per_outcome
                               if lim and lim["remaining_capacity"] is not None and m.cost_per_outcome
                               else None),
            "shared_cap": shared_room if shared and m.ad_id in shared["ads"] else None,
            "budget": remaining,
        }
        active = {k: v for k, v in caps.items() if v is not None}
        binding = min(active, key=active.get)
        amount = math.floor(active[binding] + 1e-9)
        if lim and INDIVISIBLE_RE.search(lim["reason"] or "") and lim["max_spend_usd"] is not None \
                and amount < lim["max_spend_usd"]:
            continue  # signed block cannot be booked partially
        if amount <= 0:
            continue
        sources = [m.scope_id] + ([lim["limit_id"]] if lim else []) + m.sources
        allocations.append(Allocation(m.ad_id, m.scope_id, money(amount), binding,
                                      {k: (None if v is None or v == math.inf else money(v))
                                       for k, v in caps.items()}, sources))
        remaining -= amount
        scope_room[m.scope_id] -= amount
        if shared and m.ad_id in shared["ads"]:
            shared_room -= amount
    return Plan(budget_usd=money(budget), allocations=allocations,
                unallocated_usd=money(remaining), mode="standard", candidates=candidates)


def _single_block(ev, fundable, parsed, limits, scopes, budget, candidates) -> Plan:
    blocks = []
    for m in fundable:
        lim = limits.get((m.scope_id, m.ad_id))
        if not lim or lim["max_spend_usd"] is None or not m.spend_usd or m.outcomes is None:
            continue
        price = float(lim["max_spend_usd"])
        scope_cap = scopes[m.scope_id]["max_spend_usd"]
        projected = math.floor(price * m.outcomes / m.spend_usd + 1e-9)
        net = None
        if parsed.objective == "net_value":
            if m.unit_value is None:
                continue
            net = round(projected * (m.unit_value - m.incentive) - price, 2)
        fits = price <= budget + 1e-9 and (scope_cap is None or price <= scope_cap + 1e-9)
        blocks.append({"ad_id": m.ad_id, "scope_id": m.scope_id, "limit_id": lim["limit_id"],
                       "price_usd": money(price), "historical_spend_usd": m.spend_usd,
                       "historical_outcomes": m.outcomes, "projected_outcomes": projected,
                       "unit_value": m.unit_value, "incentive": m.incentive,
                       "projected_net_usd": net, "fits_budget": fits, "_m": m})
    viable = [b for b in blocks if b["fits_budget"] and (b["projected_net_usd"] is None
                                                         or b["projected_net_usd"] > 0)]
    if parsed.objective == "net_value":
        viable.sort(key=lambda b: (-b["projected_net_usd"], b["price_usd"]))
    else:
        viable.sort(key=lambda b: (-b["projected_outcomes"], b["price_usd"]))
    allocations = []
    remaining = budget
    if viable:
        b = viable[0]
        m = b["_m"]
        allocations.append(Allocation(b["ad_id"], b["scope_id"], b["price_usd"], "block_price",
                                      {"block_price": b["price_usd"], "budget": money(budget)},
                                      [b["scope_id"], b["limit_id"]] + m.sources,
                                      b["projected_outcomes"], b["projected_net_usd"]))
        remaining -= b["price_usd"]
    for b in blocks:
        b.pop("_m")
    return Plan(budget_usd=money(budget), allocations=allocations, unallocated_usd=money(remaining),
                mode="single_block", candidates=candidates, blocks=blocks)
