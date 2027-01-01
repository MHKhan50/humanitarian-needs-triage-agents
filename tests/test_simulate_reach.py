from reliefmesh_agentbench import inbox
from reliefmesh_agentbench import simulate as SIM


def q():
    rows = []
    for i in range(30):
        area = "North" if i < 20 else "South"
        text = "trapped on roof need rescue" if i % 10 == 0 else "need food and water"
        rows.append({"id": str(i), "phone": f"0300{i:07d}", "time": f"2026-08-20T{i // 2:02d}:{(i % 2) * 30:02d}", "text": text,
                     "area": area})
    out = inbox.triage(rows)
    areas = {r["phone"]: r["area"] for r in rows}
    for r in out:
        r["area"] = areas[r["phone"]]
    return out


def test_rules_differ_and_urgent_first_reaches_critical_sooner():
    res = {r["rule"]: r for r in SIM.compare(q(), {"food_packs": 10, "water_units": 10}, {"food_packs": 5,
                                                                                      "water_units": 5}, 1, 6, 10)}
    assert res["most urgent"]["last_critical_day"] == 1
    assert res["first come"]["last_critical_day"] > 1
    assert res["fair by area"]["area_gap"] < res["first come"]["area_gap"]
    svg = SIM.chart(list(res.values()))
    assert "#F2B705" in svg and "#D62828" in svg and "#5BAE5B" in svg


def test_households_without_phone_are_listed_for_visits():
    rows = [{"id": "f1", "phone": "", "channel": "field visit", "household": "House 12 Gali 3",
             "text": "paani aur khana chahiye", "area": "Dadu"},
            {"id": "s1", "phone": "03001234567", "text": "need food"}]
    qq = inbox.triage(rows)
    nophone = [r for r in qq if r["reach"]]
    assert len(nophone) == 1 and nophone[0]["area"] == "Dadu"
    assert "## Dadu (1)" in inbox.visit_list(qq)


def test_arabic_and_turkish_messages_are_understood():
    assert "rescue" in inbox.classify("عالقون تحت الأنقاض")["needs"]
    assert inbox.classify("Enkaz altında kaldık")["route"] == "person now"
