"""
Saves disease scans. A farmer can only see and resolve their own scans.

Scans are also kept in memory, so the weather page still works for the current
session when MongoDB is unavailable.
"""

import datetime
import logging
import re
from typing import List, Optional

from pymongo.errors import PyMongoError

from config.clock import as_utc, utc_now
from config.database import disease_scans_collection

logger = logging.getLogger("uvicorn.error")

MAX_IN_MEMORY = 100
_in_memory: List[dict] = []


def _place(location: Optional[str]) -> str:
    """City part of a location. Empty means every location."""
    place = (location or "").split(",")[0].strip().lower()
    return "" if place == "all" else place


def _with_time_zone(scan: dict) -> dict:
    """Older scans have a UTC time without a time zone, so an app would show the wrong day."""
    if not scan.get("created_at"):
        return scan
    return {**scan, "created_at": as_utc(datetime.datetime.fromisoformat(scan["created_at"])).isoformat()}


async def save(scan: dict) -> None:
    _in_memory.insert(0, scan)
    del _in_memory[MAX_IN_MEMORY:]
    try:
        await disease_scans_collection.replace_one(
            {"_id": scan["scan_id"]}, {**scan, "_id": scan["scan_id"]}, upsert=True
        )
    except PyMongoError as error:
        logger.warning("Disease scan kept in memory only: %s", error)


async def find_active(user_id: str, location: Optional[str] = None, limit: int = 20) -> List[dict]:
    place = _place(location)
    query = {"user_id": user_id, "active": True}
    if place:
        query["location"] = {"$regex": re.escape(place), "$options": "i"}
    try:
        cursor = disease_scans_collection.find(query).sort("created_at", -1).limit(limit)
        scans = []
        async for scan in cursor:
            scan.pop("_id", None)
            scans.append(_with_time_zone(scan))
        return scans
    except PyMongoError as error:
        logger.warning("Reading disease scans from memory: %s", error)

    return [
        _with_time_zone(scan) for scan in _in_memory
        if scan["user_id"] == user_id and scan["active"] and place in scan["location"].lower()
    ][:limit]


async def resolve(user_id: str, scan_id: str) -> bool:
    """Mark a scan as treated. False if this user has no such scan."""
    return await _change(user_id, scan_id, {"active": False, "resolved_at": utc_now().isoformat()})


async def add_feedback(user_id: str, scan_id: str, answer: str) -> bool:
    """What the farmer thinks of the result. Useful for checks, but not a proven diagnosis."""
    return await _change(user_id, scan_id, {"feedback": answer, "feedback_at": utc_now().isoformat()})


async def _change(user_id: str, scan_id: str, changes: dict) -> bool:
    found = False
    for scan in _in_memory:
        if scan["scan_id"] == scan_id and scan["user_id"] == user_id:
            scan.update(changes)
            found = True
    try:
        result = await disease_scans_collection.update_one(
            {"_id": scan_id, "user_id": user_id}, {"$set": changes}
        )
        found = found or result.matched_count > 0
    except PyMongoError as error:
        if not found:
            raise
        logger.warning("Disease scan changed in memory only: %s", error)
    return found
