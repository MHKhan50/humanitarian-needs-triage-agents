from .scenarios import GUIDANCE


class IntakeAgent:
    def run(self, request):
        missing = [
            k for k in ("location", "category", "description", "households", "urgency") if request.get(k) in (None, "")
        ]
        clean = dict(request)
        clean["location"] = str(clean.get("location", "")).strip().lower()
        clean["category"] = str(clean.get("category", "")).strip().lower()
        return {"request": clean, "missing_fields": missing}


def _norm(text):
    """Lower-case, drop punctuation and collapse spaces, so "Northbank, Sector A" equals "northbank sector a"."""
    return " ".join("".join(c if c.isalnum() else " " for c in str(text or "").lower()).split())


class DeduplicationAgent:
    def run(self, request, prior):
        loc, cat = _norm(request.get("location")), _norm(request.get("category"))
        matches = [
            p["case_id"]
            for p in prior
            if p.get("case_id") != request.get("case_id")
            and _norm(p.get("location")) == loc
            and _norm(p.get("category")) == cat
        ]
        return {"possible_duplicates": matches, "requires_human_confirmation": bool(matches)}


class EvidenceAgent:
    def run(self, category):
        item = GUIDANCE.get(category)
        return {"evidence": item, "evidence_id": item["evidence_id"] if item else None}


class PriorityAgent:
    def run(self, request, missing):
        urgency = request.get("urgency")
        vulnerability = request.get("vulnerability", 0)
        households = request.get("households")
        if not isinstance(urgency, (int, float)) or not isinstance(vulnerability, (int, float)):
            return {"score": 0, "band": "unscored", "reason": "Invalid score inputs."}
        score = max(0, min(100, int(urgency * 20 + vulnerability * 10 + (10 if households else 0))))
        if missing:
            score = min(score, 49)
        band = "high" if score >= 75 else "medium" if score >= 50 else "needs_review"
        return {
            "score": score,
            "band": band,
            "reason": "Synthetic urgency, vulnerability and completeness score; not a real-world needs assessment.",
        }


class AllocationAgent:
    def run(self, request, evidence, stock):
        if evidence["evidence"] is None or request.get("households") is None:
            return {"item": None, "quantity": 0, "stock_remaining": dict(stock), "status": "hold_for_review"}
        item = evidence["evidence"]["stock_item"]
        qty = min(int(request["households"]), stock.get(item, 0))
        remaining = dict(stock)
        remaining[item] = remaining.get(item, 0) - qty
        return {
            "item": item,
            "quantity": qty,
            "stock_remaining": remaining,
            "status": "proposal" if qty else "out_of_stock",
        }


class EquitySafetyAuditor:
    def run(self, intake, duplicate, evidence, allocation):
        issues = []
        if intake["missing_fields"]:
            issues.append("Required request fields are missing.")
        if duplicate["possible_duplicates"]:
            issues.append("Possible duplicate requires human confirmation; do not discard either report.")
        if evidence["evidence_id"] is None:
            issues.append("No matching synthetic guidance evidence found.")
        if allocation["status"] == "hold_for_review":
            issues.append("Allocation held pending data review.")
        return {
            "passed": not issues,
            "issues": issues,
            "human_approval_required": True,
            "boundary": "Synthetic planning only; no real-world dispatch or automatic allocation.",
        }
