"""
The only table of market crops, seasons and truck rates in ALIP.

This covers crops that can be traded in the broker module. The 22 crops of the
recommendation model and the disease classes belong to their own models.

Prices and elasticities are project assumptions, not live market data.
"""

# tier: 1 = highly perishable, 2 = moderately perishable, 3 = storable
# base_price: rupees per kg
CROPS = {
    "rice":      {"tier": 3, "base_price": 22, "elasticity": 0.35},
    "wheat":     {"tier": 3, "base_price": 21, "elasticity": 0.30},
    "maize":     {"tier": 2, "base_price": 18, "elasticity": 0.40},
    "cotton":    {"tier": 3, "base_price": 65, "elasticity": 0.25},
    "sugarcane": {"tier": 1, "base_price": 3,  "elasticity": 0.20},
    "groundnut": {"tier": 2, "base_price": 55, "elasticity": 0.45},
    "soybean":   {"tier": 3, "base_price": 43, "elasticity": 0.38},
    "tomato":    {"tier": 1, "base_price": 30, "elasticity": 0.60},
    "banana":    {"tier": 1, "base_price": 25, "elasticity": 0.55},
    "potato":    {"tier": 2, "base_price": 15, "elasticity": 0.45},
    "onion":     {"tier": 2, "base_price": 20, "elasticity": 0.50},
}

CROP_ALIASES = {
    "paddy": "rice", "dhan": "rice", "corn": "maize", "kapas": "cotton",
    "peanut": "groundnut", "soyabean": "soybean", "soya": "soybean",
    "tomatoes": "tomato", "bananas": "banana", "potatoes": "potato", "onions": "onion",
}


def resolve_crop(name: str | None) -> str | None:
    """The standard crop name, or None if ALIP does not trade this crop."""
    key = (name or "").strip().lower()
    key = CROP_ALIASES.get(key, key)
    return key if key in CROPS else None


DEFAULT_TIER = 3
DEFAULT_BASE_PRICE = 25
DEFAULT_ELASTICITY = 0.35

PERISHABILITY_TIERS = {name: crop["tier"] for name, crop in CROPS.items()}
BASE_PRICES = {
    **{name: crop["base_price"] for name, crop in CROPS.items()},
    "default": DEFAULT_BASE_PRICE,
}
ELASTICITY = {
    **{name: crop["elasticity"] for name, crop in CROPS.items()},
    "default": DEFAULT_ELASTICITY,
}

SEASON_MONTHS = {
    1: "rabi", 2: "rabi", 3: "rabi", 4: "zaid",
    5: "zaid", 6: "kharif", 7: "kharif", 8: "kharif",
    9: "kharif", 10: "kharif", 11: "rabi", 12: "rabi",
}

# Rates per truck are from the document. The capacities are project choices.
TRANSPORT_RATES = {
    "small":  {"label": "Small (< 3 tonnes)",  "rate_per_km": 25.0, "capacity_kg": 3_000},
    "medium": {"label": "Medium (3-10 tonnes)", "rate_per_km": 35.0, "capacity_kg": 10_000},
    "large":  {"label": "Large (> 10 tonnes)",  "rate_per_km": 50.0, "capacity_kg": 25_000},
}
DEFAULT_TRUCK_TYPE = "medium"
