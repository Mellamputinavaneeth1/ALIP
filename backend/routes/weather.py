from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from middleware.auth_middleware import require_farmer
from services.weather_service import PlaceNotFound, WeatherError, get_farm_dashboard

router = APIRouter(prefix="/weather", tags=["Weather Advisory"])


@router.get("/dashboard/{location}")
async def get_weather_dashboard(
    location: Annotated[str, Path(min_length=2, max_length=100)],
    crops: Annotated[Optional[str], Query(max_length=200, description="For example: tomato,potato")] = None,
    user: dict = Depends(require_farmer),
):
    """Weather, farm score and advice for a place in India."""
    crop_list = [crop.strip().lower() for crop in (crops or "").split(",") if crop.strip()]
    try:
        return await get_farm_dashboard(location, str(user["_id"]), crop_list or None)
    except PlaceNotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except WeatherError as error:
        raise HTTPException(status_code=503, detail=str(error))
