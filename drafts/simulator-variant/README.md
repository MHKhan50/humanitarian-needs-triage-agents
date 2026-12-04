# ReliefMesh-AgentBench v0.1.0
## Agentic humanitarian logistics under access disruption and resource scarcity

A reproducible synthetic benchmark for coordinating scarce relief supplies across crisis-affected communities.

### Why this problem?
Humanitarian operations face large-scale needs alongside constrained funding, insecurity, damaged infrastructure and disrupted access. UN and WFP reporting documents these pressures. This project studies whether coordinated agents can improve equitable, safe and auditable allocation.

### Research question
Under identical synthetic crisis scenarios, can a coordinated, safety-gated multi-agent policy reduce unmet need and geographic inequity without increasing unsafe-route assignments, compared with simpler baselines?

### Agent architecture
- NeedsAssessmentAgent: scores synthetic severity and demand.
- AccessRiskAgent: screens synthetic access-risk values.
- StockAgent: tracks hub inventory.
- EquityAgent: monitors fulfilment disparities.
- CoordinatorAgent: proposes auditable allocations.
- SafetyGateAgent: blocks assignments above a configured risk threshold.

### Scope and safeguards
Synthetic data only. This is not a live dispatch system, does not identify real routes, and makes no real-world safety claims. Never use outputs to dispatch people or aid. Real deployment would require validated local data, humanitarian partner governance, security review and human authorisation.

### Install and run (Python 3.9+)
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
reliefmesh demo
reliefmesh evaluate --scenarios 200 --seed 25
```

### Policies and metrics
Policies: `nearest_first`, `severity_first`, `coordinated_fair`.
Metrics: demand-weighted fulfilment, unmet demand, worst-served community fulfilment, inter-community fulfilment gap, unsafe-route assignment count, and distance-weighted cost.

All results are synthetic benchmark outcomes, not evidence of humanitarian impact.

### Research roadmap
Multi-period inventory; noisy needs reports; robust optimisation/MILP comparator; paired bootstrap confidence intervals; agent ablations; flood, earthquake, displacement and conflict scenario families; domain-expert review.

### Sources
- UN Geneva, Global Humanitarian Overview 2026: https://www.ungeneva.org/en/about/topics/humanitarian-affairs
- WFP Supply Chain: https://www.wfp.org/supply-chain
- WFP Anticipatory Action Strategy 2026–2029: https://www.wfp.org/publications/forecasts-action-wfps-global-anticipatory-action-strategy-2026-2029
- WFP Anticipatory Action Year in Focus 2025: https://www.wfp.org/publications/anticipatory-action-year-focus-2025

### License
MIT.
