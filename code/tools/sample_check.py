"""Dev helper: compare optimizer allocations with dataset/sample_output.csv."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from tools.evidence import load_evidence, load_requests  # noqa: E402
from tools.metrics import compute_pair_metrics  # noqa: E402
from tools.optimizer import optimize  # noqa: E402
from tools.parse_request import parse_request  # noqa: E402


def expected() -> dict[str, tuple[set, float]]:
    out = {}
    for r in load_requests(config.SAMPLE_OUTPUT_CSV):
        al = {(a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"]))
              for a in json.loads(r["allocations_json"])}
        out[r["case_id"]] = (al, float(r["unallocated_budget_usd"]))
    return out


def main(verbose: bool = False) -> int:
    exp = expected()
    ok = 0
    reqs = load_requests(config.SAMPLE_REQUESTS_CSV)
    for req in reqs:
        ev = load_evidence(req)
        parsed = parse_request(req)
        mets = compute_pair_metrics(ev, parsed.unit_values)
        plan = optimize(ev, mets, parsed)
        got = {(a.ad_id, a.scope_id, float(a.amount_usd)) for a in plan.allocations}
        e_al, e_un = exp[req["case_id"]]
        match = got == e_al and abs(float(plan.unallocated_usd) - e_un) < 0.01
        ok += match
        if not match or verbose:
            print(f"{'OK ' if match else 'BAD'} {req['case_id']} got={sorted(got)} un={plan.unallocated_usd} "
                  f"| exp={sorted(e_al)} un={e_un}")
    print(f"\n{ok}/{len(reqs)} sample allocations match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("-v" in sys.argv))
