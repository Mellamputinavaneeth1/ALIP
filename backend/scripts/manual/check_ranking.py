"""Prints the ranking for three cases, with the data of your own backend/.env."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.market_ranking_service import rank_destinations  # noqa: E402

CASES = (("Karimnagar", "rice", 70), ("Hyderabad", "wheat", 60_000), ("Guntur", "tomato", 5000))


async def main():
    for region, crop, quantity in CASES:
        result = await rank_destinations(region, crop, quantity, broker_id="")
        print(f"\n=== {quantity} kg of {crop} in {region} ===\n{result['message']}")
        for place in result["destinations"]:
            print(f"  {place['score']:3} {place['region']:15} {place['distance_km']:4.0f} km  "
                  f"profit {place['money']['profit']:>8,} rupees")


asyncio.run(main())
