"""Evidence layer: as_of-aware, read-only SQL over dataset/*.sqlite.

Every record keeps its native ID as `source_id` (scope_id, delivery_id,
report_id, limit_id, comparison_id, segment_report_id, ad_id). Records
published after `as_of` are never returned as evidence; they are listed in
`excluded` so the trace and the planner can explain why they were ignored.
0 LLM calls.
"""
from __future__ import annotations

import csv
import re
import sqlite3
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import config


def _connect(name: str) -> sqlite3.Connection:
    path = config.SQLITE_FILES[name]
    conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=None)
def _table(name: str) -> tuple[dict, ...]:
    """Whole table in memory (largest table is ~4.6k rows)."""
    conn = _connect(name)
    rows = tuple(dict(r) for r in conn.execute(f'SELECT * FROM "{name}"'))
    conn.close()
    return rows


@lru_cache(maxsize=None)
def brief_index() -> dict[str, Path]:
    idx: dict[str, Path] = {}
    for path in sorted(config.BRIEFS_DIR.glob("*.md")):
        m = re.search(r"Campaign ID\*\*\s*`(campaign_\d+)`", path.read_text(encoding="utf-8"))
        if m:
            idx[m.group(1)] = path
    return idx


def load_requests(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


@dataclass
class Evidence:
    case_id: str
    as_of: str
    request: dict
    brief: str
    scopes: list[dict]                       # all scopes of the case (eligible or not)
    ads: dict[str, dict]                     # ad_id -> ad (campaign + peer ads of the campaign)
    deliveries: list[dict]                   # deliveries in case scopes, delivery_date <= as_of
    outcomes: list[dict]                     # latest visible report per (delivery, event)
    secondary: list[dict]                    # latest visible report per (delivery, metric)
    limits: list[dict]                       # effective ad limits per (scope, ad)
    limit_history: list[dict]                # every visible limit row (for explanations)
    ab_tests: list[dict]                     # arm rows whose deliveries belong to the case
    segments: list[dict]                     # video segments for case deliveries
    peer_deliveries: list[dict] = field(default_factory=list)
    excluded: list[dict] = field(default_factory=list)   # not visible at as_of (with reason)
    references: list[dict] = field(default_factory=list) # deliveries named in the question

    def source_ids(self) -> set[str]:
        ids = {self.case_id}
        ids |= {s["scope_id"] for s in self.scopes}
        ids |= set(self.ads)
        for a in self.ads.values():
            ids |= {x.strip() for x in (a["media_path"] or "").splitlines() if x.strip()}
        ids |= {d["delivery_id"] for d in self.deliveries + self.peer_deliveries}
        ids |= {o["report_id"] for o in self.outcomes}
        ids |= {s["report_id"] for s in self.secondary}
        ids |= {lim["limit_id"] for lim in self.limit_history}
        ids |= {a["comparison_id"] for a in self.ab_tests}
        ids |= {s["segment_report_id"] for s in self.segments}
        ids |= {e["source_id"] for e in self.excluded}
        for r in self.references:
            ids.add(r["delivery"]["delivery_id"])
            ids |= {x["report_id"] for x in r["outcomes"] + r["secondary"]}
            if r.get("scope"):
                ids.add(r["scope"]["scope_id"])
        return ids


def _visible(date: str | None, as_of: str) -> bool:
    return date is not None and date <= as_of


def _latest_by(rows: list[dict], key_fields: tuple[str, ...], as_of: str,
               kind: str, excluded: list[dict]) -> list[dict]:
    """Keep the latest report visible at as_of for each key; log hidden ones."""
    best: dict[tuple, dict] = {}
    for r in rows:
        if not _visible(r["reported_on"], as_of):
            excluded.append({"source_id": r["report_id"], "kind": kind,
                             "reason": f"reported_on {r['reported_on']} is after as_of {as_of}",
                             "delivery_id": r.get("delivery_id")})
            continue
        k = tuple(r[f] for f in key_fields)
        if k not in best or r["reported_on"] > best[k]["reported_on"]:
            best[k] = r
    return list(best.values())


def effective_limits(rows: list[dict], as_of: str, excluded: list[dict]) -> tuple[list[dict], list[dict]]:
    """Per (scope, ad): the latest limit whose effective_on and reported_on are <= as_of.

    Limits that become effective later ("next release") or are published after
    as_of are excluded; older ones are superseded.
    """
    visible, best = [], {}
    for r in rows:
        if not _visible(r["reported_on"], as_of):
            excluded.append({"source_id": r["limit_id"], "kind": "ad_limit",
                             "reason": f"reported_on {r['reported_on']} is after as_of {as_of}"})
            continue
        visible.append(r)
        if r["effective_on"] > as_of:
            excluded.append({"source_id": r["limit_id"], "kind": "ad_limit",
                             "reason": f"effective_on {r['effective_on']} is after as_of {as_of}"})
            continue
        k = (r["scope_id"], r["ad_id"])
        cur = best.get(k)
        if cur is None or (r["effective_on"], r["reported_on"], r["limit_id"]) > (
                cur["effective_on"], cur["reported_on"], cur["limit_id"]):
            best[k] = r
    history = []
    for r in visible:
        k = (r["scope_id"], r["ad_id"])
        cur = best.get(k)
        status = ("effective" if cur is r else
                  "not_yet_effective" if r["effective_on"] > as_of else "superseded")
        history.append(dict(r, status=status, superseded_by=None if status != "superseded" else cur["limit_id"]))
    return list(best.values()), history


def load_evidence(request: dict, extra_delivery_ids: tuple[str, ...] | list[str] = ()) -> Evidence:
    case_id, as_of = request["case_id"], request["as_of"]
    campaign_id = request["campaign_id"]
    excluded: list[dict] = []

    scopes = [s for s in _table("case_scopes") if s["case_id"] == case_id]
    scope_ids = {s["scope_id"] for s in scopes}
    ads = {a["ad_id"]: a for a in _table("ads") if a["campaign_id"] == campaign_id}

    deliveries = []
    for d in _table("delivery_report"):
        if d["scope_id"] in scope_ids:
            if d["delivery_date"] <= as_of:
                deliveries.append(d)
            else:
                excluded.append({"source_id": d["delivery_id"], "kind": "delivery",
                                 "reason": f"delivery_date {d['delivery_date']} is after as_of {as_of}"})
    delivery_ids = {d["delivery_id"] for d in deliveries}
    peer_ids = {aid for aid, a in ads.items() if a["ad_source"] == "peer"}
    peer_deliveries = [d for d in _table("delivery_report")
                       if d["ad_id"] in peer_ids and d["scope_id"] not in scope_ids
                       and d["delivery_date"] <= as_of]

    outcomes = _latest_by([o for o in _table("outcome_reports") if o["delivery_id"] in delivery_ids],
                          ("delivery_id", "event"), as_of, "outcome_report", excluded)
    secondary = _latest_by([s for s in _table("secondary_reports") if s["delivery_id"] in delivery_ids],
                           ("delivery_id", "metric"), as_of, "secondary_report", excluded)
    limits, limit_history = effective_limits(
        [lim for lim in _table("ad_limits") if lim["scope_id"] in scope_ids], as_of, excluded)

    ab_rows = []
    for a in _table("ab_tests"):
        if a["delivery_id"] in delivery_ids:
            if _visible(a["reported_on"], as_of):
                ab_rows.append(a)
            else:
                excluded.append({"source_id": a["comparison_id"], "kind": "ab_test",
                                 "reason": f"reported_on {a['reported_on']} is after as_of {as_of}"})
    segments = []
    for s in _table("video_segment_metrics"):
        if s["delivery_id"] in delivery_ids:
            if _visible(s["reported_on"], as_of):
                segments.append(s)
            else:
                excluded.append({"source_id": s["segment_report_id"], "kind": "video_segment",
                                 "reason": f"reported_on {s['reported_on']} is after as_of {as_of}"})

    references = []
    all_scopes = {s["scope_id"]: s for s in _table("case_scopes")}
    for did in extra_delivery_ids:
        d = next((x for x in _table("delivery_report") if x["delivery_id"] == did), None)
        if d is None:
            continue
        ref_ex: list[dict] = []
        references.append({
            "delivery": d,
            "visible": d["delivery_date"] <= as_of,
            "scope": all_scopes.get(d["scope_id"]),
            "ad": next((a for a in _table("ads") if a["ad_id"] == d["ad_id"]), None),
            "outcomes": _latest_by([o for o in _table("outcome_reports") if o["delivery_id"] == did],
                                   ("delivery_id", "event"), as_of, "outcome_report", ref_ex),
            "secondary": _latest_by([x for x in _table("secondary_reports") if x["delivery_id"] == did],
                                    ("delivery_id", "metric"), as_of, "secondary_report", ref_ex),
            "hidden": ref_ex,
        })

    brief_path = brief_index().get(campaign_id)
    brief = brief_path.read_text(encoding="utf-8") if brief_path else ""
    return Evidence(case_id=case_id, as_of=as_of, request=request, brief=brief, scopes=scopes,
                    ads=ads, deliveries=deliveries, outcomes=outcomes, secondary=secondary,
                    limits=limits, limit_history=limit_history, ab_tests=ab_rows,
                    segments=segments, peer_deliveries=peer_deliveries, excluded=excluded,
                    references=references)


def row_dict(ev: Evidence) -> dict[str, Any]:
    """Compact JSON-safe view for traces."""
    return {
        "case_id": ev.case_id, "as_of": ev.as_of,
        "scopes": ev.scopes, "ads": list(ev.ads.values()), "deliveries": ev.deliveries,
        "outcomes": ev.outcomes, "secondary": ev.secondary, "limits": ev.limits,
        "limit_history": ev.limit_history, "ab_tests": ev.ab_tests, "segments": ev.segments,
        "excluded": ev.excluded,
    }
