"""Planner: one LLM call that writes the text layer of the plan over the Evidence Pack."""
from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, Field

import config
from llm_client import LLMClient

PROMPT_VERSION = "planner-v5"
SYSTEM = (config.PROMPTS_DIR / "planner_system.md").read_text(encoding="utf-8")


class CreativeRec(BaseModel):
    ad_variant_id: str | None = Field(description="campaign ad_id, or null for a brand-new idea")
    element: str
    proposed_change: str
    reference: str | None = Field(default=None, description="timestamp, image detail or verbatim copy line")
    reason: str
    source_id: str | None = None


class AnalyzedComparison(BaseModel):
    comparison_id: str
    arms: list[str]
    varied: list[str]
    held_fixed: list[str]
    finding: str


class ProposedComparison(BaseModel):
    arms: list[str] = Field(description="short arm names, e.g. ['current opening', 'demo shown first']")
    varied: list[str]
    held_fixed: list[str]
    decision_rule: str


class EvidenceRef(BaseModel):
    source_id: str
    detail: str


class PlanText(BaseModel):
    rationale: str
    creative_recommendations: list[CreativeRec]
    analyzed_comparisons: list[AnalyzedComparison]
    proposed_comparisons: list[ProposedComparison]
    evidence_refs: list[EvidenceRef]
    extra_evidence_ids: list[str] = Field(
        default_factory=list,
        description="Only if essential evidence is missing: delivery_ids to load. Usually empty.")


def build_prompt(pack: dict, errors: list[str] | None = None, previous: dict | None = None) -> str:
    parts = [f"[{PROMPT_VERSION}] Write the plan text for this case.",
             "EVIDENCE PACK (JSON):", json.dumps(pack, ensure_ascii=False, separators=(",", ":"))]
    if errors:
        parts += ["Your previous answer failed verification. Fix ONLY these problems and return the "
                  "full JSON again:", *[f"- {e}" for e in errors],
                  "PREVIOUS ANSWER:", json.dumps(previous, ensure_ascii=False, separators=(",", ":"))]
    return "\n".join(parts)


def plan_text(client: LLMClient, pack: dict, case_id: str, errors: list[str] | None = None,
              previous: dict | None = None, attempt: int = 0):
    return client.generate("planner", build_prompt(pack, errors, previous), system=SYSTEM,
                           response_model=PlanText, case_id=case_id, call_tag=f"plan:{attempt}")
