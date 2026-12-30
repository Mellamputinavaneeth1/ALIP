"""
Finds the soil and climate values for a location, and says how good the match is.

    exact    values for this place
    state    values for its state
    default  general values, because nothing closer is known
"""

from dataclasses import dataclass
from typing import Optional

from data.climate_data import CLIMATE_ZONES, REGION_CLIMATE_ZONE
from data.regions import REGIONS, STATES, resolve_region
from data.soil_data import SOIL_DATA
from services.district_service import find_district


@dataclass(frozen=True)
class Place:
    name: Optional[str]   # lowercase, None if only the state is known
    state: Optional[str]  # lowercase
    label: str            # for display and for the weather request


def find_place(location: str) -> Place:
    """Understands "Guntur", "Bengaluru", "Satara", "Aurangabad, Bihar" and "Punjab"."""
    parts = [part.strip() for part in location.split(",")]
    given_state = next((part.lower() for part in parts if part.lower() in STATES), None)

    region = resolve_region(location)
    if region:
        state = REGIONS[region]["state"].lower()
        if given_state in (None, state):
            return Place(region.lower(), state, region)

    district = find_district(location)
    if district and given_state in (None, district["state"].lower()):
        return Place(district["district_name"].lower(), district["state"].lower(), district["district_name"])

    name = parts[0].lower()
    return Place(None if name == given_state else name, given_state, parts[0])


def _closest(place: Place, table: dict) -> tuple[str, str]:
    """(key in the table, match level)"""
    if place.name in table and place.name != "default":
        return place.name, "exact"
    if place.state in table:
        return place.state, "state"
    return "default", "default"


def get_soil(place: Place) -> dict:
    key, match = _closest(place, SOIL_DATA)
    return {**SOIL_DATA[key], "match": match, "matched_name": key}


def get_climate(place: Place, season: str) -> dict:
    """Typical temperature, humidity and rainfall. Rainfall is on the scale of
    the training data (20 to 300), which is far below real seasonal totals."""
    key, match = _closest(place, REGION_CLIMATE_ZONE)
    zone = CLIMATE_ZONES[REGION_CLIMATE_ZONE[key]]
    return {
        "temperature": zone[season]["avg_temperature"],
        "humidity": zone[season]["avg_humidity"],
        "rainfall": zone[season]["seasonal_rainfall"],
        "zone": zone["description"],
        "match": match,
    }
