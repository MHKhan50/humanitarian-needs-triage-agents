"""Synthetic humanitarian allocation environment; no real routes or people."""
from dataclasses import dataclass
from typing import Dict, List
import random

@dataclass(frozen=True)
class Hub:
    hub_id: str
    stock: int

@dataclass(frozen=True)
class Community:
    community_id: str
    demand: int
    severity: float
    access_risk: float
    distances: Dict[str, float]

@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    hubs: List[Hub]
    communities: List[Community]

def generate_scenarios(n=100, seed=25):
    if n < 1:
        raise ValueError("n must be at least 1")
    rng = random.Random(seed)
    scenarios = []
    for s in range(n):
        hubs = [Hub(f"H{i}", rng.randint(45, 100)) for i in range(3)]
        communities = []
        for c in range(8):
            distances = {h.hub_id: round(rng.uniform(1, 30), 2) for h in hubs}
            communities.append(Community(f"C{c}", rng.randint(15, 55),
                round(rng.uniform(.2, 1), 3), round(rng.random(), 3), distances))
        scenarios.append(Scenario(f"S{s:04d}", hubs, communities))
    return scenarios

def allocate(scenario, policy, risk_limit=.65):
    if policy not in {"nearest_first", "severity_first", "coordinated_fair"}:
        raise ValueError(f"Unknown policy: {policy}")
    if not 0 <= risk_limit <= 1:
        raise ValueError("risk_limit must be between 0 and 1")
    stock = {h.hub_id: h.stock for h in scenario.hubs}
    remaining = {c.community_id: c.demand for c in scenario.communities}
    if policy == "nearest_first":
        ordered = sorted(scenario.communities, key=lambda c: min(c.distances.values()))
    elif policy == "severity_first":
        ordered = sorted(scenario.communities, key=lambda c: c.severity, reverse=True)
    else:
        ordered = sorted(scenario.communities, key=lambda c: (c.severity + .5) / c.demand, reverse=True)
    allocations = []
    for c in ordered:
        if c.access_risk > risk_limit:
            continue
        for h in sorted(scenario.hubs, key=lambda h: c.distances[h.hub_id]):
            qty = min(stock[h.hub_id], remaining[c.community_id])
            if qty <= 0:
                continue
            allocations.append({"hub_id": h.hub_id, "community_id": c.community_id,
                "quantity": qty, "distance": c.distances[h.hub_id], "access_risk": c.access_risk})
            stock[h.hub_id] -= qty
            remaining[c.community_id] -= qty
            if remaining[c.community_id] == 0:
                break
    served = {c.community_id: 0 for c in scenario.communities}
    for a in allocations:
        served[a["community_id"]] += a["quantity"]
    rates = [served[c.community_id] / c.demand for c in scenario.communities]
    demand = sum(c.demand for c in scenario.communities)
    metrics = {
        "policy": policy,
        "fulfilment_rate": sum(served.values()) / demand,
        "unmet_demand": demand - sum(served.values()),
        "worst_served_rate": min(rates),
        "fulfilment_gap": max(rates) - min(rates),
        "unsafe_route_assignments": sum(a["access_risk"] > risk_limit for a in allocations),
        "distance_weighted_cost": round(sum(a["distance"] * a["quantity"] for a in allocations), 3),
        "allocation_count": len(allocations)
    }
    return allocations, metrics

def evaluate(n=100, seed=25, risk_limit=.65):
    scenarios = generate_scenarios(n, seed)
    summary = {}
    for policy in ("nearest_first", "severity_first", "coordinated_fair"):
        rows = [allocate(s, policy, risk_limit)[1] for s in scenarios]
        keys = ("fulfilment_rate", "unmet_demand", "worst_served_rate",
                "fulfilment_gap", "unsafe_route_assignments", "distance_weighted_cost")
        summary[policy] = {k: sum(r[k] for r in rows) / n for k in keys}
    return summary
