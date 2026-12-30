"""
How much of a crop a region can take, predicted with Gradient Boosting.

The unit is always kg per region per day. The training data is an estimate from
population and use per person, not measured demand: see ml/demand_training.py.
Train again with `python scripts/train_demand_model.py`.
"""

import functools
from pathlib import Path

import joblib

from data.crops import resolve_crop
from data.market_info import NOT_LISTED, crop_label
from data.regions import resolve_region
from ml import demand_training

MODEL_PATH = Path(__file__).resolve().parents[1] / "data" / "demand_model.pkl"
UNIT = "kg per region per day"

# Assumption agreed on 30 December 2026: a region buys this part of its daily
# need through ALIP. The rest goes through other markets.
ALIP_SHARE = 0.10


class NotSupported(ValueError):
    """The message is safe to show to the user."""


@functools.cache
def _table() -> dict[tuple[str, str], dict]:
    """The prediction for every region and crop. Calculated once."""
    rows = demand_training.load_rows()
    predicted = demand_training.predict(joblib.load(MODEL_PATH), rows)
    return {(row["region"], row["crop"]): {**row, "predicted": float(kg)} for row, kg in zip(rows, predicted)}


def daily_need(region_name: str, crop_name: str) -> dict:
    """The region's daily need and the part expected to go through ALIP."""
    region, crop = resolve_region(region_name), resolve_crop(crop_name)
    if not region:
        raise NotSupported(f"'{region_name}' is not a supported region. Please choose one from the list.")
    if not crop:
        raise NotSupported(f"'{crop_name}' is not supported. Demand can only be estimated for the crops on the list.")
    if crop in NOT_LISTED:
        raise NotSupported(NOT_LISTED[crop])
    row = _table()[region, crop]
    return {
        "region": region, "crop": crop, "crop_label": crop_label(crop), "unit": UNIT,
        "daily_need_kg": round(row["predicted"]),
        "alip_share": ALIP_SHARE,
        "threshold_kg": round(row["predicted"] * ALIP_SHARE, 1),
        "quality": row["quality"],
        "population": round(row["population"]),
        "kg_per_person_month": row["kg_per_person_month"],
        "sources": [row["population_source"], row["use_source"]],
        "model": "Gradient Boosting Regressor",
    }
