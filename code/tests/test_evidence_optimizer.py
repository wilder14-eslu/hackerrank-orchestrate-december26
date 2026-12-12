"""F1/F2 tests: evidence visibility, metrics and allocations on known cases.

case_01 values come from dataset/sample_output.csv and are used as a unit test
only; nothing in the solution is keyed by case_id.
"""
from __future__ import annotations

import json

import pytest

import config
from tools.evidence import load_evidence, load_requests
from tools.metrics import compute_pair_metrics
from tools.optimizer import optimize
from tools.parse_request import parse_request, verify_spans

REQS = {r["case_id"]: r for r in load_requests(config.SAMPLE_REQUESTS_CSV)}
SCORED = {r["case_id"]: r for r in load_requests(config.REQUESTS_CSV)}


def run(req):
    ev = load_evidence(req)
    parsed = parse_request(req)
    mets = compute_pair_metrics(ev, parsed.unit_values)
    return ev, parsed, mets, optimize(ev, mets, parsed)


def test_case01_metrics_and_visibility():
    ev, _, mets, _ = run(REQS["case_01"])
    by = {(m.ad_id, m.scope_id): m for m in mets}
    assert by[("ad_13", "scope_110")].cost_per_outcome == 6.0
    assert by[("ad_13", "scope_110")].secondary_value == 12.0
    assert by[("ad_13", "scope_110")].meets_limit is False
    assert by[("ad_12", "scope_110")].cost_per_outcome == 9.0
    assert by[("ad_13", "scope_29")].secondary_value == 3.33
    seattle_text = by[("ad_12", "scope_29")]
    assert seattle_text.secondary_status == "pending"          # settles 06-08, after as_of
    hidden = {e["source_id"] for e in ev.excluded}
    assert "secondary-report_05" in hidden                     # reported 06-08 > as_of 06-05


def test_case01_allocation():
    _, _, _, plan = run(REQS["case_01"])
    got = {(a.ad_id, a.scope_id, a.amount_usd) for a in plan.allocations}
    assert got == {("ad_12", "scope_110", 55), ("ad_13", "scope_29", 110)}
    assert plan.unallocated_usd == 15


def test_all_sample_allocations_match():
    out = {r["case_id"]: r for r in load_requests(config.SAMPLE_OUTPUT_CSV)}
    for cid, req in REQS.items():
        _, _, _, plan = run(req)
        exp = {(a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"]))
               for a in json.loads(out[cid]["allocations_json"])}
        got = {(a.ad_id, a.scope_id, float(a.amount_usd)) for a in plan.allocations}
        assert got == exp, cid
        assert float(plan.unallocated_usd) == pytest.approx(float(out[cid]["unallocated_budget_usd"]))


def test_shared_cap_latest_effective_version():
    _, parsed, _, plan = run(SCORED["case_82"])
    assert parsed.shared_cap == {"ads": ["ad_135", "ad_136"], "amount": 110.0, "effective_on": "2026-10-05"}
    assert sum(a.amount_usd for a in plan.allocations if a.ad_id in ("ad_135", "ad_136")) <= 110


def test_single_block_projection():
    _, parsed, _, plan = run(SCORED["case_54"])
    assert parsed.single_block and plan.mode == "single_block"
    assert len(plan.allocations) == 1 and plan.allocations[0].projected_outcomes == 11


def test_net_value_block_uses_signed_contribution_and_incentive():
    _, _, _, plan = run(SCORED["case_59"])
    a = plan.allocations[0]
    assert (a.ad_id, a.amount_usd, a.projected_outcomes, a.projected_net_usd) == ("ad_101", 135, 21, 46.65)


def test_spans_exist_verbatim_everywhere():
    for req in list(REQS.values()) + list(SCORED.values()):
        assert verify_spans(parse_request(req), req["question"]) == []


def test_no_peer_or_ineligible_allocations_anywhere():
    for req in SCORED.values():
        ev, _, _, plan = run(req)
        elig = {s["scope_id"] for s in ev.scopes if s["eligible"] == 1}
        for a in plan.allocations:
            assert a.scope_id in elig and ev.ads[a.ad_id]["ad_source"] == "campaign"
        assert sum(a.amount_usd for a in plan.allocations) + plan.unallocated_usd == pytest.approx(
            float(req["budget_usd"]))
