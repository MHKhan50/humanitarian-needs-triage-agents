"""What-if runs for the relief plan: the real queue from the inbox, played out day by day against stock, daily
supply arrivals and team capacity, under three rules for who is served first.

- first come: in the order messages arrived;
- most urgent: life-critical and vulnerable households first (the inbox order);
- fair by area: the most urgent household in each area in turn, so no area waits far longer than the others.

For each rule: households served per day, the day the last life-critical household was reached, median and worst
wait, and the wait gap between areas. It is a planning aid with the numbers you give it; it does not dispatch
anyone, and the plan is approved by people.
"""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict, deque
from pathlib import Path
from typing import Dict, List

from .ops import ITEM_FOR

BLUE, YELLOW, GREEN, RED = "#1F5AA6", "#F2B705", "#5BAE5B", "#D62828"


def _needs(r: Dict) -> List[str]:
    return [n.strip() for n in (r.get("needs") or "").split(",") if n.strip()]


def _order(queue: List[Dict], rule: str) -> List[Dict]:
    if rule == "first come":
        return sorted(queue, key=lambda r: (r.get("last_time") or "", r.get("first_id") or ""))
    if rule == "most urgent":
        return list(queue)
    by: Dict[str, deque] = defaultdict(deque)
    for r in queue:
        by[r.get("area") or "?"].append(r)
    out = []
    while any(by.values()):
        for a in sorted(by):
            if by[a]:
                out.append(by[a].popleft())
    return out


def run(queue: List[Dict], stock: Dict[str, int], daily: Dict[str, int], teams: int, per_team: int,
        rule: str, days: int = 14) -> Dict:
    waiting = [r for r in _order(queue, rule) if r.get("route") in ("person now", "queue")]
    left = dict(stock)
    served: List[Dict] = []
    per_day = []
    for day in range(1, days + 1):
        if day > 1:
            for k, v in daily.items():
                left[k] = left.get(k, 0) + v
        cap, today, still = teams * per_team, 0, []
        for r in waiting:
            items = [ITEM_FOR[n] for n in _needs(r) if ITEM_FOR.get(n) not in (None, "medical_referral")]
            if today < cap and all(left.get(i, 0) > 0 for i in items):
                for i in items:
                    left[i] -= 1
                today += 1
                served.append({**r, "day": day})
            else:
                still.append(r)
        waiting = still
        per_day.append(today)
    crit = [s["day"] for s in served if s.get("route") == "person now"]
    waits = [s["day"] for s in served]
    by_area = defaultdict(list)
    for s in served:
        by_area[s.get("area") or "?"].append(s["day"])
    area_median = {a: statistics.median(v) for a, v in by_area.items()}
    return {"rule": rule, "served": len(served), "not_served": len(waiting), "per_day": per_day,
            "last_critical_day": max(crit) if crit else None,
            "critical_not_served": sum(r.get("route") == "person now" for r in waiting),
            "median_wait": statistics.median(waits) if waits else None, "worst_wait": max(waits) if waits else None,
            "area_gap": round(max(area_median.values()) - min(area_median.values()), 1) if len(area_median) > 1 else 0,
            "stock_left": left}


def compare(queue, stock, daily, teams, per_team, days=14) -> List[Dict]:
    return [run(queue, stock, daily, teams, per_team, r, days) for r in ("first come", "most urgent", "fair by area")]


def markdown(res: List[Dict]) -> str:
    lines = ["# Relief plan: what if", "", "A planning aid with the numbers given; people approve every delivery.", "",
             "| Rule | Served | Not served | Life-critical reached by day | Life-critical not served | Median wait "
             "(days) | Worst wait | Gap between areas (days) |", "|---|---|---|---|---|---|---|---|"]
    for r in res:
        lines.append(f"| {r['rule']} | {r['served']} | {r['not_served']} | {r['last_critical_day'] or '-'} | "
                     f"{r['critical_not_served']} | {r['median_wait'] or '-'} | {r['worst_wait'] or '-'} | {r['area_gap']} |")
    return "\n".join(lines) + "\n"


def chart(res: List[Dict], w: int = 640, h: int = 300) -> str:
    cols = [YELLOW, RED, GREEN]
    days = len(res[0]["per_day"])
    cum = [[sum(r["per_day"][: i + 1]) for i in range(days)] for r in res]
    top = max(max(c) for c in cum) or 1
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif" font-size="11">',
           '<text x="10" y="16">Households served (cumulative) by day</text>',
           f'<line x1="40" x2="{w - 10}" y1="{h - 40}" y2="{h - 40}" stroke="{BLUE}"/>']
    for c, col, r in zip(cum, cols, res):
        pts = " ".join(f"{40 + i * (w - 60) / max(days - 1, 1):.1f},{h - 40 - (h - 80) * v / top:.1f}" for i, v in enumerate(c))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="3"/>')
    for i, (col, r) in enumerate(zip(cols, res)):
        out.append(f'<rect x="{50 + i * 170}" y="{h - 22}" width="12" height="12" fill="{col}"/>'
                   f'<text x="{67 + i * 170}" y="{h - 12}">{r["rule"]}</text>')
    out.append("</svg>")
    return "\n".join(out)


def read_queue(path: Path) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))
