"""
Finds a farming district from a name or from coordinates.

District IDs come from the feature table (services/lookup_service.py), which
shares its IDs with the crop history table. Only districts in the feature table
are supported, because the regional model needs both.

Names must match a district or a known alternative name. Parts of names are
never matched: that once turned "Visakhapatnam" into "Patna".
"""

import difflib
import functools
import math
from typing import Optional

from data.regions import resolve_region
from ml.data.district_centroids import DISTRICT_CENTROIDS
from services.lookup_service import load_lookup

MAX_DISTANCE_KM = 50.0

# Other spellings, new names, and cities whose district has a different name.
# The records end in 2014, so they use the districts that existed then.
DISTRICT_ALIASES = {
    # Andhra Pradesh
    "visakhapatnam": "visakhapatanam",
    "nellore": "spsr nellore",
    "vijayawada": "krishna",
    "machilipatnam": "krishna",
    "kakinada": "east godavari",
    "rajahmundry": "east godavari",
    "eluru": "west godavari",
    "ongole": "prakasam",
    "tirupati": "chittoor",
    # Telangana
    "mahabubnagar": "mahbubnagar",
    "rangareddy": "rangareddi",
    # Karnataka
    "bangalore": "bengaluru urban",
    "belagavi": "belgaum",
    "ballari": "bellary",
    "vijayapura": "bijapur",
    "kalaburagi": "gulbarga",
    "shivamogga": "shimoga",
    "tumakuru": "tumkur",
    "mangalore": "dakshin kannad",
    # Uttar Pradesh
    "kanpur": "kanpur nagar",
    "prayagraj": "allahabad",
    "ayodhya": "faizabad",
    # Maharashtra
    "dharashiv": "osmanabad",
}


@functools.lru_cache(maxsize=1)
def _districts() -> dict[str, list[dict]]:
    """All supported districts by lowercase name. Two states can share a name."""
    table = load_lookup()[["district_id", "district_name", "state"]].drop_duplicates()
    districts: dict[str, list[dict]] = {}
    for row in table.sort_values(["state", "district_name"]).to_dict("records"):
        districts.setdefault(row["district_name"].strip().lower(), []).append(row)
    return districts


def find_district(text: Optional[str]) -> Optional[dict]:
    """The district for a name such as "Guntur" or "Aurangabad, Bihar"."""
    parts = [part.strip().lower() for part in (text or "").split(",")]
    name = (resolve_region(parts[0]) or parts[0]).lower()
    matches = _districts().get(name) or _districts().get(DISTRICT_ALIASES.get(name, ""), [])
    states = {match["state"].lower() for matches_ in _districts().values() for match in matches_}
    wanted_state = next((part for part in parts[1:] if part in states), None)
    if wanted_state:
        return next((match for match in matches if match["state"].lower() == wanted_state), None)
    # Aurangabad is in both Bihar and Maharashtra. The larger one comes last.
    return matches[-1] if matches else None


def suggest_districts(text: str, count: int = 3) -> list[str]:
    """Supported names that look like a misspelled one."""
    known = {**{key: rows[-1]["district_name"] for key, rows in _districts().items()},
             **{alias: alias.title() for alias in DISTRICT_ALIASES}}
    close = difflib.get_close_matches(text.split(",")[0].strip().lower(), known, n=count, cutoff=0.75)
    return [known[key] for key in close]


def resolve_district(location: str = None, lat: float = None, lon: float = None) -> dict:
    """Coordinates are used first if both are given, then the name."""
    if lat is not None and lon is not None:
        nearest = _nearest_district(lat, lon)
        if nearest:
            return nearest

    district = find_district(location)
    if district:
        return {**district, "found": True, "method": "name_match"}
    return {
        "district_id": None, "district_name": location or "Unknown", "state": None,
        "found": False, "method": "unresolved",
    }


def _nearest_district(lat: float, lon: float) -> Optional[dict]:
    """Nearest of the districts with known coordinates, if within 50 km."""
    distance, place = min(
        ((_haversine(lat, lon, place["lat"], place["lon"]), place) for place in DISTRICT_CENTROIDS.values()),
        key=lambda item: item[0],
    )
    district = find_district(f"{place['name']}, {place['state']}") if distance <= MAX_DISTANCE_KM else None
    if not district:
        return None
    return {**district, "found": True, "method": "haversine_nearest", "distance_km": round(distance, 1)}


def _haversine(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in km."""
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def list_supported_districts() -> list:
    return [district for matches in _districts().values() for district in matches]


def get_district_info(district_id: str) -> dict | None:
    return next((d for d in list_supported_districts() if d["district_id"] == district_id), None)
