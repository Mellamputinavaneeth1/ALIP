from enum import Enum
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, BeforeValidator, Field, StringConstraints

from services.crop_service import recommend_crop, recommend_crop_manual
from services.district_service import get_district_info, list_supported_districts
from services.regional_crop_service import recommend_regional

router = APIRouter(prefix="/crop", tags=["Crop Recommendation"])


class Season(str, Enum):
    kharif = "kharif"
    rabi = "rabi"
    zaid = "zaid"


class RegionalSeason(str, Enum):
    kharif = "kharif"
    rabi = "rabi"


def _lowercase(value):
    return value.strip().lower() if isinstance(value, str) else value


AnySeason = Annotated[Season, BeforeValidator(_lowercase)]
FieldSeason = Annotated[RegionalSeason, BeforeValidator(_lowercase)]
PlaceName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


def number(low: float, high: float):
    """Rejects impossible values. Unusual but possible ones only give a notice."""
    return Field(ge=low, le=high, allow_inf_nan=False)


class CropInput(BaseModel):
    location: PlaceName
    season: AnySeason


class ManualCropInput(BaseModel):
    nitrogen: float = number(0, 1000)
    phosphorous: float = number(0, 1000)
    potassium: float = number(0, 1000)
    temperature: float = number(-10, 60)
    humidity: float = number(0, 100)
    ph: float = number(0, 14)
    rainfall: float = number(0, 12000)
    season: AnySeason = Season.kharif
    location: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""


class RegionalCropRequest(BaseModel):
    location: Optional[PlaceName] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    season: FieldSeason
    measured_ph: Optional[float] = Field(None, ge=3, le=10)


@router.post("/recommend")
async def get_crop_recommendation(data: CropInput):
    """Uses the location to look up soil and typical rainfall, plus live weather."""
    return await recommend_crop(data.location, data.season.value)


@router.post("/recommend/manual")
async def get_crop_recommendation_manual(data: ManualCropInput):
    """Uses values from a soil test report."""
    return await recommend_crop_manual(**{**data.model_dump(), "season": data.season.value})


# ── Regional Recommendation (v2 — District-based) ─────────────────────────────

@router.post("/recommend/regional")
async def regional_crop_recommendation(req: RegionalCropRequest):
    """An extra beside the main model: ranks field crops by district records."""
    if not req.location and (req.latitude is None or req.longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Provide either 'location' (district name) or 'latitude'+'longitude'"
        )
    result = await recommend_regional(
        location=req.location,
        latitude=req.latitude,
        longitude=req.longitude,
        season=req.season.value,
        measured_ph=req.measured_ph,
    )
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/districts")
async def list_districts():
    """Returns all supported districts for the regional recommendation model."""
    districts = list_supported_districts()
    return {"districts": districts, "count": len(districts)}


@router.get("/district/{district_id}")
async def get_district(district_id: str):
    """Returns the name and state of a supported district."""
    info = get_district_info(district_id)
    if not info:
        raise HTTPException(status_code=404, detail=f"District '{district_id}' not supported")
    return info