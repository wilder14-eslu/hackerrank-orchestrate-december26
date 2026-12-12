"""Per-case LangGraph:

parse_request -> load_evidence -> attach_creatives -> optimize -> plan -> verify -> write_output
verify -> plan (repair, max 2) ; plan -> load_evidence (extra evidence, max 1)
plan/verify -> fallback when repairs, the call budget or the quota are exhausted.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from langgraph.graph import END, StateGraph
from pydantic import BaseModel, ConfigDict, Field

import config
from agent.assemble import assemble_row
from agent.planner import PROMPT_VERSION, plan_text
from llm_client import LLMClient, LLMOutputError, QuotaExhausted
from tools.evidence import Evidence, load_evidence
from tools.metrics import PairMetrics, compute_pair_metrics
from tools.optimizer import Plan, optimize
from tools.output_builder import fallback_row
from tools.pack import build_pack, load_creatives
from tools.parse_request import ParsedRequest, parse_request
from tools.verify import verify_row


class CaseState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    request: dict
    parsed: ParsedRequest | None = None
    evidence: Evidence | None = None
    extra_ids: list[str] = Field(default_factory=list)
    metrics: list[PairMetrics] = Field(default_factory=list)
    plan: Plan | None = None
    pack: dict | None = None
    plan_text: dict | None = None
    row: dict | None = None
    errors: list[str] = Field(default_factory=list)
    repairs: int = 0
    extra_evidence_used: int = 0
    llm_calls: int = 0
    status: str = "running"            # llm_ok | fallback
    fallback_reason: str | None = None
    steps: list[dict] = Field(default_factory=list)


def build_graph(client: LLMClient, creatives: dict | None = None):
    creatives = creatives if creatives is not None else load_creatives()

    def n_parse(s: CaseState) -> dict:
        parsed = parse_request(s.request)
        return {"parsed": parsed, "steps": s.steps + [{"node": "parse_request", "llm_calls": 0,
                                                       "spans": [sp.text for sp in parsed.spans],
                                                       "notes": parsed.notes}]}

    def n_load(s: CaseState) -> dict:
        ids = sorted(set(s.parsed.reference_deliveries) | set(s.extra_ids))
        ev = load_evidence(s.request, ids)
        return {"evidence": ev, "steps": s.steps + [{
            "node": "load_evidence", "llm_calls": 0, "scopes": len(ev.scopes),
            "deliveries": [d["delivery_id"] for d in ev.deliveries],
            "excluded": ev.excluded, "references": [r["delivery"]["delivery_id"] for r in ev.references]}]}

    def n_creatives(s: CaseState) -> dict:
        media = [m.strip() for a in s.evidence.ads.values() for m in (a["media_path"] or "").splitlines() if m.strip()]
        hits = [m for m in media if creatives.get(m, {}).get("status") == "inspected"]
        return {"steps": s.steps + [{"node": "attach_creatives", "llm_calls": 0,
                                     "media": len(media), "inspected": len(hits)}]}

    def n_optimize(s: CaseState) -> dict:
        mets = compute_pair_metrics(s.evidence, s.parsed.unit_values)
        plan = optimize(s.evidence, mets, s.parsed)
        pack = build_pack(s.evidence, s.parsed, mets, plan, creatives)
        return {"metrics": mets, "plan": plan, "pack": pack, "steps": s.steps + [{
            "node": "optimize", "llm_calls": 0, "mode": plan.mode,
            "allocations": [(a.ad_id, a.scope_id, a.amount_usd, a.binding) for a in plan.allocations],
            "unallocated": plan.unallocated_usd,
            "rejected": [c for c in plan.candidates if not c["fundable"]]}]}

    def n_plan(s: CaseState) -> dict:
        if s.llm_calls >= config.MAX_LLM_CALLS_PER_CASE:
            return {"status": "fallback", "fallback_reason": "per-case LLM call budget exhausted"}
        try:
            res = plan_text(client, s.pack, s.evidence.case_id, s.errors or None, s.plan_text, s.repairs)
        except QuotaExhausted as exc:
            return {"status": "fallback", "fallback_reason": f"quota exhausted: {exc}",
                    "llm_calls": s.llm_calls + 1}
        except LLMOutputError as exc:
            return {"status": "fallback", "fallback_reason": f"invalid LLM output: {exc}",
                    "llm_calls": s.llm_calls + 1}
        text = res.parsed
        step = {"node": "plan", "llm_calls": 1, "model": res.model, "cached": res.cached,
                "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
                "repair_of": list(s.errors), "attempts": res.attempts}
        update: dict[str, Any] = {"plan_text": text.model_dump(), "llm_calls": s.llm_calls + 1,
                                  "steps": s.steps + [step]}
        known = s.evidence.source_ids()
        wanted = [i for i in text.extra_evidence_ids if i.startswith("delivery_") and i not in known]
        if wanted and s.extra_evidence_used < config.MAX_EXTRA_EVIDENCE:
            update.update({"extra_ids": s.extra_ids + wanted, "extra_evidence_used": s.extra_evidence_used + 1,
                           "errors": []})
            step["extra_evidence_requested"] = wanted
            return update
        update["row"] = assemble_row(s.evidence, s.parsed, s.metrics, s.plan, text)
        return update

    def n_verify(s: CaseState) -> dict:
        errs = verify_row(s.row, s.evidence, s.parsed, s.plan, s.pack)
        step = {"node": "verify", "llm_calls": 0, "errors": errs}
        if not errs:
            return {"errors": [], "status": "llm_ok", "steps": s.steps + [step]}
        if s.repairs >= config.MAX_REPAIRS:
            return {"errors": errs, "status": "fallback",
                    "fallback_reason": f"verification failed after {s.repairs} repairs",
                    "steps": s.steps + [step]}
        return {"errors": errs, "repairs": s.repairs + 1, "steps": s.steps + [step]}

    def n_fallback(s: CaseState) -> dict:
        row = fallback_row(s.evidence, s.parsed, s.metrics, s.plan, s.fallback_reason or "unknown")
        errs = verify_row(row, s.evidence, s.parsed, s.plan, s.pack)
        return {"row": row, "status": "fallback", "steps": s.steps + [{
            "node": "fallback", "llm_calls": 0, "reason": s.fallback_reason, "verify_errors": errs}]}

    def route_after_plan(s: CaseState) -> str:
        if s.status == "fallback":
            return "fallback"
        if s.row is None:  # extra evidence requested
            return "load_evidence"
        return "verify"

    def route_after_verify(s: CaseState) -> str:
        if s.status == "llm_ok":
            return "end"
        if s.status == "fallback":
            return "fallback"
        return "plan"

    g = StateGraph(CaseState)
    g.add_node("parse_request", n_parse)
    g.add_node("load_evidence", n_load)
    g.add_node("attach_creatives", n_creatives)
    g.add_node("optimize", n_optimize)
    g.add_node("plan", n_plan)
    g.add_node("verify", n_verify)
    g.add_node("fallback", n_fallback)
    g.set_entry_point("parse_request")
    g.add_edge("parse_request", "load_evidence")
    g.add_edge("load_evidence", "attach_creatives")
    g.add_edge("attach_creatives", "optimize")
    g.add_edge("optimize", "plan")
    g.add_conditional_edges("plan", route_after_plan,
                            {"fallback": "fallback", "load_evidence": "load_evidence", "verify": "verify"})
    g.add_conditional_edges("verify", route_after_verify, {"end": END, "fallback": "fallback", "plan": "plan"})
    g.add_edge("fallback", END)
    return g.compile()


def pack_digest(pack: dict) -> str:
    return hashlib.sha256(json.dumps(pack, sort_keys=True, default=str).encode()).hexdigest()[:16]


def run_case(graph, request: dict) -> CaseState:
    out = graph.invoke(CaseState(request=request), config={"recursion_limit": 40})
    return out if isinstance(out, CaseState) else CaseState(**out)
