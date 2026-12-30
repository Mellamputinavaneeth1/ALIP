"""
ALIP - Region Distance Intelligence Service
Calculates nearest regions for crop redistribution
using Haversine formula with Indian city coordinates
"""

import math
from typing import List, Dict

from data.regions import REGIONS, resolve_region

# ─── Haversine Distance Formula ────────────────────────
def haversine_distance(lat1, lng1, lat2, lng2):
    """
    Great-circle distance between two points (km).
    Uses Haversine formula.
    """
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi       = math.radians(lat2 - lat1)
    dlambda    = math.radians(lng2 - lng1)
    a = (math.sin(dphi/2)**2 +
         math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2)
    return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a)), 2)

# ─── Demand Score ──────────────────────────────────────
def _demand_score(region_data: Dict, crop: str) -> float:
    """
    Revised scoring — reduces urban bonus
    so distance matters more
    """
    score = 0.0

    # Population density — reduced weights
    pd = region_data["population_density"]
    if pd > 10000:   score += 1.5   # was 3.0
    elif pd > 5000:  score += 1.0   # was 2.0
    elif pd > 2000:  score += 0.5   # was 1.0

    # Market size — reduced weights
    ms = region_data["market_size"]
    if ms == "large":   score += 1.0  # was 2.0
    elif ms == "medium":score += 0.5  # was 1.0

    # Crop penalty — if they grow it locally
    if crop.lower() in [c.lower()
                        for c in region_data["primary_crops"]]:
        score -= 0.5

    # Region type bonus — reduced
    rt = region_data["region_type"]
    if rt == "urban":      score += 0.5  # was 1.5
    elif rt == "semi-urban":score += 0.3  # was 0.5

    return max(0.0, score)


def _suitability(distance_km: float,
                  demand_score: float) -> str:
    """
    Suitability based purely on distance
    demand_score is only tiebreaker
    """
    if distance_km < 150:
        return "Highly Recommended"
    elif distance_km < 250:
        return "Recommended"
    elif distance_km < 350:
        return "Feasible"
    else:
        return "Possible"

# ─── Public API ────────────────────────────────────────
def get_all_regions() -> List[str]:
    return list(REGIONS.keys())

def _find_region(name: str) -> str:
    """Standard region name for any letter case or known alias."""
    return resolve_region(name)

def get_distance_between(r1: str, r2: str) -> float:
    """Get distance in km between two regions."""
    key1 = _find_region(r1)
    key2 = _find_region(r2)
    if not key1 or not key2:
        return -1.0
    a, b = REGIONS[key1], REGIONS[key2]
    return haversine_distance(
        a["lat"], a["lng"],
        b["lat"], b["lng"]
    )

def get_region_info(region: str) -> Dict:
    """Get full information for a region."""
    key = _find_region(region)
    return REGIONS.get(key, {}) if key else {}

def get_nearest_regions(source_region: str, crop: str,
                         n: int = 5,
                         max_distance_km: float = 500.0) -> List[Dict]:
    """Find nearest regions to receive redistributed supply."""
    key = _find_region(source_region)
    if not key:
        return []
    src = REGIONS[key]
    nearby = []
    for name, data in REGIONS.items():
        if name == key:
            continue
        dist = haversine_distance(
            src["lat"], src["lng"],
            data["lat"], data["lng"]
        )
        if dist <= max_distance_km:
            ds = _demand_score(data, crop)
            nearby.append({
                "region":       name,
                "state":        data["state"],
                "distance_km":  dist,
                "region_type":  data["region_type"],
                "market_size":  data["market_size"],
                "demand_score": round(ds, 2),
                "suitability":  _suitability(dist, ds)
            })
    nearby.sort(
    key=lambda x: x["distance_km"] - (x["demand_score"] * 5)
)
    return nearby[:n]