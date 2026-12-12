"""Deterministic request parsing: CSV columns first, then regex over the question.

Every value taken from the question keeps the literal span it came from, so the
verifier can check that the span exists verbatim in the question text. An
optional LLM fallback (agent/llm_parse.py) may only return literal spans, which
are converted here by the same deterministic converters. 0 LLM calls.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

MONEY = r"\$\s?(\d[\d,]*(?:\.\d+)?)"
DATE = r"(\d{4}-\d{2}-\d{2})"


def to_number(span: str) -> float:
    return float(span.replace("$", "").replace(",", "").strip())


@dataclass
class Span:
    text: str          # literal substring of the question
    value: Any         # converted value


@dataclass
class ParsedRequest:
    case_id: str
    campaign_id: str
    as_of: str
    decision_deadline: str
    budget_usd: float
    objective: str
    success_event: str
    secondary_metric: str
    operator: str
    limit_pct: float
    outcome_value_usd: float | None
    incentive_cost_usd: float | None
    unit_values: dict[str, float] = field(default_factory=dict)      # ad_id -> value
    unit_values_effective_on: str | None = None
    shared_cap: dict | None = None        # {"ads": [...], "amount": x, "effective_on": d}
    min_outcomes: int | None = None
    single_block: bool = False            # book at most one complete block, no partials
    reference_deliveries: list[str] = field(default_factory=list)
    mentioned_ads: list[str] = field(default_factory=list)
    test_cost: dict | None = None         # {"per_arm": x, "arms": 2, "fee": y}
    zero_count_test_ad: str | None = None
    spans: list[Span] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _opt_num(x: str | None) -> float | None:
    x = (x or "").strip()
    return float(x) if x else None


def parse_request(req: dict) -> ParsedRequest:
    q = req["question"]
    p = ParsedRequest(
        case_id=req["case_id"], campaign_id=req["campaign_id"], as_of=req["as_of"],
        decision_deadline=req["decision_deadline"], budget_usd=float(req["budget_usd"]),
        objective=req["objective"], success_event=req["success_event"],
        secondary_metric=req["secondary_metric"], operator=req["secondary_operator"],
        limit_pct=float(req["secondary_limit_pct"]),
        outcome_value_usd=_opt_num(req.get("outcome_value_usd")),
        incentive_cost_usd=_opt_num(req.get("incentive_cost_usd")),
    )

    # Per-ad unit values: "... published and effective on D are $22 per qualifying unit
    # for ad_09 and $25 for ad_11."
    m = re.search(r"effective on " + DATE + r" are " + MONEY +
                  r" per qualifying unit for (ad_\d+) and " + MONEY + r" for (ad_\d+)", q)
    if m:
        eff = m.group(1)
        p.spans.append(Span(m.group(0), {"effective_on": eff}))
        if eff <= p.as_of:
            p.unit_values = {m.group(3): to_number(m.group(2)), m.group(5): to_number(m.group(4))}
            p.unit_values_effective_on = eff
        else:
            p.notes.append(f"unit values effective {eff} after as_of {p.as_of}: not used")

    # Shared cap across two ads, with dated versions; latest effective <= as_of wins.
    m = re.search(r"shared cap covers (ad_\d+) and (ad_\d+) together", q)
    if m:
        ads = [m.group(1), m.group(2)]
        p.spans.append(Span(m.group(0), ads))
        versions = []
        for v in re.finditer(r"shared cap published and effective on " + DATE + r" (?:was|is) " + MONEY, q):
            versions.append((v.group(1), to_number(v.group(2)), v.group(0)))
            p.spans.append(Span(v.group(0), {"effective_on": v.group(1), "amount": to_number(v.group(2))}))
        valid = sorted([v for v in versions if v[0] <= p.as_of])
        if valid:
            eff, amount, _ = valid[-1]
            p.shared_cap = {"ads": ads, "amount": amount, "effective_on": eff}
        elif versions:
            p.notes.append("shared cap versions all effective after as_of")

    m = re.search(r"Require at least (\d+) confirmed outcomes", q)
    if m:
        p.min_outcomes = int(m.group(1))
        p.spans.append(Span(m.group(0), p.min_outcomes))

    for pat in (r"Book at most one complete block", r"No partial blocks",
                r"full-budget alternatives", r"Use at most one"):
        m = re.search(pat, q)
        if m:
            p.single_block = True
            p.spans.append(Span(m.group(0), True))

    m = re.search(r"at least " + MONEY + r" of media per arm(?: plus a one-time " + MONEY + r")?", q)
    if not m:
        m = re.search(MONEY + r" of media for each arm()", q)
    if not m:
        m = re.search(MONEY + r"-per-arm minimum()", q)
    if m:
        p.test_cost = {"per_arm": to_number(m.group(1)), "arms": 2,
                       "fee": to_number(m.group(2)) if m.group(2) else 0.0}
        p.spans.append(Span(m.group(0), p.test_cost))

    m = re.search(r"follow-up creative test for (ad_\d+) only if the current cohort has a settled count of zero", q)
    if m:
        p.zero_count_test_ad = m.group(1)
        p.spans.append(Span(m.group(0), m.group(1)))

    p.reference_deliveries = sorted(set(re.findall(r"\b(delivery_\d+)\b", q)))
    p.mentioned_ads = sorted(set(re.findall(r"\b(ad_\d+)\b", q)))
    return p


def verify_spans(p: ParsedRequest, question: str) -> list[str]:
    """Every span taken from the question must exist verbatim."""
    return [f"span not found in question: {s.text!r}" for s in p.spans if s.text not in question]
