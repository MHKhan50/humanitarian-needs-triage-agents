# ReliefMesh research protocol v0.1.0

## Research question
Can a traceable multi-agent workflow improve humanitarian request triage, duplicate detection, and constrained resource planning while preserving human oversight?

## Current fixtures
Six synthetic requests, four fictional guidance records, and a synthetic stock ledger. No real locations, people, needs records, or agency data are included.

## Planned baselines
Single-pass keyword routing; rule-based priority scoring without agent decomposition; multi-agent workflow with deduplication, evidence, allocation, and audit ablations.

## Metrics
Duplicate precision/recall/F1; missing-field detection; ranking NDCG@K; stock constraint violations; unmet-need rate; allocation disparity; audit violation rate; abstention; latency and cost.

## Validation
Expand scenarios with noisy descriptions, duplicate reports, conflicting requests, missing values, and stock shocks. Freeze dataset splits and seeds. Obtain humanitarian logistics expert review and independent evaluation labels before empirical claims.

## Safety
Synthetic research prototype only. No automatic dispatch, allocation approval, or case closure. Every proposal requires human review. Current outputs are not field validation.
