"""F4: the LangGraph flow end to end with a fake LLM (no network)."""
from __future__ import annotations

import json

import config
from agent.graph import build_graph, run_case
from llm_client import LLMClient
from tools.evidence import load_requests

REQ = {r["case_id"]: r for r in load_requests(config.SAMPLE_REQUESTS_CSV)}["case_01"]

GOOD = {
    "rationale": "Fund ad_12 in Boston at $55 and ad_13 in Seattle at $110; $15 stays unallocated. "
                 "Boston video misses the 10% uninstall limit at 12%.",
    "creative_recommendations": [{"ad_variant_id": "ad_13", "element": "video opening",
                                  "proposed_change": "Open with the order-ahead phone shot.",
                                  "reference": "00:03-00:04", "reason": "Highest CTA clicks per playback.",
                                  "source_id": "video-segment_02"}],
    "analyzed_comparisons": [{"comparison_id": "ab-test_01", "arms": ["arm_01", "arm_02"],
                              "varied": ["video versus text only"], "held_fixed": ["copy", "CTA"],
                              "finding": "Video cost $6 per order with 12% uninstalls; text cost $9 with 4%."}],
    "proposed_comparisons": [{"arms": ["current opening", "order ahead first"], "varied": ["opening scene"],
                              "held_fixed": ["Seattle audience"],
                              "decision_rule": "Switch if cost per order falls and uninstalls stay at or below 10%."}],
    "evidence_refs": [{"source_id": "secondary-report_01", "detail": "3 uninstalls from 25 installs"}],
    "extra_evidence_ids": [],
}


def fake_client(tmp_path, answers):
    calls = []

    def transport(*, model, prompt, **_):
        calls.append(prompt)
        ans = answers[min(len(calls) - 1, len(answers) - 1)]
        return {"text": json.dumps(ans), "input_tokens": 100, "output_tokens": 50}

    return LLMClient(transport=transport, cache_dir=tmp_path / "c", usage_log=tmp_path / "u.jsonl",
                     sleep=lambda s: None), calls


def test_happy_path(tmp_path):
    client, calls = fake_client(tmp_path, [GOOD])
    st = run_case(build_graph(client, creatives={}), REQ)
    assert st.status == "llm_ok" and st.llm_calls == 1 and len(calls) == 1
    got = {(a["ad_variant_id"], a["allocation_usd"]) for a in st.row["allocations_json"]}
    assert got == {("ad_12", 55), ("ad_13", 110)}
    assert [s["node"] for s in st.steps][:5] == ["parse_request", "load_evidence", "attach_creatives",
                                                 "optimize", "plan"]


def test_repair_then_ok(tmp_path):
    bad = dict(GOOD, rationale="Fund it at $999.")
    client, calls = fake_client(tmp_path, [bad, GOOD])
    st = run_case(build_graph(client, creatives={}), REQ)
    assert st.status == "llm_ok" and st.repairs == 1 and st.llm_calls == 2
    assert "$999" in calls[1] and "failed verification" in calls[1]


def test_repairs_exhausted_goes_to_fallback(tmp_path):
    bad = dict(GOOD, rationale="Fund it at $999.")
    client, _ = fake_client(tmp_path, [bad])
    st = run_case(build_graph(client, creatives={}), REQ)
    assert st.status == "fallback" and st.llm_calls == 3
    assert st.row["allocations_json"] and st.row["unallocated_budget_usd"] == 15


def test_quota_exhausted_goes_to_fallback(tmp_path):
    class E(Exception):
        code = 429
        details = {"quotaId": "GenerateRequestsPerDayPerProjectPerModel"}

    def transport(**_):
        raise E()

    client = LLMClient(transport=transport, cache_dir=tmp_path / "c", usage_log=tmp_path / "u.jsonl",
                       sleep=lambda s: None)
    st = run_case(build_graph(client, creatives={}), REQ)
    assert st.status == "fallback" and "quota" in st.fallback_reason
