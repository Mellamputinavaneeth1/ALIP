"""
What is normal for each crop, by state. Used by the listing form and by
Regional Supply.

Sources, dates and gaps are in "reports/Regional crop listings and supply.md".
"source" means a published figure. "project choice" means the ALIP team set the
value, so agree on it before quoting it in the final report.
"""

import datetime

# What a farmer actually sells. Milled rice, cotton lint and shelled groundnut
# are different products with different prices.
CROP_LABELS = {
    "rice": "Paddy (unmilled rice)",
    "cotton": "Cotton (kapas)",
    "groundnut": "Groundnut (in pods)",
}

# Growers can be bound by law to supply one mill (Sugarcane Control Order, 1966).
NOT_LISTED = {
    "sugarcane": "Sugarcane is sold to sugar mills at a price set by the government, and many "
                 "growers are bound to one mill. Please contact your mill or cane office.",
}

# ── Quantity ──────────────────────────────────────────────────────────────────
UNITS_KG = {"kg": 1, "quintal": 100, "tonne": 1000}
CONTAINERS = ("bag", "crate")             # these also need the weight of one container
MAX_CONTAINER_KG = 120                    # project choice
MIN_LISTING_KG, MAX_LISTING_KG = 10, 500_000   # project choice, catches typing errors
LARGE_LISTING_KG = 50_000                 # project choice, asks the farmer to check

# Usual container weight in kg (source). It differs by place, so the farmer can
# change it. Places with no source are left out.
CONTAINER_KG = {
    ("rice", "Andhra Pradesh"): ("bag", 75),
    ("rice", "Telangana"): ("bag", 40),        # 2020
    ("tomato", "Karnataka"): ("crate", 15),    # Kolar
    ("tomato", "Maharashtra"): ("crate", 20),  # Pimpalgaon
    ("tomato", "Andhra Pradesh"): ("crate", 25),  # Madanapalle
}

# Moisture (%) above which buyers may pay less or refuse. Paddy, soybean and
# cotton: government buying limits. Maize: 2020-21 limit. Wheat: AGMARK limit.
MOISTURE_LIMIT = {"rice": 17, "maize": 14, "wheat": 12, "soybean": 12, "cotton": 12}

# ── Price, in rupees per quintal ──────────────────────────────────────────────
# A price outside these limits is refused as a likely typing error (project choice).
PRICE_LIMITS = {
    "rice": (1000, 7000), "wheat": (1500, 6500), "maize": (1000, 4500),
    "cotton": (4000, 16000), "groundnut": (2500, 15000), "soybean": (3000, 12500),
    "tomato": (100, 12000), "onion": (75, 19500), "potato": (100, 8000), "banana": (200, 16000),
}

# Minimum support price (source). Wheat: 2026-27 marketing season. Others: 2026-27.
SUPPORT_PRICE = {
    "rice": 2441, "wheat": 2585, "maize": 2410,
    "groundnut": 7517, "soybean": 5708, "cotton": 8267,
}

# Usual market price by state on one day (source: khetisetu.com, a private site
# that says it republishes Agmarknet). Figures from only 1 or 2 markets are left out.
STATE_PRICES_DATE = datetime.date(2026, 12, 29)
_CROP_ORDER = ("rice", "wheat", "maize", "cotton", "groundnut", "soybean",
               "tomato", "onion", "potato", "banana")
_ = None
STATE_PRICES = {
    state: dict(zip(_CROP_ORDER, prices)) for state, prices in {
        "Andhra Pradesh": (2445, _, 2453, 8500, 7530, _, 1000, _, _, 2400),
        "Telangana":      (3000, _, 2776, 9000, 7625, 7481, 1388, 2600, 1775, _),
        "Karnataka":      (3000, 3518, 3016, 9350, 7192, 7175, 1200, 2500, 2000, 2000),
        "Tamil Nadu":     (3094, _, 3125, _, 7150, 8750, 1900, 3800, 3750, 5500),
        "Kerala":         (3220, _, _, _, _, _, 3500, 4750, 3500, 5500),
        "Maharashtra":    (3855, 2853, 2780, 9300, 6500, 7283, 1200, 1750, 1400, 1400),
        "Gujarat":        (2495, 2900, 2800, 9368, 7250, 7108, 1160, 1625, 1225, 2000),
        "Madhya Pradesh": (2875, 2645, 2600, 9233, 6895, 7250, 800, 1400, 866, 1500),
        "Rajasthan":      (4200, 2735, 2674, 9139, 7055, 7250, 1100, 2200, 950, 2000),
        "Uttar Pradesh":  (2500, 2600, 2500, 10500, 7929, 7055, 1200, 2200, 700, 1900),
        "Punjab":         (_, _, _, 9190, _, _, 2000, 2555, 800, 2750),
        "West Bengal":    (2490, 2700, _, _, _, _, 2475, 2950, 1000, _),
        "Bihar":          (_, _, _, _, _, _, 2500, 2950, 1300, _),
        "Chhattisgarh":   (2437, 2530, 2450, _, _, 6500, 925, 2100, 1125, 2600),
    }.items()
}

# Project choices. Vegetable and banana prices move quickly, so their range is
# wider and the reference price goes out of date sooner.
FAST_PRICES = {"tomato", "onion", "potato", "banana"}
USUAL_PRICE_RANGE = {True: (0.5, 2.0), False: (0.7, 1.4)}      # times the state price
REFERENCE_VALID_DAYS = {True: 7, False: 30}

# ── How long a listing stays open without being renewed (project choice) ──────
LISTING_DAYS = {1: 7, 2: 30, 3: 90}       # by perishability tier, see data/crops.py

# ── Production by state ───────────────────────────────────────────────────────
# "major": about 8% or more of India's crop. "minor": about 1% or less, so few
# listings are normal there. Entries after the "|" are general knowledge that
# still needs a source. States in neither list are left without a comment.
_MAJOR = {
    "rice": "Uttar Pradesh, Telangana, West Bengal, Punjab | Andhra Pradesh, Chhattisgarh, Bihar, Tamil Nadu",
    "wheat": "Uttar Pradesh, Madhya Pradesh, Punjab | Rajasthan, Bihar",
    "maize": "Karnataka, Bihar, Madhya Pradesh | Maharashtra, Telangana, Andhra Pradesh",
    "cotton": "Gujarat, Maharashtra, Telangana, Rajasthan",
    "sugarcane": "Uttar Pradesh, Maharashtra, Karnataka",
    "groundnut": "Gujarat, Rajasthan, Madhya Pradesh",
    "soybean": "Madhya Pradesh, Maharashtra, Rajasthan",
    "tomato": "Andhra Pradesh, Madhya Pradesh, Karnataka",
    "onion": "Maharashtra, Madhya Pradesh, Gujarat",
    "potato": "Uttar Pradesh, West Bengal, Bihar",
    "banana": "Andhra Pradesh, Uttar Pradesh, Tamil Nadu, Maharashtra, Karnataka",
}
_MINOR = {
    "rice": "Delhi | Rajasthan, Kerala",
    "wheat": "| Telangana, Andhra Pradesh, Tamil Nadu, Kerala, Karnataka",
    "maize": "| Kerala, Delhi",
    "cotton": "Uttar Pradesh, Bihar, West Bengal, Kerala, Chhattisgarh, Delhi, Tamil Nadu",
    "sugarcane": "Delhi, Kerala, Rajasthan, West Bengal, Telangana, Andhra Pradesh, Chhattisgarh",
    "groundnut": "| Punjab, Bihar, Kerala, Delhi",
    "soybean": "Andhra Pradesh, Tamil Nadu, Kerala, Punjab, Uttar Pradesh, Bihar, West Bengal, Delhi",
    "tomato": "Kerala, Delhi",
    "onion": "Kerala, Delhi, Telangana",
    "potato": "Telangana, Tamil Nadu, Rajasthan | Kerala",
    "banana": "Rajasthan, Punjab, Telangana | Delhi",
}

# ── Harvest months by state ───────────────────────────────────────────────────
# Tomato, onion and potato: RBI working paper 8/2024 (source). The other crops
# are approximate and partly assumed. Missing states have no information.
_NOV_JAN, _APR_MAY = (11, 12, 1), (4, 5)
HARVEST_MONTHS = {
    "tomato": {"Andhra Pradesh": tuple(range(1, 13)), "Karnataka": (3, 4, 5, 7, 8, 9, 10, 11, 12),
               "Maharashtra": (3, 4, 5, 8, 9, 10, 11, 12), "Madhya Pradesh": (10, 11, 12, 1, 2, 3),
               "Gujarat": (11, 12, 1, 2, 3, 4, 5)},
    "onion": {"Maharashtra": (10, 11, 12, 1, 2, 3, 4, 5), "Madhya Pradesh": (3, 4),
              "Karnataka": (9, 10, 11, 3, 4, 5), "Gujarat": (1, 2, 3, 4, 5), "Rajasthan": (11, 12, 3, 4, 5)},
    "potato": {"Uttar Pradesh": (12, 1, 2, 3), "West Bengal": (12, 1, 2, 3), "Bihar": (12, 1, 2, 3),
               "Punjab": (11, 12, 1, 2), "Gujarat": (1, 2, 3), "Madhya Pradesh": (12, 1, 2, 3),
               "Karnataka": (9, 10)},
    "rice": {"Telangana": (11, 12, 4, 5), "Andhra Pradesh": (11, 12, 5, 6), "Punjab": (10, 11),
             "Tamil Nadu": (9, 10, 1, 2), "West Bengal": _NOV_JAN, "Uttar Pradesh": _NOV_JAN,
             "Bihar": _NOV_JAN, "Chhattisgarh": _NOV_JAN},
    "wheat": {"Madhya Pradesh": (3, 4), "Gujarat": (3, 4), "Maharashtra": (3, 4), "Punjab": _APR_MAY,
              "Uttar Pradesh": _APR_MAY, "Bihar": _APR_MAY, "Rajasthan": _APR_MAY},
    "maize": {"Karnataka": (10, 11, 12), "Madhya Pradesh": (10, 11, 12), "Maharashtra": (10, 11, 12),
              "Bihar": (3, 4, 5), "Telangana": (3, 4, 5), "Andhra Pradesh": (3, 4, 5)},
    "cotton": {state: (10, 11, 12, 1, 2) for state in
               ("Gujarat", "Maharashtra", "Telangana", "Rajasthan", "Andhra Pradesh", "Karnataka")},
    "soybean": {state: (9, 10, 11) for state in ("Madhya Pradesh", "Maharashtra", "Rajasthan")},
    "groundnut": {"Gujarat": (10, 11, 12), "Rajasthan": (10, 11, 12)},
}


def _states(text: str) -> set[str]:
    return {state.strip() for state in text.replace("|", ",").split(",") if state.strip()}


MAJOR_STATES = {crop: _states(text) for crop, text in _MAJOR.items()}
MINOR_STATES = {crop: _states(text) for crop, text in _MINOR.items()}


def crop_label(crop: str) -> str:
    return CROP_LABELS.get(crop, crop.capitalize())


def production_role(crop: str, state: str) -> str | None:
    """"major", "minor" or None if there is nothing to say."""
    if state in MAJOR_STATES.get(crop, ()):
        return "major"
    if state in MINOR_STATES.get(crop, ()):
        return "minor"
    return None


def is_harvest_time(crop: str, state: str, month: int) -> bool | None:
    months = HARVEST_MONTHS.get(crop, {}).get(state)
    return month in months if months else None


def state_price(crop: str, state: str, today: datetime.date) -> dict | None:
    """The usual price in this state, in rupees per kg."""
    price = STATE_PRICES.get(state, {}).get(crop)
    if not price:
        return None
    age = (today - STATE_PRICES_DATE).days
    return {
        "price_per_kg": price / 100, "state": state, "date": STATE_PRICES_DATE.isoformat(),
        "is_recent": age <= REFERENCE_VALID_DAYS[crop in FAST_PRICES],
    }
