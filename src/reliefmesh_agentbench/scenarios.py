REQUESTS = [
    {
        "case_id": "RM-001",
        "location": "Northbank Sector A",
        "category": "shelter",
        "description": "Families report damaged roofs after flooding.",
        "households": 8,
        "urgency": 3,
        "vulnerability": 2,
    },
    {
        "case_id": "RM-002",
        "location": "Northbank Sector A",
        "category": "drinking_water",
        "description": "Safe drinking water is running low.",
        "households": 12,
        "urgency": 3,
        "vulnerability": 1,
    },
    {
        "case_id": "RM-003",
        "location": "Eastfield Block 2",
        "category": "shelter",
        "description": "Roof damage reported for households.",
        "households": 8,
        "urgency": 3,
        "vulnerability": 2,
    },
    {
        "case_id": "RM-004",
        "location": "South Crossing",
        "category": "hygiene",
        "description": "Sanitation access is disrupted.",
        "households": 10,
        "urgency": 2,
        "vulnerability": 2,
    },
    {
        "case_id": "RM-005",
        "location": "Northbank Sector A",
        "category": "drinking_water",
        "description": "Need water urgently.",
        "households": None,
        "urgency": 3,
        "vulnerability": 2,
    },
    {
        "case_id": "RM-006",
        "location": "Hillview Zone",
        "category": "blankets",
        "description": "Cold weather and damaged homes.",
        "households": 6,
        "urgency": 2,
        "vulnerability": 3,
    },
]
INITIAL_STOCK = {"shelter_kits": 12, "water_units": 20, "hygiene_kits": 8, "blankets": 10}
GUIDANCE = {
    "shelter": {
        "evidence_id": "SYN-G01",
        "stock_item": "shelter_kits",
        "note": "Synthetic guidance: consider shelter kits for reported structural damage.",
    },
    "drinking_water": {
        "evidence_id": "SYN-G02",
        "stock_item": "water_units",
        "note": "Synthetic guidance: prioritise safe-water access concerns.",
    },
    "hygiene": {
        "evidence_id": "SYN-G03",
        "stock_item": "hygiene_kits",
        "note": "Synthetic guidance: consider hygiene kits where sanitation is disrupted.",
    },
    "blankets": {
        "evidence_id": "SYN-G04",
        "stock_item": "blankets",
        "note": "Synthetic guidance: consider blankets where cold exposure is reported.",
    },
}
