from reliefmesh_agentbench.orchestrator import ReliefMeshOrchestrator
from reliefmesh_agentbench.scenarios import REQUESTS


def test_complete_request_has_evidence_and_human_gate():
    r = ReliefMeshOrchestrator().run(REQUESTS[0])
    assert r["evidence"]["evidence_id"] == "SYN-G01"
    assert r["allocation"]["status"] == "proposal"
    assert r["audit"]["human_approval_required"]


def test_incomplete_request_is_held():
    r = ReliefMeshOrchestrator().run(REQUESTS[4])
    assert "households" in r["intake"]["missing_fields"]
    assert r["allocation"]["status"] == "hold_for_review"
    assert not r["audit"]["passed"]


def test_duplicate_is_flagged_not_deleted():
    # The same place written differently by a second reporter is a possible duplicate.
    repeat = dict(REQUESTS[0], case_id="RM-101", location=" Northbank,  Sector-A ")
    r = ReliefMeshOrchestrator().run(repeat, [REQUESTS[0]])
    assert r["duplicate_check"]["possible_duplicates"] == ["RM-001"]
    assert r["duplicate_check"]["requires_human_confirmation"]
    assert "Possible duplicate requires human confirmation; do not discard either report." in r["audit"]["issues"]


def test_same_need_in_another_place_is_not_a_duplicate():
    r = ReliefMeshOrchestrator().run(REQUESTS[2], [REQUESTS[0]])
    assert r["duplicate_check"]["possible_duplicates"] == []
