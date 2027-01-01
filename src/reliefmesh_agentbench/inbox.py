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
from pathlib import Path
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
            "roofs",
            "rooftop",
            "rooftops",
            "stranded",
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
            "boats",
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
    "disability_pregnancy": (
        False,
        [
            "disabled",
            "disability",
            "wheelchair",
            "blind",
            "deaf",
            "pregnant",
            "maazoor",
            "mazoor",
            "mazur",
            "apahij",
            "andha",
            "behra",
            "haamla",
            "hamla",
            "umeed se",
            "pregnancy",
            "معذور",
            "حاملہ",
        ],
    ),
}
VULNERABLE = ("children_elderly", "disability_pregnancy")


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
    from . import lexicon

    needs, words = [], {}
    for need, (crit, rx) in RX.items():
        hits = sorted({m.group(1).lower() for m in rx.finditer(text or "")})
        if hits:
            needs.append(need)
            words[need] = hits
    for need in lexicon.needs(text or ""):          # Arabic, Turkish, Persian, Pashto, Sindhi and more Urdu words
        if need in RX and need not in needs:
            needs.append(need)
            words[need] = ["(" + lexicon.script(text) + " keyword)"]
    critical = [n for n in needs if RX[n][0]]
    if not critical and THANKS.search(text or "") and not ASK.search(text or ""):
        return {"needs": needs, "critical": [], "words": words, "score": 0, "route": "read (thanks, no request)"}
    # basic needs with small children or elderly people are more urgent; never life-critical on their own
    vulnerable = [n for n in needs if n in VULNERABLE]
    basic = [n for n in needs if n not in VULNERABLE]
    score = 100 if critical else (40 + 10 * len(needs) + (20 if vulnerable and basic else 0) if needs else 0)
    return {
        "needs": needs,
        "critical": critical,
        "words": words,
        "score": min(100, score),
        "vulnerable": bool(vulnerable),
        "route": "person now" if critical else ("queue" if needs else "read (no need recognised)"),
    }


def _place(r: Dict) -> str:
    """A household key from an explicit household column or the written address, normalised."""
    raw = (r.get("household") or r.get("address") or r.get("location") or "").lower()
    return re.sub(r"[^\w\u0600-\u06FF]+", " ", raw).strip()


def triage(rows: List[Dict]) -> List[Dict]:
    """One row per household: messages from the same phone, and from different phones that give the same household
    id or the same address, are read together so one family is not served twice or missed."""
    by_phone = defaultdict(list)
    for r in rows:
        by_phone[(r.get("phone") or r.get("id", "")).strip()].append(r)
    groups: Dict[str, List[str]] = defaultdict(list)
    for phone, msgs in by_phone.items():
        key = next((_place(m) for m in msgs if _place(m)), "") or f"phone:{phone}"
        groups[key].append(phone)
    merged = {}
    for key, phones in groups.items():
        merged[phones[0]] = ([m for ph in phones for m in by_phone[ph]], phones)
    out = []
    for phone, (msgs, phones) in merged.items():
        no_phone = not any((m.get("phone") or "").strip() for m in msgs)
        text = " ".join(m.get("text", "") for m in msgs)
        c = classify(text)
        if any(m.get("voice") == "not transcribed" for m in msgs) and c["route"].startswith("read"):
            # a voice message nobody has heard could be a rescue call: a person listens now
            c = {**c, "route": "person now", "score": 90, "needs": c["needs"] + ["listen to voice message"]}
        out.append(
            {
                "phone": phone,
                "linked_phones": ", ".join(p for p in phones if p != phone),
                "channels": ", ".join(sorted({m.get("channel", "") for m in msgs} - {""})),
                "listen": "yes" if any(m.get("voice") == "not transcribed" for m in msgs) else "",
                "reach": "visit in person (no phone)" if no_phone else "",
                "area": next((m.get("area") or m.get("location") or "" for m in msgs if m.get("area") or m.get("location")),
                             ""),
                "vulnerable": "yes" if c.get("vulnerable") else "",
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
    return sorted(out, key=lambda r: (order[r["route"]], -r["score"], r["vulnerable"] != "yes", -r["messages"]))


def visit_list(queue: List[Dict]) -> str:
    """Households with no phone (reported by a neighbour, a community focal person or a field visit), grouped by
    area, so teams can reach them in person: an SMS reply would never arrive."""
    rows = [r for r in queue if r.get("reach")]
    by: Dict[str, List[Dict]] = defaultdict(list)
    for r in rows:
        by[r.get("area") or "area not given"].append(r)
    lines = ["# Households to visit in person (no phone)", ""]
    for area, rs in sorted(by.items()):
        lines += [f"## {area} ({len(rs)})", ""] + [f"- {r['route']}, needs {r['needs'] or '-'}: {r['text'][:160]}"
                                                  for r in rs] + [""]
    if not rows:
        lines.append("None: every household in the queue has a phone.")
    return "\n".join(lines) + "\n"


def field_page(queue: List[Dict], title: str = "Relief queue") -> str:
    """An offline page for field workers: the queue, a search box, and a Done mark kept on this phone only."""
    import html
    import json
    rows = "".join(
        f"<div class='c {('now' if r['route'] == 'person now' else 'q')}' data-id='{html.escape(r['phone'])}'>"
        f"<b>{html.escape(r['route'])}</b> · score {r['score']}" + (" · <b>vulnerable</b>" if r.get("vulnerable") else "") + (
            f" · <b>{html.escape(r['reach'])}</b>" if r.get("reach") else "")
        + f"<br>{html.escape(r['needs'] or '-')}<br><span class='t'>{html.escape(r['text'][:240])}</span><br>"
        f"<span class='s'>{html.escape(r['phone'])}" + (f" (+{html.escape(r['linked_phones'])})" if r.get("linked_phones")
                                                         else "") + f" · {r['messages']} msg</span>"
        f"<button onclick=\"done(this)\">Done</button></div>" for r in queue)
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>body{{font-family:system-ui,sans-serif;margin:0;font-size:18px}}
main{{max-width:760px;margin:auto;padding:12px}}input{{width:100%;font-size:18px;padding:10px}}
.c{{border-left:8px solid #F2B705;background:#f7f8fb;border-radius:10px;padding:10px;margin:10px 0}}
.c.now{{border-color:#D62828}}.c.done{{opacity:.45;border-color:#5BAE5B}}.t{{color:#333}}.s{{color:#666;font-size:15px}}
button{{float:right;font-size:17px;padding:8px 14px;border:0;border-radius:8px;background:#1F5AA6;color:#fff}}</style>
</head><body><main><h1>{html.escape(title)}</h1><input placeholder="Search need, place or number" oninput="f(this.value)">
<div id="q">{rows}</div><p class="s">Works offline. Done marks stay on this phone only. A person decides every delivery.</p>
</main><script>const K='relief-done';let d={{}};try{{d=JSON.parse(localStorage.getItem(K)||'{{}}')}}catch(e){{}}
function save(){{try{{localStorage.setItem(K,JSON.stringify(d))}}catch(e){{}}}}
document.querySelectorAll('.c').forEach(c=>{{if(d[c.dataset.id])c.classList.add('done')}});
function done(b){{const c=b.parentElement;c.classList.toggle('done');d[c.dataset.id]=c.classList.contains('done');save()}}
function f(v){{v=v.toLowerCase();document.querySelectorAll('.c').forEach(c=>c.style.display=c.innerText.toLowerCase().includes(v)?'':'none')}}
const _n={json.dumps(len(queue))};</script></body></html>"""


AUDIO = (".ogg", ".opus", ".mp3", ".m4a", ".wav", ".aac")


def transcribe(path: str, model: str = "small") -> str:
    """A voice message to text with faster-whisper (MIT), on this computer. Urdu, Punjabi, Pashto and English."""
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel(model, compute_type="int8").transcribe(path, vad_filter=True)
    return " ".join(s.text.strip() for s in segs).strip()


def load(paths: List[str], hear=None) -> List[Dict]:
    """Messages from several exports (SMS, WhatsApp, a web form...) in one list. The channel is the file's
    `channel` column or its name. A row with an audio file and no text is a voice message: it is transcribed when
    faster-whisper is installed, and otherwise marked for a person to listen to."""
    rows = []
    for path in paths:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                r = dict(r)
                r.setdefault("channel", Path(path).stem)
                r["channel"] = r.get("channel") or Path(path).stem
                audio = (r.get("audio") or r.get("voice") or "").strip()
                if audio and not (r.get("text") or "").strip():
                    if not Path(audio).is_absolute():
                        audio = str(Path(path).parent / audio)
                    try:
                        r["text"] = (hear or transcribe)(audio)
                        r["voice"] = "transcribed"
                    except (ImportError, OSError, RuntimeError, ValueError):
                        r["text"] = "[voice message: listen to it]"
                        r["voice"] = "not transcribed"
                rows.append(r)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reliefmesh inbox")
    ap.add_argument("messages", nargs="+", help="one or more CSV exports (SMS, WhatsApp, form); text or audio column")
    ap.add_argument("--out", default="queue.csv")
    ap.add_argument("--page", help="also write an offline page for field workers here")
    ap.add_argument("--visits", help="also write the households with no phone, by area, to visit in person")
    a = ap.parse_args(argv)
    rows = load(a.messages)
    q = triage(rows)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(q[0]) if q else ["phone"])
        w.writeheader()
        w.writerows(q)
    if a.page:
        Path(a.page).write_text(field_page(q), encoding="utf-8")
    if a.visits:
        Path(a.visits).write_text(visit_list(q), encoding="utf-8")
    n = sum(r["route"] == "person now" for r in q)
    print(f"{len(rows)} messages from {len(q)} senders: {n} for a person now -> {a.out}")
    for r in q[:10]:
        print(f"  [{r['route']}] {r['phone']} ({r['messages']} msg) {r['needs'] or '-'}: {r['text'][:80]}")
    return q


if __name__ == "__main__":
    main()
