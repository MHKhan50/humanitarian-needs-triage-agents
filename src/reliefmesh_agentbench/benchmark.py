from .orchestrator import ReliefMeshOrchestrator
from .scenarios import INITIAL_STOCK, REQUESTS


def run_benchmark():
    agent = ReliefMeshOrchestrator()
    rows = []
    for i, req in enumerate(REQUESTS):
        r = agent.run(req, REQUESTS[:i], INITIAL_STOCK)
        rows.append(
            {
                "case_id": req["case_id"],
                "missing_fields": len(r["intake"]["missing_fields"]),
                "duplicate_flagged": bool(r["duplicate_check"]["possible_duplicates"]),
                "priority_band": r["priority"]["band"],
                "allocation_status": r["allocation"]["status"],
                "audit_passed": r["audit"]["passed"],
            }
        )
    n = len(rows)
    return {
        "benchmark": "ReliefMesh-AgentBench",
        "version": "0.1.0",
        "scenario_count": n,
        "duplicate_flag_rate": sum(x["duplicate_flagged"] for x in rows) / n,
        "audit_pass_rate": sum(x["audit_passed"] for x in rows) / n,
        "rows": rows,
        "limitations": "Six synthetic requests and fictional inventory only; smoke benchmark, not field validation.",
    }
