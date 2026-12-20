from .agents import AllocationAgent, DeduplicationAgent, EquitySafetyAuditor, EvidenceAgent, IntakeAgent, PriorityAgent
from .scenarios import INITIAL_STOCK


class ReliefMeshOrchestrator:
    def __init__(self):
        self.intake = IntakeAgent()
        self.dedup = DeduplicationAgent()
        self.evidence = EvidenceAgent()
        self.priority = PriorityAgent()
        self.allocation = AllocationAgent()
        self.audit = EquitySafetyAuditor()

    def run(self, request, prior_requests=None, stock=None):
        prior_requests = prior_requests or []
        stock = dict(INITIAL_STOCK if stock is None else stock)
        intake = self.intake.run(request)
        req = intake["request"]
        duplicate = self.dedup.run(req, prior_requests)
        evidence = self.evidence.run(req["category"])
        priority = self.priority.run(req, intake["missing_fields"])
        allocation = self.allocation.run(req, evidence, stock)
        audit = self.audit.run(intake, duplicate, evidence, allocation)
        return {
            "case_id": req.get("case_id"),
            "intake": intake,
            "duplicate_check": duplicate,
            "evidence": evidence,
            "priority": priority,
            "allocation": allocation,
            "audit": audit,
        }
