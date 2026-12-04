# Humanitarian Needs Triage Agents

Version `0.1.0`

This repository has two parts:

| Part | Folder | What it does |
|---|---|---|
| Request simulator (ReliefMesh) | repository root | Synthetic assistance requests: missing fields, duplicate flags, evidence-linked guidance, explainable urgency and stock-constrained allocation proposals |
| Yemen case study (YemenRelief) | `case-studies/yemen/` | Area- and sector-level humanitarian needs in Yemen, ranked with a transparent scoring policy |

Both parts are non-military coordination support and flag every recommendation for human review.

## Request simulator

A multi-agent humanitarian response coordination research prototype. It processes synthetic assistance requests, checks missing information, flags possible duplicates, retrieves fictional guidance, ranks urgency transparently, proposes stock-constrained allocations, and audits the proposal.

## Agents
1. Intake: normalizes requests and detects missing fields.
2. Deduplication: flags similar location/category reports; never deletes them.
3. Evidence: retrieves synthetic response guidance with evidence IDs.
4. Priority: calculates an explainable urgency/vulnerability/completeness score.
5. Allocation: proposes quantities within a fictional stock ledger.
6. Equity & Safety Auditor: checks missing evidence and requires human approval.

## Safety boundary
All requests, locations, people, guidance, and inventory are synthetic. No live emergency dispatch, real aid distribution, personal data, or external agency integration. It does not provide emergency, medical, or legal advice and never approves allocations automatically. In a real emergency contact local emergency services and established relief organisations.

## macOS / VS Code setup
Clone the repository, open the `humanitarian-needs-triage-agents` folder in VS Code, then run:

```bash
/opt/homebrew/bin/python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest -q
reliefmesh demo
reliefmesh benchmark --output reports/benchmark.json
```

Use `python3` if Python 3.11 is not installed at that path.

## Research questions
Can agent decomposition improve duplicate detection and missing-field identification? Can explainable priority ranking improve consistency? Can an allocation agent respect hard stock constraints while an independent auditor catches unsupported proposals?

## Evaluation roadmap
Expand synthetic scenarios with noisy descriptions, duplicate reports, conflicting requests, missing data, and stock shocks. Compare single-pass, rule-based, and multi-agent baselines. Evaluate duplicate precision/recall/F1, NDCG@K, unmet-need rate, stock violations, allocation disparity, abstention, latency, and cost. Obtain humanitarian logistics expert review before making empirical claims.

Current six-case results are smoke-test diagnostics, not field validation.

## Status

Version 0.1.0, research prototype. 6 tests pass at the root and 4 in `case-studies/yemen/`. All requests and stock are synthetic, so no result here is a field-validated claim.
