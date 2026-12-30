from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from middleware.auth_middleware import require_broker, require_farmer
from models.market import InterestDecision, InterestInput, ListingAction, ListingInput
from services import listing_service, market_service, regional_supply_service
from services.demand_analysis import DEMAND_THRESHOLDS
from services.listing_service import ListingError

router = APIRouter(prefix="/market", tags=["Market"])

Price = Optional[float]


async def answer(work):
    try:
        return await work
    except ListingError as error:
        raise HTTPException(status_code=error.status, detail=str(error)) from None


# ── Farmers: "/listing/..." is about their own listings ───────────────────────

@router.post("/listing/add")
async def add_listing(data: ListingInput, farmer: dict = Depends(require_farmer)):
    return {"success": True, **await answer(listing_service.add(data, farmer))}


@router.get("/listing/mine")
async def my_listings(farmer: dict = Depends(require_farmer)):
    return {"success": True, "listings": await listing_service.mine(farmer)}


@router.get("/listing/guide", dependencies=[Depends(require_farmer)])
async def listing_guide(crop: str = Query(max_length=50), region: str = Query(max_length=100)):
    """The usual price, container weight and moisture limit for this crop and place."""
    try:
        return listing_service.guide(crop, region)
    except ListingError as error:
        raise HTTPException(status_code=error.status, detail=str(error)) from None


@router.patch("/listing/{listing_id}")
async def edit_listing(listing_id: str, data: ListingInput, farmer: dict = Depends(require_farmer)):
    return {"success": True, **await answer(listing_service.edit(listing_id, data, farmer))}


@router.post("/listing/{listing_id}/status/{action}")
async def change_listing_status(listing_id: str, action: ListingAction, farmer: dict = Depends(require_farmer)):
    return {"success": True, "listing": await answer(listing_service.change_status(listing_id, action, farmer))}


@router.post("/listing/{listing_id}/interest/{broker_id}/{decision}")
async def answer_broker(
    listing_id: str, broker_id: str, decision: InterestDecision, farmer: dict = Depends(require_farmer)
):
    return {"success": True, "listing": await answer(listing_service.decide(listing_id, broker_id, decision, farmer))}


# ── Brokers ───────────────────────────────────────────────────────────────────

@router.get("/listings")
async def search_listings(
    crop: Optional[str] = Query(None, max_length=50),
    region: Optional[str] = Query(None, max_length=100),
    state: Optional[str] = Query(None, max_length=100),
    min_price: Price = Query(None, ge=0, allow_inf_nan=False),
    max_price: Price = Query(None, ge=0, allow_inf_nan=False),
    sort: Literal["newest", "price_low", "price_high", "quantity"] = "newest",
    page: int = Query(1, ge=1, le=100_000),
    page_size: int = Query(12, ge=1, le=50),
    broker: dict = Depends(require_broker),
):
    """Open listings. Prices are per kg."""
    return await answer(listing_service.search(
        broker, crop, region, state, min_price, max_price, sort, page, page_size))


@router.get("/listings/requests")
async def my_requests(broker: dict = Depends(require_broker)):
    return {"success": True, "listings": await listing_service.requests_of(broker)}


@router.post("/listings/{listing_id}/interest")
async def send_request(listing_id: str, data: InterestInput, broker: dict = Depends(require_broker)):
    return {"success": True, "listing": await answer(listing_service.ask(listing_id, data, broker))}


@router.post("/listings/{listing_id}/interest/withdraw")
async def cancel_request(listing_id: str, broker: dict = Depends(require_broker)):
    return {"success": True, "listing": await answer(listing_service.withdraw_interest(listing_id, broker))}


@router.get("/supply/{region}", dependencies=[Depends(require_broker)])
async def regional_supply(region: str):
    try:
        name = listing_service.find_region(region)
    except ListingError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    return await regional_supply_service.region_supply(name)


@router.get("/supply/crop/{crop}", dependencies=[Depends(require_broker)])
async def crop_supply(crop: str):
    """Compares all regions for one crop."""
    try:
        name = listing_service.find_crop(crop)
    except ListingError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    return await regional_supply_service.crop_by_region(name)


@router.get("/demand/{region}", dependencies=[Depends(require_broker)])
async def demand_analysis(region: str, crop: Optional[str] = None):
    return await market_service.analyze_demand(region, crop)


@router.get("/summary", dependencies=[Depends(require_broker)])
async def market_summary():
    return await market_service.get_market_summary()


@router.get("/thresholds")
async def demand_thresholds():
    return {"success": True, "thresholds": DEMAND_THRESHOLDS}
