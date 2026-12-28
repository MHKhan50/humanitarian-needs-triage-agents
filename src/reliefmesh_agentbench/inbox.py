"""Relief inbox triage: messages from people asking for help (SMS, WhatsApp, a hotline log) in English, Roman Urdu
or Urdu, sorted so that life-critical ones reach a person first.

    python -m reliefmesh_agentbench.inbox messages.csv --out queue.csv
    messages.csv: id,phone,time,text  (more columns are kept)

Why rules and not the study's classifier: the study (README, real-data section) trains on English translations
and finds that rare, life-critical needs (medical help, search and rescue, missing people) are found poorly and
that models trained on other sources miss direct requests. A relief desk in Pakistan receives direct messages in
Roman Urdu and Urdu. So this tool uses transparent word lists in all three, shows which words matched, and
follows the study's third finding: any message with a life-critical need is marked "person now", never handled
by the tool alone. Repeated messages from the same number are grouped, not dropped.
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from typing import Dict, List

LEXICON = {
    # need: (life_critical, words in English / Roman Urdu / Urdu)
    "rescue": (
        True,
        [
            "trapped",
            "stuck",
            "rescue",
            "roof",
            "drowning",
            "phanse",
            "phans",
            "phansay",
            "phanse hue",
            "chhat pe",
            "chat pe",
            "doob",
            "bachao",
            "bachaen",
            "boat",
            "kashti",
            "پھنسے",
            "بچاؤ",
            "ڈوب",
            "چھت",
        ],
    ),
    "medical": (
        True,
        [
            "injured",
            "bleeding",
            "unconscious",
            "pregnant",
            "labour",
            "labor",
            "snake",
            "doctor",
            "zakhmi",
            "behosh",
            "haamla",
            "hamla",
            "dard-e-zeh",
            "saanp",
            "sanp",
            "bukhar",
            "dast",
            "cholera",
            "dawai",
            "زخمی",
            "بے ہوش",
            "حاملہ",
            "سانپ",
            "ڈاکٹر",
            "دوائی",
        ],
    ),
    "missing": (
        True,
        [
            "missing",
            "lost child",
            "cannot find",
            "laapata",
            "lapata",
            "gum ho",
            "gumshuda",
            "nahi mil raha",
            "nahi mil rahi",
            "لاپتہ",
            "گمشدہ",
        ],
    ),
    "water": (False, ["water", "thirsty", "paani", "pani", "peene ka", "پانی"]),
    "food": (
        False,
        [
            "food",
            "hungry",
            "ration",
            "flour",
            "khana",
            "khaana",
            "aata",
            "atta",
            "bhook",
            "bhooke",
            "کھانا",
            "آٹا",
            "بھوک",
        ],
    ),
    "shelter": (
        False,
        [
            "shelter",
            "tent",
            "homeless",
            "house collapsed",
            "ghar gir",
            "ghar beh",
            "chhat nahi",
            "khema",
            "tambu",
            "ٹینٹ",
            "خیمہ",
            "گھر گر",
        ],
    ),
    "children_elderly": (
        False,
        [
            "baby",
            "infant",
            "children",
            "old mother",
            "elderly",
            "bachche",
            "bachay",
            "bacha",
            "bachi",
            "boorhe",
            "buzurg",
            "ammi",
            "بچے",
            "بزرگ",
        ],
    ),
}


def _rx(words):
    return re.compile(
        r"(?<![\w\u0600-\u06FF])("
        + "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
        + r")(?![\w\u0600-\u06FF])",
        re.I,
    )


RX = {k: (crit, _rx(ws)) for k, (crit, ws) in LEXICON.items()}


THANKS = re.compile(r"\b(thank|thanks|shukriya|shukria|jazakallah|meherbani)\b|شکریہ", re.I)
ASK = re.compile(
    r"\b(need|needs|please|help|chahiye|chahye|bhejo|bhejen|nahi hai|nahi mila|madad|send)\b|چاہیے|مدد", re.I
)


def classify(text: str) -> Dict:
    needs, words = [], {}
    for need, (crit, rx) in RX.items():
        hits = sorted({m.group(1).lower() for m in rx.finditer(text or "")})
        if hits:
            needs.append(need)
            words[need] = hits
    critical = [n for n in needs if RX[n][0]]
    if not critical and THANKS.search(text or "") and not ASK.search(text or ""):
        return {"needs": needs, "critical": [], "words": words, "score": 0, "route": "read (thanks, no request)"}
    # basic needs with small children or elderly people are more urgent; never life-critical on their own
    score = (
        100
        if critical
        else (40 + 10 * len(needs) + (20 if "children_elderly" in needs and len(needs) > 1 else 0) if needs else 0)
    )
    return {
        "needs": needs,
        "critical": critical,
        "words": words,
        "score": min(100, score),
        "route": "person now" if critical else ("queue" if needs else "read (no need recognised)"),
    }


def triage(rows: List[Dict]) -> List[Dict]:
    by_phone = defaultdict(list)
    for r in rows:
        by_phone[(r.get("phone") or r.get("id", "")).strip()].append(r)
    out = []
    for phone, msgs in by_phone.items():
        text = " ".join(m.get("text", "") for m in msgs)
        c = classify(text)
        out.append(
            {
                "phone": phone,
                "messages": len(msgs),
                "first_id": msgs[0].get("id", ""),
                "last_time": msgs[-1].get("time", ""),
                "route": c["route"],
                "score": c["score"],
                "needs": ", ".join(c["needs"]),
                "matched": "; ".join(f"{k}: {', '.join(v)}" for k, v in c["words"].items()),
                "text": " | ".join(m.get("text", "") for m in msgs)[:500],
            }
        )
    order = {"person now": 0, "queue": 1, "read (no need recognised)": 2, "read (thanks, no request)": 3}
    return sorted(out, key=lambda r: (order[r["route"]], -r["score"], -r["messages"]))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reliefmesh inbox")
    ap.add_argument("messages")
    ap.add_argument("--out", default="queue.csv")
    a = ap.parse_args(argv)
    with open(a.messages, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    q = triage(rows)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(q[0]) if q else ["phone"])
        w.writeheader()
        w.writerows(q)
    n = sum(r["route"] == "person now" for r in q)
    print(f"{len(rows)} messages from {len(q)} senders: {n} for a person now -> {a.out}")
    for r in q[:10]:
        print(f"  [{r['route']}] {r['phone']} ({r['messages']} msg) {r['needs'] or '-'}: {r['text'][:80]}")
    return q


if __name__ == "__main__":
    main()
