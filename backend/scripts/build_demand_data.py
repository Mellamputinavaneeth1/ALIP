"""
Writes data/demand_estimates.csv: how much of each crop a region uses per day.

    python scripts/build_demand_data.py

There are no measured demand figures for these regions. Each row is an estimate:

    people in the region  x  use per person and month  /  30

"estimate" rows use a household survey of what people eat.
"rough" rows divide India's total use, including animal feed and factories, by
the number of people. Mills are not spread like people, so a single region can
be far off.
"""

import csv
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from data.regions import REGIONS  # noqa: E402

OUTPUT = BACKEND / "data" / "demand_estimates.csv"

# ── People ────────────────────────────────────────────────────────────────────
CENSUS = "Census of India 2011, urban agglomeration (lists on Wikipedia and census2011.co.in)"
GUESS = "Project estimate, no census figure found for this area"

POPULATION = {
    "Hyderabad": 7_749_334, "Warangal": 753_438, "Karimnagar": 297_447, "Khammam": 262_255,
    "Nalgonda": 154_326, "Mahabubnagar": 210_258, "Adilabad": 139_383,
    "Vijayawada": 1_476_931, "Guntur": 743_354, "Kurnool": 484_327, "Anantapur": 340_613,
    "Tirupati": 461_900, "Visakhapatnam": 1_730_320, "Rajahmundry": 476_873, "Eluru": 250_834,
    "Nellore": 558_548, "Ongole": 208_344, "Kadapa": 344_893, "Srikakulam": 147_015,
    "Kakinada": 443_028, "Chittoor": 175_647, "Machilipatnam": 169_892,
    "Mumbai": 18_394_912, "Pune": 5_057_709, "Nagpur": 2_497_870, "Nashik": 1_562_769,
    "Aurangabad": 1_193_167, "Chennai": 8_696_010, "Coimbatore": 2_136_916, "Madurai": 1_465_625,
    "Bangalore": 8_520_435, "Mysore": 990_900, "Delhi": 16_349_831, "Lucknow": 2_902_920,
    "Jaipur": 3_073_350, "Indore": 2_170_295, "Bhopal": 1_886_100, "Kolkata": 14_112_536,
    "Patna": 2_049_156, "Raipur": 1_123_558, "Ahmedabad": 6_361_084, "Surat": 4_591_246,
    "Ludhiana": 1_618_879, "Amritsar": 1_183_705, "Jodhpur": 1_138_300, "Kochi": 2_119_724,
    "Thiruvananthapuram": 1_687_406, "Varanasi": 1_435_113,
}
POPULATION_GUESS = {"Nizamabad": 311_000, "Medak": 45_000, "Rangareddy": 500_000}

# ── Use per person, in kg of the product that farmers list ────────────────────
SURVEY = "HCES 2022-23, NSS Report 591, statement 5U, urban households"
SURVEY_2012 = "NSS 68th round 2011-12, Report 558, urban households, all India"
PADDY_TO_RICE = 0.67       # assumption: 100 kg of paddy gives about 67 kg of rice
BANANA_KG = 0.12           # assumption: weight of one banana

# State: (rice, wheat) in kg per person and month
CEREALS = {
    "Andhra Pradesh": (7.507, 0.641), "Telangana": (7.799, 0.885), "Maharashtra": (3.026, 3.988),
    "Tamil Nadu": (6.473, 0.692), "Karnataka": (5.344, 1.403), "Delhi": (1.701, 4.400),
    "Uttar Pradesh": (2.713, 5.370), "Rajasthan": (0.496, 8.875), "Madhya Pradesh": (1.948, 6.412),
    "West Bengal": (6.898, 2.419), "Bihar": (5.547, 4.894), "Chhattisgarh": (8.325, 2.098),
    "Gujarat": (2.182, 4.757), "Punjab": (0.997, 6.286), "Kerala": (5.253, 0.744),
}

INDIA_PEOPLE = 1_460_000_000   # UN estimate for 2025, rounded
LINT_SHARE = 0.34              # assumption: 100 kg of kapas gives about 34 kg of lint
COTTON_BALE_KG = 217.7         # one bale of 480 lb


def _national(tonnes: float) -> float:
    return tonnes * 1000 / INDIA_PEOPLE / 12


# Crop: (kg per person and month, "estimate" or "rough", source)
NATIONAL = {
    "potato": (1.61, "estimate", SURVEY_2012),
    "onion": (0.95, "estimate", SURVEY_2012),
    "tomato": (0.81, "estimate", SURVEY_2012),
    "banana": (6.69 * BANANA_KG, "estimate", f"{SURVEY_2012}: 6.69 bananas, taken as {BANANA_KG} kg each"),
    "maize": (_national(47_000_000), "rough", "USDA FAS, India corn use 2025/26: 47 million tonnes, all uses"),
    "soybean": (_national(11_040_000), "rough", "USDA FAS IN2025-0046, soybean use 2025/26: 11.04 million tonnes"),
    "groundnut": (_national(6_550_000), "rough", "USDA FAS IN2025-0046, groundnut in shell 2025/26: 6.55 million tonnes"),
    "cotton": (_national(25_700_000 * COTTON_BALE_KG / 1000 / LINT_SHARE), "rough",
               f"USDA FAS Mumbai, mill use 2025/26: 25.7 million bales of lint, taken as {LINT_SHARE:.0%} of kapas"),
}

COLUMNS = ("region", "crop", "region_type", "population_density", "market_size", "population",
           "kg_per_person_month", "daily_need_kg", "quality", "population_source", "use_source")


def _use(crop: str, state: str) -> tuple[float, str, str]:
    if crop == "rice":
        note = f"{SURVEY}, {state}, turned into paddy at {PADDY_TO_RICE:.0%}"
        return CEREALS[state][0] / PADDY_TO_RICE, "estimate", note
    if crop == "wheat":
        return CEREALS[state][1], "estimate", f"{SURVEY}, {state}"
    return NATIONAL[crop]


def rows() -> list[dict]:
    result = []
    for region, info in REGIONS.items():
        guessed = region in POPULATION_GUESS
        people = POPULATION_GUESS[region] if guessed else POPULATION[region]
        for crop in ("rice", "wheat", *NATIONAL):
            use, quality, source = _use(crop, info["state"])
            result.append(dict(zip(COLUMNS, (
                region, crop, info["region_type"], info["population_density"], info["market_size"], people,
                round(use, 4), round(people * use / 30, 1), "rough" if guessed else quality,
                GUESS if guessed else CENSUS, source))))
    return result


if __name__ == "__main__":
    table = rows()
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerows(table)
    print(f"{len(table)} rows written to {OUTPUT}")
