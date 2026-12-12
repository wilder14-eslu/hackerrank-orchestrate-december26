"""Test-slot terms stated in an effective ad-limit record (signed test quotes).

Extracts cost per arm, setup fee, people needed / available per arm, daily
assignment rate, review days and start date, then computes feasibility:
    delivery_days = ceil(needed / per_day)
    result_date   = start + delivery_days + review_days   (start date is day zero)
Deadline comes from the question ("report by January 31"). 0 LLM calls.
"""
from __future__ import annotations

import math
import re
from datetime import date, timedelta

from tools.evidence import Evidence

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
MD = r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2})"


def _md(month: str, day: str, year: int) -> date:
    return date(year, MONTHS[month.lower()], int(day))


def _num(x: str) -> float:
    return float(x.replace(",", ""))


def _option(name, cost_total, per_arm, setup, needed, available, per_day, start, review, deadline, limit_id):
    cost = cost_total if cost_total is not None else (2 * per_arm + (setup or 0) if per_arm is not None else None)
    o = {"option": name, "limit_id": limit_id, "estimated_cost_usd": cost, "media_per_arm_usd": per_arm,
         "setup_fee_usd": setup, "needed_per_arm": needed, "available_per_arm": available,
         "assigned_per_arm_per_day": per_day, "review_days": review,
         "start_date": start.isoformat() if start else None}
    if needed and per_day:
        o["delivery_days"] = math.ceil(needed / per_day)
    if available is not None and needed is not None:
        o["enough_people"] = available >= needed
    if start and review is not None and "delivery_days" in o:
        rd = start + timedelta(days=o["delivery_days"] + review)
        o["result_date"] = rd.isoformat()
        if deadline:
            o["deadline"] = deadline.isoformat()
            o["fits_deadline"] = rd <= deadline
    return o


def parse_test_terms(ev: Evidence) -> list[dict]:
    year = int(ev.as_of[:4])
    q = ev.request["question"]
    m = re.search(r"by " + MD, q)
    deadline = _md(m.group(1), m.group(2), year) if m else None
    out = []
    for lim in ev.limit_history:
        if lim.get("status") != "effective":
            continue
        r = lim["reason"] or ""
        if "per arm" not in r and "each arm" not in r:
            continue
        start = None
        if (m := re.search(r"begins (\d{4}-\d{2}-\d{2})", r)):
            start = date.fromisoformat(m.group(1))
        elif (m := re.search(r"(?:test slot is|Start) " + MD, r)):
            start = _md(m.group(1), m.group(2), year)
        review = None
        if (m := re.search(r"[Aa]llow (\w+) (?:more )?days? after delivery", r)):
            review = WORDS.get(m.group(1).lower()) or (int(m.group(1)) if m.group(1).isdigit() else None)
        multi = list(re.finditer(
            r"(Standard|Accelerated) costs \$(\d+(?:\.\d+)?) total, needs (\d+)[^,]* per arm, "
            r"(?:has (\d+) available per arm in total, and delivers (\d+) per arm per day"
            r"|can deliver (\d+) per arm per day, and has (\d+) approved unique users per arm)", r))
        if multi:
            for mm in multi:
                per_day = int(mm.group(5) or mm.group(6))
                avail = int(mm.group(4) or mm.group(7))
                out.append(_option(mm.group(1), _num(mm.group(2)), None, None, int(mm.group(3)), avail,
                                   per_day, start, review, deadline, lim["limit_id"]))
            continue
        per_arm = setup = needed = avail = per_day = None
        if (m := re.search(r"\$(\d+(?:\.\d+)?) (?:for each arm|per arm)", r)):
            per_arm = _num(m.group(1))
        if (m := re.search(r"setup is \$(\d+(?:\.\d+)?) once|\$(\d+(?:\.\d+)?) (?:one-time )?setup", r)):
            setup = _num(m.group(1) or m.group(2))
        elif "no setup" in r:
            setup = 0.0
        if (m := re.search(r"(?:book|takes) (\d+) (?:distinct|unique) eligible \w+ per arm|must book (\d+)", r)):
            needed = int(m.group(1) or m.group(2))
        if (m := re.search(r"(\d+) available per arm", r)):
            avail = int(m.group(1))
        if (m := re.search(r"(\d+) (?:assigned )?per arm (?:per|each) day", r)):
            per_day = int(m.group(1))
        if per_arm is None and needed is None:
            continue
        out.append(_option("signed test slot", None, per_arm, setup, needed, avail, per_day, start, review,
                           deadline, lim["limit_id"]))
    return out
