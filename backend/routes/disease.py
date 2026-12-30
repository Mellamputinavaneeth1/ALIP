import datetime
import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from middleware.auth_middleware import require_farmer
from services import disease_scan_store
from services.disease_service import predict_disease

router = APIRouter(prefix="/disease", tags=["Disease Detection"])


class Feedback(BaseModel):
    answer: Literal["yes", "no", "unknown"]


@router.post("/predict")
async def detect_disease(
    file: UploadFile = File(...),
    crop: Literal["tomato", "potato", "corn", "pepper"] = Form(...),
    location: Optional[str] = Form(None, max_length=100),
    user: dict = Depends(require_farmer),
):
    """
    Checks one leaf. "outcome" is disease, healthy, unclear, other_plant or wrong_crop.
    The photo itself is not stored.
    """
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    result = await predict_disease(await file.read(), crop, location)
    if not result["success"]:
        raise HTTPException(status_code=result["status_code"], detail=result["error"])

    if result["outcome"] in ("disease", "healthy"):
        result["scan_id"] = str(uuid.uuid4())
        await disease_scan_store.save({
            "scan_id": result["scan_id"],
            "user_id": str(user["_id"]),
            "location": (location or "Unknown").strip(),
            "crop": crop,
            "disease": result["disease"],
            "raw_class": result["raw_class"],
            "status": "diseased" if result["outcome"] == "disease" else "healthy",
            "certainty": result["certainty"],
            "model_version": result["model_version"],
            "created_at": datetime.datetime.utcnow().isoformat(),
            "active": result["outcome"] == "disease",  # active scans appear on the weather page
        })
    return result


@router.get("/active-scans/{location}")
async def get_active_scans(location: str, user: dict = Depends(require_farmer)):
    """Your own active disease scans at a location ("all" for every location)."""
    scans = await disease_scan_store.find_active(str(user["_id"]), location)
    return {"success": True, "count": len(scans), "scans": scans}


@router.post("/scan/{scan_id}/resolve")
async def resolve_disease_scan(scan_id: str, user: dict = Depends(require_farmer)):
    """Mark one of your own disease scans as treated."""
    if not await disease_scan_store.resolve(str(user["_id"]), scan_id):
        raise HTTPException(status_code=404, detail="Scan not found")
    return {"success": True, "scan_id": scan_id, "active": False}


@router.post("/scan/{scan_id}/feedback")
async def rate_disease_scan(scan_id: str, feedback: Feedback, user: dict = Depends(require_farmer)):
    """Say whether one of your own results was right."""
    if not await disease_scan_store.add_feedback(str(user["_id"]), scan_id, feedback.answer):
        raise HTTPException(status_code=404, detail="Scan not found")
    return {"success": True}
