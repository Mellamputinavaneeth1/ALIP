"""
Reads the prepared table of climate, soil and irrigation values per district
and season, used by the regional crop model.
"""

import functools
import os

import pandas as pd

LOOKUP_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "lookup", "district_season_features.parquet"
)
NUMERIC_FEATURES = [
    "temp_mean", "rainfall_total", "rainfall_variability", "preceding_monsoon_rainfall",
    "soil_ph", "soil_oc", "soil_clay", "soil_cec", "lagged_irrigated_share",
]


@functools.lru_cache(maxsize=1)
def load_lookup() -> pd.DataFrame:
    return pd.read_parquet(LOOKUP_PATH)


def get_district_features(district: dict, season: str, measured_ph: float = None) -> dict | None:
    """Values for one district and season, or None if there are no records."""
    table = load_lookup()
    in_state = table[(table["state"] == district["state"]) & (table["season"] == season)]
    # Match the name too: a few districts in West Bengal share one ID.
    rows = in_state[
        (in_state["district_id"] == district["district_id"])
        & (in_state["district_name"] == district["district_name"])
    ]
    if rows.empty:
        return None

    row = rows.iloc[0]
    features = {name: float(row[name]) for name in NUMERIC_FEATURES}

    # Most districts have no climate record of their own and carry one value
    # that is repeated across the state.
    same_climate = (
        (in_state["temp_mean"] == row["temp_mean"]) & (in_state["rainfall_total"] == row["rainfall_total"])
    ).sum()

    features.update({
        "season_kharif": int(season == "kharif"),
        "regional_ph": features["soil_ph"],
        "ph_source": "regional",
        "data_quality_score": row["data_quality_score"],
        "climate_source": row["climate_source"],
        "climate_resolution": "district" if same_climate == 1 else "shared_in_state",
        "soil_source": row["soil_source"],
        "soil_resolution": row["soil_resolution"],
        "soil_is_fallback": bool(row["soil_is_fallback"]),
        "irrigation_source": row["irrigation_source"],
        "irrigation_resolution": row["irrigation_resolution"],
        "coverage": {"has_climate": pd.notna(row["temp_mean"]), "has_soil": pd.notna(row["soil_ph"])},
    })
    if measured_ph is not None:
        features["soil_ph"] = measured_ph
        features["ph_source"] = "farmer_measured"
    return features
