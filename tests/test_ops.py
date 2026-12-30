from datetime import datetime

from reliefmesh_agentbench import ops
from reliefmesh_agentbench.inbox import triage
from reliefmesh_agentbench.ops_cli import main

ROWS = [
    {
        "id": "1",
        "phone": "03001234567",
        "time": "2027-08-20T10:00",
        "text": "Hamare 7 afraad hain, pani aur khana chahiye",
        "area": "Dadu",
    },
    {
        "id": "2",
        "phone": "03007654321",
        "time": "2027-08-20T10:05",
        "text": "Log phanse hue hain chhat par",
        "area": "Sehwan",
    },
    {"id": "3", "phone": "03111111111", "time": "2027-08-20T10:07", "text": "Tent chahiye", "area": "Dadu"},
]


def test_sphere_and_questions():
    assert ops.household_size("Hamare 7 afraad hain") == 7 and ops.household_size("family of 5") == 5
    assert ops.sphere_quantities(7, 7) == {"water_litres": 735, "kcal": 102900, "covered_m2": 24.5}
    qs = ops.missing_questions({"text": "pani chahiye", "needs": "water"})
    assert len(qs) == 2 and "afraad" in qs[0]


def test_allocate_team_plan_deliveries():
    q = triage(ROWS)
    for r in q:
        r["area"] = {x["phone"]: x["area"] for x in ROWS}[r["phone"]]
    al = {a["phone"]: a for a in ops.allocate(q, {"water_units": 1, "food_packs": 0, "shelter_kits": 5})}
    assert al["03007654321"]["person_needed"] and al["03001234567"]["proposed"] == "water_units"
    assert "food_packs" in al["03001234567"]["short_of"]
    plan = ops.team_plan(q, ["A", "B"])
    assert plan[0]["area"] == "dadu" and plan[0]["requests"] == 2
    d = ops.deliveries([{"status": "delivered"}, {"status": "not found"}])
    assert d["delivered_share"] == 0.5
    assert ops.progress(q, {"03111111111"})["life_critical_open"] == 1


def test_reply_mask_retain_delays_hxl(tmp_path):
    assert "1122" in ops.reply({"phone": "1"}) and "1122" in ops.reply({"phone": "1"}, "ur")
    m = ops.mask({"phone": "03001234567", "text": "CNIC 35202-1234567-1", "name": "Ali"})
    assert m["phone"].endswith("567") and "*" in m["phone"] and "[cnic]" in m["text"] and "name" not in m
    old = [{"last_time": "2027-01-01T00:00"}, {"last_time": "2027-08-19T00:00"}]
    assert len(ops.retain(old, 30, datetime(2027, 8, 20))) == 1
    dl = ops.delays(
        [
            {"language": "ur", "first_time": "2027-08-20T10:00", "contact_time": "2027-08-20T16:00"},
            {"language": "en", "first_time": "2027-08-20T10:00", "contact_time": "2027-08-20T11:00"},
        ]
    )
    assert dl[0]["group"] == "ur" and dl[0]["median_hours"] == 6.0
    ops.hxl([{"area": "Dadu", "needs": "water", "text": "5 people", "route": "queue"}], tmp_path / "h.csv")
    lines = (tmp_path / "h.csv").read_text().splitlines()
    assert lines[1].startswith("#date,#loc+name") and ",5," in lines[2]


def test_reports_and_cli(tmp_path):
    q = triage(ROWS)
    assert "Relief report" in ops.donor_report(q, {"delivered": 1, "delivered_share": 0.33})
    assert "امداد" in ops.donor_report(q, {}, "ur") and ops.needs_chart(q).startswith("<svg")
    msgs = tmp_path / "m.csv"
    msgs.write_text("id,phone,time,text,area\n1,0300,2027-08-20T10:00,pani chahiye 5 log,Dadu\n")
    stock = tmp_path / "s.csv"
    stock.write_text("item,quantity\nwater_units,3\n")
    assert main([str(msgs), "--stock", str(stock), "--teams", "A,B", "--out", str(tmp_path / "o")]) == 0
    for f in ("queue_masked.csv", "allocation_proposal.csv", "team_plan.csv", "donor_report.md", "requests_hxl.csv"):
        assert (tmp_path / "o" / f).exists(), f
