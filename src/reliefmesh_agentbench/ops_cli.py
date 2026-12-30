"""python -m reliefmesh_agentbench.ops_cli messages.csv --stock stock.csv [--teams "A,B,C"] [--deliveries log.csv]
    [--retain-days 90] [--lang ur]
messages.csv: id,phone,time,text[,area]; stock.csv: item,quantity; log.csv: phone,item,status
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from . import ops
from .inbox import triage


def _read(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["phone"])
        w.writeheader()
        w.writerows(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="reliefmesh ops")
    ap.add_argument("messages", type=Path)
    ap.add_argument("--stock", type=Path)
    ap.add_argument("--teams", default="")
    ap.add_argument("--deliveries", type=Path)
    ap.add_argument("--retain-days", type=int)
    ap.add_argument("--lang", default="en", choices=["en", "ur"])
    ap.add_argument("--out", type=Path, default=Path("out"))
    a = ap.parse_args(argv)
    rows = _read(a.messages)
    areas = {(r.get("phone") or r.get("id", "")).strip(): r.get("area", "") for r in rows}
    q = triage(rows)
    for r in q:
        r["area"] = areas.get(r["phone"], "")
        r["questions"] = " / ".join(ops.missing_questions(r))
        r["reply_draft"] = ops.reply(r)
    if a.retain_days:
        q = ops.retain(q, a.retain_days)
    a.out.mkdir(parents=True, exist_ok=True)
    _write(a.out / "queue_masked.csv", [ops.mask(r) for r in q])
    stock = {r["item"]: int(r["quantity"]) for r in _read(a.stock)} if a.stock else {}
    alloc = ops.allocate(q, stock)
    _write(a.out / "allocation_proposal.csv", alloc)
    if a.teams:
        _write(a.out / "team_plan.csv", ops.team_plan(q, [t.strip() for t in a.teams.split(",")]))
    dels = ops.deliveries(_read(a.deliveries)) if a.deliveries else {}
    (a.out / "donor_report.md").write_text(ops.donor_report(q, dels, a.lang), encoding="utf-8")
    (a.out / "needs.svg").write_text(ops.needs_chart(q), encoding="utf-8")
    ops.hxl([ops.mask(r) for r in q], a.out / "requests_hxl.csv")
    done = {r["phone"] for r in (_read(a.deliveries) if a.deliveries else []) if r.get("status") == "delivered"}
    (a.out / "progress.json").write_text(json.dumps(ops.progress(q, done), indent=1), encoding="utf-8")
    print(f"{len(q)} households; {sum(r['route'] == 'person now' for r in q)} for a person now; proposals in {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
