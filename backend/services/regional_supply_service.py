"""
Regional supply: open listings added up for each region and crop.

The supply level compares a region with its own past, because a normal amount in
one region can be far too much in another. The fixed limit from the original
design is reported separately. The predicted limit of Module 7 is not used here.
"""

import datetime
import logging
import statistics

from pymongo.errors import PyMongoError

from config.clock import india_today
from data import market_info
from data.regions import REGIONS, resolve_region
from services import listing_store, notification_service, supply_alerts, supply_history_service
from services.demand_analysis import classify_supply, get_demand_threshold
from services.listing_store import Filters

logger = logging.getLogger("uvicorn.error")

# Project choices
COMPARE_DAYS = 30
DAYS_NEEDED = 7
LOWER_THAN_USUAL, HIGHER_THAN_USUAL = 0.7, 1.3

NOTE = ("These are listings on ALIP, not all produce in the region. "
        "Harvest months and growing areas are approximate.")


def supply_level(quantity: float, past_days: list[float]) -> dict:
    """Today against the usual (median) day in the same region."""
    if len(past_days) < DAYS_NEEDED:
        return {"level": "unknown", "usual_kg": None, "days": len(past_days), "days_needed": DAYS_NEEDED}
    usual = statistics.median(past_days)
    if usual == 0:
        level = "higher" if quantity > 0 else "usual"
    elif quantity < usual * LOWER_THAN_USUAL:
        level = "lower"
    elif quantity > usual * HIGHER_THAN_USUAL:
        level = "higher"
    else:
        level = "usual"
    return {"level": level, "usual_kg": round(usual, 2), "days": len(past_days), "days_needed": DAYS_NEEDED}


async def _past_days(region: str, crop: str, today: datetime.date) -> list[float]:
    history = await supply_history_service.get_supply_history(region, crop, COMPARE_DAYS)
    return [day["total_supply_kg"] for day in history if day["date"][:10] < today.isoformat()]


def _describe(row: dict, state: str, month: int) -> dict:
    threshold = get_demand_threshold(row["crop"])
    return {
        **row,
        "crop_label": market_info.crop_label(row["crop"]),
        "production": market_info.production_role(row["crop"], state),
        "harvest_time": market_info.is_harvest_time(row["crop"], state, month),
        "fixed_check": {"limit_kg": threshold, "result": classify_supply(row["quantity_kg"], threshold)},
    }


async def region_supply(region: str) -> dict:
    """All open supply in one region, compared with what is usual there."""
    state, today = REGIONS[region]["state"], india_today()
    rows = await listing_store.totals(Filters(regions=[region.lower()]))
    crops = []
    for row in rows:
        level = supply_level(row["quantity_kg"], await _past_days(row["region"], row["crop"], today))
        crops.append({**_describe(row, state, today.month), "comparison": level})
    crops.sort(key=lambda row: -row["quantity_kg"])
    return {
        "success": True, "region": region, "state": state, "note": NOTE,
        "total_quantity_kg": round(sum(row["quantity_kg"] for row in rows), 2),
        "total_listings": sum(row["listings"] for row in rows),
        "crops": crops,
    }


async def crop_by_region(crop: str) -> dict:
    """Where one crop is on offer, with the largest supply first."""
    rows = await listing_store.totals(Filters(crop=crop))
    month = india_today().month
    regions = []
    for row in rows:
        name = resolve_region(row["region"]) or row["region"].title()
        state = REGIONS.get(name, {}).get("state")
        regions.append({**_describe(row, state, month), "region": name, "state": state})
    regions.sort(key=lambda row: -row["quantity_kg"])
    return {
        "success": True, "crop": crop, "crop_label": market_info.crop_label(crop), "note": NOTE,
        "total_quantity_kg": round(sum(row["quantity_kg"] for row in rows), 2),
        "regions": regions,
    }


# ── Daily record, needed for the comparison, the alerts and Module 7 ──────────

async def record_pairs(pairs: list[tuple[str, str]]) -> None:
    """Saves today's total for these region and crop pairs and checks for alerts.

    A failure is logged and does not undo the change to the listing.
    """
    today = india_today()
    try:
        for region, crop in dict.fromkeys(pairs):
            rows = await listing_store.totals(Filters(crop=crop, regions=[region]))
            row = rows[0] if rows else {"quantity_kg": 0, "listings": 0}
            await supply_history_service.record_supply(region, crop, row["quantity_kg"], row["listings"])
            level = supply_level(row["quantity_kg"], await _past_days(region, crop, today))
            await supply_alerts.check(region, crop, row["quantity_kg"], level, today.month)
    except PyMongoError as error:
        logger.error("Could not record regional supply: %s", type(error).__name__)


async def record_today() -> None:
    """Saves today's total for every pair on offer now or in the last 30 days.

    Runs every hour, so days without any change are recorded too.
    """
    open_now = [(row["region"], row["crop"]) for row in await listing_store.totals(Filters())]
    recent = await supply_history_service.recent_pairs(COMPARE_DAYS)
    await record_pairs(open_now + recent)
    # Pairs without supply for a long time are no longer checked, so end their alerts
    checked = {supply_alerts.key_of(region, crop) for region, crop in open_now + recent}
    await notification_service.close_others(supply_alerts.PREFIX, checked)
