"""Prints the predicted daily need for a few regions and crops."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.demand_ml_service import UNIT, daily_need  # noqa: E402

print(f"Expected need through ALIP, in {UNIT}")
for region in ("Karimnagar", "Hyderabad", "Warangal", "Mumbai", "Chennai", "Vijayawada"):
    for crop in ("rice", "wheat", "tomato", "cotton"):
        need = daily_need(region, crop)
        print(f"{region:12} {crop:8} {need['threshold_kg']:>12,.0f} kg  {need['quality']}")
