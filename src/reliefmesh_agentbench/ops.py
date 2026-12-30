"""Operations after the inbox: quantities by the Sphere minimum standards, questions for missing details, matching
requests to stock, team plans, delivery tracking, reply drafts, progress and donor reports, delay by language and
area, masking and data retention, and HXL export.

Every allocation and plan is a proposal for a person to approve.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

# Sphere Handbook minimums (2018 edition): water for drinking, cooking and hygiene, food energy, covered living space.
SPHERE = {"water_litres_per_person_day": 15, "kcal_per_person_day": 2100, "covered_m2_per_person": 3.5}
BLUE, YELLOW, GREEN, RED = "#1F5AA6", "#F2B705", "#5BAE5B", "#D62828"


def household_size(text: str) -> Optional[int]:
    m = re.search(r"\b(\d{1,2})\s*(?:people|persons|members|family members|log|afraad|bande|افراد|لوگ)\b", text, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"\bfamily of (\d{1,2})\b", text, re.I)
    return int(m.group(1)) if m else None


def sphere_quantities(people: int, days: int = 7) -> Dict[str, float]:
    """What a household needs for `days` at the Sphere minimums."""
    return {
        "water_litres": people * SPHERE["water_litres_per_person_day"] * days,
        "kcal": people * SPHERE["kcal_per_person_day"] * days,
        "covered_m2": people * SPHERE["covered_m2_per_person"],
    }


MISSING_Q = {
    "en": {
        "people": "How many people are in your household?",
        "place": "Where are you (village, area, landmark)?",
        "need": "What do you need most right now?",
    },
    "ur-roman": {
        "people": "Aap ke ghar mein kitne afraad hain?",
        "place": "Aap kahan hain (gaon, ilaqa, nishani)?",
        "need": "Is waqt sab se zyada kis cheez ki zaroorat hai?",
    },
    "ur": {
        "people": "آپ کے گھر میں کتنے افراد ہیں؟",
        "place": "آپ کہاں ہیں (گاؤں، علاقہ، نشانی)؟",
        "need": "اس وقت سب سے زیادہ کس چیز کی ضرورت ہے؟",
    },
}


def missing_questions(row: Dict, lang: str = "ur-roman") -> List[str]:
    q = MISSING_Q.get(lang, MISSING_Q["en"])
    out = []
    if not household_size(row.get("text", "")):
        out.append(q["people"])
    if not (row.get("area") or row.get("place")):
        out.append(q["place"])
    if not row.get("needs"):
        out.append(q["need"])
    return out


ITEM_FOR = {
    "water": "water_units",
    "food": "food_packs",
    "shelter": "shelter_kits",
    "medical": "medical_referral",
    "children_elderly": "hygiene_kits",
}


def allocate(queue: List[Dict], stock: Dict[str, int]) -> List[Dict]:
    """Life-critical first, then by score: one unit of the matching item per request while stock lasts; medical and
    rescue needs go to a person, never to stock."""
    left = dict(stock)
    out = []
    for r in queue:
        needs = [n.strip() for n in (r.get("needs") or "").split(",") if n.strip()]
        give, short = [], []
        for n in needs:
            item = ITEM_FOR.get(n)
            if not item or item == "medical_referral":
                continue
            if left.get(item, 0) > 0:
                left[item] -= 1
                give.append(item)
            else:
                short.append(item)
        out.append(
            {
                "phone": r.get("phone", ""),
                "route": r.get("route", ""),
                "proposed": ", ".join(give),
                "short_of": ", ".join(short),
                "person_needed": bool({"rescue", "medical", "missing"} & set(needs)),
                "approved": "",
            }
        )
    return out


def team_plan(rows: List[Dict], teams: List[str], per_team: int = 15) -> List[Dict]:
    """Group requests by area and share areas across teams, the busiest areas first (a proposal to approve)."""
    by_area = defaultdict(list)
    for r in rows:
        by_area[(r.get("area") or "unknown").strip().lower()].append(r)
    areas = sorted(by_area, key=lambda a: -len(by_area[a]))
    plan, load = [], {t: 0 for t in teams}
    for a in areas:
        t = min(teams, key=lambda x: load[x])
        n = len(by_area[a])
        load[t] += n
        plan.append({"team": t, "area": a, "requests": n, "over_capacity": load[t] > per_team})
    return plan


def deliveries(log_rows: List[Dict]) -> Dict:
    """From a delivery log (phone, item, status: delivered | not found | refused | pending)."""
    st = Counter(r.get("status", "pending").strip().lower() for r in log_rows)
    total = sum(st.values())
    return {"total": total, **dict(st), "delivered_share": round(st.get("delivered", 0) / total, 3) if total else 0.0}


REPLY = {
    "en": "We have received your message ({ref}). A team member will contact you. If anyone is in danger now, call 1122.",
    "ur-roman": "Aap ka paigham ({ref}) mil gaya hai. Hamari team aap se rabta karegi. Agar kisi ki jaan ko khatra hai "
    "to foran 1122 par call karein.",
    "ur": "آپ کا پیغام ({ref}) موصول ہو گیا ہے۔ ہماری ٹیم آپ سے رابطہ کرے گی۔ اگر کسی کی جان کو خطرہ ہے تو فوراً 1122 پر کال کریں۔",
}


def reply(row: Dict, lang: str = "ur-roman") -> str:
    ref = hashlib.sha1(str(row.get("phone", "")).encode()).hexdigest()[:6].upper()
    return REPLY.get(lang, REPLY["en"]).format(ref=ref)


def progress(queue: List[Dict], delivered_phones: set) -> Dict:
    done = [r for r in queue if r.get("phone") in delivered_phones]
    crit_open = [r for r in queue if r.get("route") == "person now" and r.get("phone") not in delivered_phones]
    return {
        "requests": len(queue),
        "done": len(done),
        "pending": len(queue) - len(done),
        "life_critical_open": len(crit_open),
    }


def delays(rows: List[Dict], by: str = "language") -> List[Dict]:
    """Hours from first message to first contact per group (language or area): slower groups are a warning sign."""
    g = defaultdict(list)
    for r in rows:
        if r.get("first_time") and r.get("contact_time"):
            h = (datetime.fromisoformat(r["contact_time"]) - datetime.fromisoformat(r["first_time"])).total_seconds()
            g[r.get(by) or "unknown"].append(h / 3600)
    return sorted(
        [{"group": k, "requests": len(v), "median_hours": round(sorted(v)[len(v) // 2], 1)} for k, v in g.items()],
        key=lambda x: -x["median_hours"],
    )


def mask(row: Dict) -> Dict:
    out = dict(row)
    if out.get("phone"):
        p = re.sub(r"\D", "", out["phone"])
        out["phone"] = ("*" * max(0, len(p) - 3)) + p[-3:]
    for k in ("text", "name", "address"):
        if out.get(k):
            out[k] = re.sub(r"\+?\d[\d ()-]{8,}\d", "[phone]", re.sub(r"\b\d{5}-\d{7}-\d\b", "[cnic]", out[k]))
    out.pop("name", None)
    return out


def retain(rows: List[Dict], days: int, now: Optional[datetime] = None, time_key: str = "last_time") -> List[Dict]:
    """Keep only records newer than `days`; older personal data is dropped, as data minimisation asks."""
    now = now or datetime.now()
    keep = []
    for r in rows:
        try:
            t = datetime.fromisoformat(str(r.get(time_key, ""))[:19])
        except ValueError:
            keep.append(r)
            continue
        if now - t <= timedelta(days=days):
            keep.append(r)
    return keep


def hxl(rows: List[Dict], path: Path) -> None:
    """Humanitarian Exchange Language: a header row, then a row of HXL hashtags, then the (masked) data."""
    cols = [
        ("date", "#date"),
        ("area", "#loc+name"),
        ("needs", "#sector"),
        ("people", "#affected+ind"),
        ("route", "#status"),
        ("score", "#severity"),
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([c for c, _ in cols])
        w.writerow([t for _, t in cols])
        for r in rows:
            people = household_size(r.get("text", "")) or ""
            w.writerow(
                [
                    str(r.get("last_time", ""))[:10],
                    r.get("area", ""),
                    r.get("needs", ""),
                    people,
                    r.get("route", ""),
                    r.get("score", ""),
                ]
            )


def donor_report(queue: List[Dict], dels: Dict, lang: str = "en") -> str:
    need = Counter(n.strip() for r in queue for n in (r.get("needs") or "").split(",") if n.strip())
    people = sum(household_size(r.get("text", "")) or 0 for r in queue)
    if lang == "ur":
        lines = [
            "# امداد کی رپورٹ",
            "",
            f"{len(queue)} گھرانوں کی درخواستیں؛ تقریباً {people} افراد۔",
            f"ترسیل: {dels.get('delivered', 0)} مکمل ({dels.get('delivered_share', 0):.0%})۔",
            "",
            "## ضروریات",
            "",
        ]
        lines += [f"- {k}: {v}" for k, v in need.most_common()]
    else:
        lines = [
            "# Relief report",
            "",
            f"{len(queue)} households asked for help (about {people} people counted).",
            f"Deliveries: {dels.get('delivered', 0)} completed ({dels.get('delivered_share', 0):.0%}).",
            "",
            "## Needs",
            "",
        ] + [f"- {k}: {v}" for k, v in need.most_common()]
        lines += ["", "Figures come from messages received; they are not a needs assessment of the whole area."]
    return "\n".join(lines) + "\n"


def needs_chart(queue: List[Dict]) -> str:
    need = Counter(n.strip() for r in queue for n in (r.get("needs") or "").split(",") if n.strip()).most_common()
    top = max([n for _, n in need] + [1])
    cols = [RED, BLUE, YELLOW, GREEN]
    bars = "".join(
        f'<text x="10" y="{40 + i * 24 + 13}" font-size="12">{k}</text><rect x="150" y="{40 + i * 24}" '
        f'width="{400 * n / top:.0f}" height="16" fill="{cols[i % 4]}"/>'
        for i, (k, n) in enumerate(need)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="{50 + 24 * len(need)}" '
        f'font-family="sans-serif"><text x="10" y="22" font-size="13">Requests by need</text>{bars}</svg>'
    )


__all__ = ["math", "json"]
