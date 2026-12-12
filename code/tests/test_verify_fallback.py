"""F2: every fallback row passes the verifier on all 537 requests."""
from __future__ import annotations

import config
from tools.evidence import load_evidence, load_requests
from tools.metrics import compute_pair_metrics
from tools.optimizer import optimize
from tools.output_builder import fallback_row, to_csv_row
from tools.pack import build_pack
from tools.parse_request import parse_request
from tools.verify import verify_row


def build(req):
    parsed = parse_request(req)
    ev = load_evidence(req, parsed.reference_deliveries)
    mets = compute_pair_metrics(ev, parsed.unit_values)
    plan = optimize(ev, mets, parsed)
    pack = build_pack(ev, parsed, mets, plan, creatives={})
    return ev, parsed, plan, pack, fallback_row(ev, parsed, mets, plan, "test")


def test_fallback_rows_verify_everywhere():
    reqs = load_requests(config.SAMPLE_REQUESTS_CSV) + load_requests(config.REQUESTS_CSV)
    failures = {}
    for req in reqs:
        ev, parsed, plan, pack, row = build(req)
        errs = verify_row(row, ev, parsed, plan, pack)
        if errs:
            failures[req["case_id"]] = errs
        csv_row = to_csv_row(row)
        assert "\n" not in csv_row["rationale"]
    assert not failures, list(failures.items())[:3]


def test_verifier_catches_bad_rows():
    req = load_requests(config.SAMPLE_REQUESTS_CSV)[0]
    ev, parsed, plan, pack, row = build(req)
    bad = dict(row, evidence_refs_json=row["evidence_refs_json"] + [{"source_id": "secondary-report_05",
                                                                     "detail": "later report"}])
    assert any("post-cutoff" in e for e in verify_row(bad, ev, parsed, plan, pack))
    bad = dict(row, rationale="Fund it at $999 because 77% is great.")
    assert any("numbers not found" in e for e in verify_row(bad, ev, parsed, plan, pack))
    bad = dict(row, allocations_json=[{"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_110"},
                                       "allocation_usd": 70}])
    errs = verify_row(bad, ev, parsed, plan, pack)
    assert any("optimizer plan" in e for e in errs)
