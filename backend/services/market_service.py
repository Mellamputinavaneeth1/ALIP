"""Market overview and alerts, both based on open listings."""

from pymongo.errors import PyMongoError

from config.clock import utc_now
from config.database import market_alerts_collection
from config.settings import settings
from services import listing_store
from services.demand_analysis import DEMAND_THRESHOLDS, build_market_signal, normalize_key
from services.listing_store import Filters


async def _open_supply() -> tuple[dict, int]:
    """{region: {crop: kg}} and the number of listings."""
    supply: dict[str, dict[str, float]] = {}
    count = 0
    for row in await listing_store.totals(Filters()):
        supply.setdefault(row["region"], {})[row["crop"]] = row["quantity_kg"]
        count += row["listings"]
    return supply, count


async def _save_alert_history(signals: list[dict]) -> None:
    if settings.uses_local_storage:
        return
    now = utc_now()
    for signal in signals:
        await market_alerts_collection.update_one(
            {"id": signal["id"]},
            {"$set": {**signal, "updated_at": now}, "$setOnInsert": {"created_at": now}},
            upsert=True,
        )


async def analyze_demand(region: str, crop_name: str | None = None) -> dict:
    """The basic check: open supply against one fixed limit per crop."""
    region_key = normalize_key(region)
    all_supply, _ = await _open_supply()
    supply = all_supply.get(region_key, {})
    if crop_name:
        crop_key = normalize_key(crop_name)
        supply = {crop_key: supply[crop_key]} if crop_key in supply else {}
    signals = [
        build_market_signal(region=region_key, crop=crop, quantity=quantity, regional_data=all_supply)
        for crop, quantity in supply.items()
    ]
    await _save_alert_history(signals)
    alerts = [signal for signal in signals if signal["type"] != "normal"]
    return {
        "success": True, "region": region_key, "analysis": supply,
        "alerts": alerts, "total_alerts": len(alerts),
        "recommendations": [
            {"crop": s["crop"], "status": "balanced", "threshold": s["threshold"],
             "supply_ratio": s["supply_ratio"], "message": s["message"]}
            for s in signals if s["type"] == "normal"
        ],
        "thresholds": DEMAND_THRESHOLDS,
    }


async def get_market_summary() -> dict:
    supply, count = await _open_supply()
    return {
        "success": True, "total_listings": count, "regions_active": len(supply),
        "regional_summary": supply, "thresholds": DEMAND_THRESHOLDS,
    }


async def get_all_market_alerts() -> dict:
    supply, _ = await _open_supply()
    signals = [
        build_market_signal(region=region, crop=crop, quantity=quantity, regional_data=supply)
        for region, crops in supply.items() for crop, quantity in crops.items()
    ]
    await _save_alert_history(signals)
    return {
        "success": True, "total": len(signals), "alerts": signals,
        "high_alerts": sum(signal["severity"] == "high" for signal in signals),
        "medium_alerts": sum(signal["severity"] == "medium" for signal in signals),
    }
