import datetime
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from middleware.auth_middleware import require_farmer
from services import disease_scan_store
from services.disease_service import predict_disease

router = APIRouter(prefix="/disease", tags=["Disease Detection"])


@router.post("/predict")
async def detect_disease(
    file: UploadFile = File(...),
    location: Optional[str] = Form(None, max_length=100),
    user: dict = Depends(require_farmer),
):
    # Validate file type
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Only image files are allowed"
        )

    # Read image bytes
    image_bytes = await file.read()

    # Run prediction (with optional location for weather-aware analysis)
    result = await predict_disease(image_bytes, location=location)

    if not result["success"]:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    # If a disease was diagnosed, persist the scan record for Weather Advisory integration
    if result.get("status") == "diseased":
        scan_id = str(uuid.uuid4())
        scan_record = {
            "scan_id": scan_id,
            "user_id": str(user["_id"]),
            "location": (location or "Unknown").strip(),
            "crop": (result.get("crop") or "").lower(),
            "disease": result.get("disease", ""),
            "raw_class": result.get("raw_class", ""),
            "status": "diseased",
            "severity": result.get("severity", "Medium"),
            "confidence": result.get("confidence", 0),
            "treatment": result.get("treatment", ""),
            "prevention": result.get("prevention", ""),
            "created_at": datetime.datetime.utcnow().isoformat(),
            "active": True
        }
        await disease_scan_store.save(scan_record)
        result["scan_id"] = scan_id
        result["persisted"] = True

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
