from pathlib import Path

from reliefmesh_agentbench.inbox import classify, main, triage

EX = Path(__file__).resolve().parents[1] / "examples" / "messages.csv"


def test_life_critical_in_three_languages():
    assert classify("we are trapped on the roof")["route"] == "person now"
    assert classify("biwi haamla hai dard-e-zeh")["critical"] == ["medical"]
    assert classify("beta laapata hai")["critical"] == ["missing"]
    assert classify("ہم چھت پر پھنسے ہیں")["route"] == "person now"


def test_basic_needs_queue_with_children_first():
    a = classify("khana chahiye")
    b = classify("bachche bhooke hain khana chahiye")
    assert a["route"] == b["route"] == "queue" and b["score"] > a["score"]


def test_no_need_is_read_not_dropped():
    assert classify("Thank you for the ration yesterday")["route"] == "read (thanks, no request)"
    assert classify("shukriya, lekin aata khatam ho gaya, aur chahiye")["route"] == "queue"
    assert classify("thank you, please help we are trapped")["route"] == "person now"
    assert classify("ok")["route"] == "read (no need recognised)"


def test_words_must_match_whole_words():
    assert "rescue" not in classify("the paintbrush is on the desk")["needs"]  # 'desk' != 'dest'
    assert classify("Pakistan")["needs"] == []


def test_same_sender_grouped_and_order(capsys):
    q = main([str(EX), "--out", str(EX.parent / "_q.csv")])
    (EX.parent / "_q.csv").unlink()
    assert [r["route"] for r in q[:3]] == ["person now"] * 3
    one = next(r for r in q if r["phone"] == "03001110001")
    assert one["messages"] == 2 and "shelter" in one["needs"] and "food" in one["needs"]
    assert len(q) == 6


def test_matched_words_are_shown():
    q = triage([{"id": "1", "phone": "1", "text": "bachao hum doob rahe hain"}])
    assert "rescue: bachao, doob" in q[0]["matched"]
