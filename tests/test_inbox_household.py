from reliefmesh_agentbench import inbox


def test_disability_or_pregnancy_counts_as_vulnerable():
    c = inbox.classify("khana chahiye, ghar mein ek maazoor beta hai")
    assert c["vulnerable"] and c["route"] == "queue"
    plain = inbox.classify("khana chahiye")
    assert c["score"] > plain["score"]


def test_vulnerable_first_within_same_score_band():
    rows = [{"id": "1", "phone": "A", "text": "khana chahiye paani chahiye"},
            {"id": "2", "phone": "B", "text": "khana chahiye, buzurg ammi hain"}]
    q = inbox.triage(rows)
    assert q[0]["phone"] == "B" and q[0]["vulnerable"] == "yes"


def test_same_address_from_two_phones_is_one_household():
    rows = [{"id": "1", "phone": "A", "address": "Basti Chak 12, Muzaffargarh", "text": "khana chahiye"},
            {"id": "2", "phone": "B", "address": "basti chak 12 muzaffargarh", "text": "tent nahi hai"},
            {"id": "3", "phone": "C", "text": "paani chahiye"}]
    q = inbox.triage(rows)
    assert len(q) == 2
    joined = next(r for r in q if r["messages"] == 2)
    assert joined["linked_phones"] in ("A", "B") and "shelter" in joined["needs"] or joined["needs"]


def test_field_page_offline_and_escaped():
    q = inbox.triage([{"id": "1", "phone": "A", "text": "<b>help</b> we are trapped on the roof"}])
    page = inbox.field_page(q)
    assert "localStorage" in page and "try{" in page and "<b>help</b>" not in page


def test_plural_rescue_words_from_social_media():
    c = inbox.classify("Families stranded on roofs in Nowshera, need boats")
    assert c["route"] == "person now" and "rescue" in c["needs"]


def test_several_channels_and_voice_messages(tmp_path):
    (tmp_path / "sms.csv").write_text("id,phone,time,text\n1,0300,06:00,khana chahiye\n")
    (tmp_path / "whatsapp.csv").write_text("id,phone,time,text,audio\n2,0301,06:05,,note1.ogg\n3,0302,06:06,,note2.ogg\n")
    heard = {"note1.ogg": "hum chhat pe phanse hue hain"}

    def hear(path):
        name = path.rsplit("/", 1)[-1]
        if name not in heard:
            raise RuntimeError("no model")
        return heard[name]

    rows = inbox.load([str(tmp_path / "sms.csv"), str(tmp_path / "whatsapp.csv")], hear=hear)
    assert {r["channel"] for r in rows} == {"sms", "whatsapp"}
    q = inbox.triage(rows)
    top = q[0]
    assert top["phone"] == "0301" and top["route"] == "person now" and top["channels"] == "whatsapp"
    unheard = next(r for r in q if r["listen"] == "yes")
    assert unheard["route"] == "person now" and "listen to voice message" in unheard["needs"]
