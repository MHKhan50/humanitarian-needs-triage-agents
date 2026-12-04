# YemenRelief: Yemen Humanitarian Needs Triage

Version `0.1.0`

An Agentic AI research benchmark for **humanitarian needs triage and evidence-grounded coordination support**. It is deliberately non-military: it does not model combat, identify targets, infer troop positions, recommend routes through conflict zones, or optimise armed operations.

## Why this problem
Yemen's humanitarian situation is highly dynamic. ACAPS' country analysis reports major humanitarian needs and describes renewed conflict-related access constraints; IOM's November 2026 displacement tracking records food, shelter and financial support among prominent needs. These are examples of why humanitarian data must be source-attributed, time-stamped and reviewed before action.

## What works
- Reads a structured CSV of area/sector-level humanitarian needs.
- Validates records and ranks them with a transparent, deterministic scoring policy.
- Produces an agent-style coordination brief with source provenance.
- Flags every recommendation for human review.
- Includes tests and a reproducible CLI output.

## Run on macOS
```bash
python3 --version
# Python 3.9+
cd humanitarian-needs-triage-agents/case-studies/yemen
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
yemenrelief --input data/sample_needs.csv --output reports/priority_brief.json
```

## Research contribution
This is a baseline benchmark, not a deployed aid allocation system. Proposed research comparisons:
1. severity-only ranking;
2. transparent multi-factor heuristic (included);
3. evidence-retrieval agent with source freshness and contradiction checks;
4. human-in-the-loop workflow measuring time-to-review, correction rate and harmful recommendation rate.

Evaluate with scenario-level splits, source-age ablations, missing-data stress tests and expert-reviewed labels. Do not treat synthetic or illustrative records as ground truth.

## Data provenance and live-data caveat
`data/sample_needs.csv` is a small illustrative starter dataset assembled from the cited public reporting below; it is not an official consolidated needs assessment. Its numbers are source-reported indicators and may refer to different geographies or reporting periods. Never sum them as if mutually exclusive. Replace with properly licensed, harmonised records before empirical claims.

## Sources
- ACAPS, Yemen country analysis and updates (accessed 25 November 2026): https://www.acaps.org/en/countries/yemen
- IOM Displacement Tracking Matrix, Yemen IDP report, reporting period 1–7 November 2026: https://dtm.iom.int/dtm_download_track/107361?amp%3Bid=70186&amp%3Btype=node&file=1
- UN News, “World News in Brief: Vaccine crisis in Yemen” (26 November 2026): https://news.un.org/en/story/2026/11/1168871

## Ethical and operational boundaries
This software supports desk-based humanitarian prioritisation only. It must not be used to direct people into unsafe areas, disclose sensitive locations, identify individuals, assess combatants, or make autonomous resource-allocation decisions. Validate all data with qualified humanitarian organisations and apply do-no-harm principles.
