from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from data.crops import CROPS
from data.market_info import MAX_LISTING_KG, NOT_LISTED, crop_label
from data.regions import REGIONS
from middleware.auth_middleware import require_broker
from services import demand_ml_service
from services.market_ranking_service import rank_destinations
from services.region_service import (
    get_all_regions, get_distance_between, get_nearest_regions, get_region_info,
)

router = APIRouter()

# Get nearest regions for redistribution
@router.get("/regions/nearest/{region}/{crop}")
async def nearest_regions(region: str, crop: str,
                           max_km: float = 500.0):
    crop = crop.strip()
    region = region.strip()
    results = get_nearest_regions(
        region, crop,
        n=5,
        max_distance_km=max_km
    )
    if not results:
        return {
            "success": False,
            "message": f"Region '{region}' not found"
        }
    return {
        "success":        True,
        "source_region":  region,
        "crop":           crop,
        "recommendations": results,
        "total_found":    len(results)
    }

# Get distance between two regions
@router.get("/regions/distance/{region1}/{region2}")
async def region_distance(region1: str, region2: str):
    dist = get_distance_between(region1, region2)
    if dist < 0:
        return {
            "success": False,
            "message": "One or both regions not found"
        }
    return {
        "success":    True,
        "region1":    region1,
        "region2":    region2,
        "distance_km": dist
    }

# Get all available regions
@router.get("/regions/all")
async def all_regions():
    return {
        "success": True,
        "regions": get_all_regions(),
        "states":  {name: info["state"] for name, info in REGIONS.items()},
        "total":   len(get_all_regions())
    }

# Get all crops that can be traded
@router.get("/crops/all")
async def all_crops():
    return {
        "success": True, "crops": list(CROPS), "total": len(CROPS),
        "labels": {crop: crop_label(crop) for crop in CROPS},
        "not_listed": NOT_LISTED,
    }

# Get single region info
@router.get("/regions/info/{region}")
async def region_info(region: str):
    info = get_region_info(region)
    if not info:
        return {
            "success": False,
            "message": f"Region '{region}' not found"
        }
    return {
        "success": True,
        "region":  region,
        "info":    info
    }


# ── Demand analysis (Module 7), for brokers ───────────────────────────────────

@router.get("/demand/threshold/{region}/{crop}", dependencies=[Depends(require_broker)])
async def demand_threshold(region: str, crop: str):
    """How much this region is expected to need, in kg per day, and where the figure comes from."""
    try:
        return {"success": True, **demand_ml_service.daily_need(region, crop)}
    except demand_ml_service.NotSupported as error:
        raise HTTPException(status_code=400, detail=str(error)) from None


@router.get("/demand/analysis/{region}/{crop}/{quantity_kg}")
async def demand_analysis(
    region: str, crop: str,
    quantity_kg: float = Path(gt=0, le=MAX_LISTING_KG, allow_inf_nan=False),
    truck_type: Literal["small", "medium", "large"] = "medium",
    bought_at: Optional[float] = Query(None, gt=0, le=1_000, allow_inf_nan=False),
    top_n: int = Query(5, ge=1, le=10),
    commission_percent: Optional[float] = Query(None, ge=0, le=30, allow_inf_nan=False),
    handling_per_100kg: Optional[float] = Query(None, ge=0, le=1_000, allow_inf_nan=False),
    broker: dict = Depends(require_broker),
):
    """Where to send this crop. `bought_at` is what the broker paid, in rupees per kg.
    Without a commission or handling cost, the usual values are used."""
    try:
        return await rank_destinations(
            region, crop, quantity_kg, str(broker["_id"]), truck_type, bought_at, top_n,
            None if commission_percent is None else commission_percent / 100, handling_per_100kg)
    except demand_ml_service.NotSupported as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
