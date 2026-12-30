from fastapi import APIRouter

from services.market_service import get_all_market_alerts


router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/alerts")
async def get_alerts():
    return await get_all_market_alerts()
