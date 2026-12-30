"""
Gives listings made before Module 5 the standard region and crop names.

Run from the backend folder. Without --apply it only shows what would change:

    python scripts/standardize_listings.py
    python scripts/standardize_listings.py --apply

Names that ALIP does not know are listed and left alone. Old listings have no
owner, so nobody can edit them. They close on the date this script sets.
"""

import asyncio
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config.clock import utc_now
from config.database import market_collection
from config.settings import settings
from data.crops import PERISHABILITY_TIERS, resolve_crop
from data.market_info import LISTING_DAYS
from data.regions import resolve_region
from services import listing_store


def changes_for(listing: dict, now: datetime.datetime) -> tuple[dict, list[str]]:
    """The fields to change, and the names that were not recognised."""
    changes, unknown = {}, []
    region, crop = resolve_region(listing.get("location")), resolve_crop(listing.get("crop_name"))
    if not region:
        unknown.append(f"region '{listing.get('location')}'")
    elif region.lower() != listing["location"]:
        changes["location"] = region.lower()
    if not crop:
        unknown.append(f"crop '{listing.get('crop_name')}'")
    elif crop != listing["crop_name"]:
        changes["crop_name"] = crop
    if listing.get("status") == "available" and not listing.get("expires_at"):
        changes["expires_at"] = now + datetime.timedelta(days=LISTING_DAYS[PERISHABILITY_TIERS.get(crop, 1)])
    return changes, unknown


async def _all_listings() -> list[dict]:
    if settings.uses_local_storage:
        return listing_store._load()
    return [listing_store._from_mongo(item) async for item in market_collection.find()]


async def main(apply: bool) -> None:
    changed = 0
    for listing in await _all_listings():
        changes, unknown = changes_for(listing, utc_now())
        if unknown:
            print(f"{listing['_id']}: not recognised: {', '.join(unknown)}")
        if not changes:
            continue
        print(f"{listing['_id']}: " + ", ".join(f"{key} -> {value}" for key, value in changes.items()))
        if apply and not await listing_store.save({**listing, **changes}):
            print(f"{listing['_id']}: changed by someone else, please run this again")
            continue
        changed += 1
    print(f"{changed} listings {'changed' if apply else 'would change. Add --apply to save this'}")


if __name__ == "__main__":
    asyncio.run(main("--apply" in sys.argv[1:]))
