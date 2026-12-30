"""
The only place that reads and writes shipments.

STORAGE_MODE=mongo uses the `shipment_log` collection. STORAGE_MODE=local uses a
JSON file, for development. Records from before Module 7 have no `sender_id` or
`created_at`, so they are left out: they belonged to no real broker or listing.

Ratings are kept inside their shipment, so nobody can rate the same one twice.
"""

import datetime
import json
import uuid
from threading import Lock

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

from config.clock import as_utc
from config.database import shipment_log_collection
from config.settings import settings

STORE_PATH = settings.local_data_dir / "local_shipments.json"
_lock = Lock()


# ── Local JSON file ───────────────────────────────────────────────────────────

def _read_times(record: dict) -> dict:
    return {
        key: as_utc(datetime.datetime.fromisoformat(value)) if key.endswith("_at") and value else value
        for key, value in record.items()
    }


def _load() -> list[dict]:
    if not STORE_PATH.exists():
        return []
    return json.loads(STORE_PATH.read_text(encoding="utf-8"), object_hook=_read_times)


def _write(shipments: list[dict]) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(shipments, indent=2, default=lambda value: value.isoformat())
    STORE_PATH.write_text(text, encoding="utf-8")


# ── MongoDB ───────────────────────────────────────────────────────────────────

def _from_mongo(shipment: dict | None) -> dict | None:
    if shipment is None:
        return None
    shipment["_id"] = str(shipment["_id"])
    for record in (shipment, *shipment.get("ratings", [])):
        for key, value in record.items():
            if isinstance(value, datetime.datetime):
                record[key] = as_utc(value)
    return shipment


async def create_indexes() -> None:
    await shipment_log_collection.create_index([("sender_id", ASCENDING), ("created_at", DESCENDING)])
    await shipment_log_collection.create_index([("receiver_id", ASCENDING), ("created_at", DESCENDING)])
    await shipment_log_collection.create_index([("crop", ASCENDING), ("status", ASCENDING), ("created_at", ASCENDING)])


# ── Used by the services ──────────────────────────────────────────────────────

async def insert(shipment: dict) -> str:
    shipment = {**shipment, "version": 1}
    if settings.uses_local_storage:
        with _lock:
            shipment["_id"] = str(uuid.uuid4())
            _write([*_load(), shipment])
        return shipment["_id"]
    return str((await shipment_log_collection.insert_one(shipment)).inserted_id)


async def get(shipment_id: str) -> dict | None:
    if settings.uses_local_storage:
        with _lock:
            return next((item for item in _load() if item["_id"] == shipment_id), None)
    if not ObjectId.is_valid(shipment_id):
        return None
    return _from_mongo(await shipment_log_collection.find_one(
        {"_id": ObjectId(shipment_id), "sender_id": {"$exists": True}}))


async def save(shipment: dict) -> bool:
    """Saves a shipment read earlier. False if someone else changed it since then."""
    read_version = shipment["version"]
    changed = {**shipment, "version": read_version + 1}
    if settings.uses_local_storage:
        with _lock:
            shipments = _load()
            for index, item in enumerate(shipments):
                if item["_id"] == shipment["_id"] and item["version"] == read_version:
                    shipments[index] = changed
                    _write(shipments)
                    return True
        return False
    del changed["_id"]
    result = await shipment_log_collection.replace_one(
        {"_id": ObjectId(shipment["_id"]), "version": read_version}, changed)
    return result.matched_count == 1


async def of_brokers(broker_ids: list[str]) -> list[dict]:
    """Every shipment that one of these brokers sent or received, newest first."""
    return await _find(
        {"$or": [{"sender_id": {"$in": broker_ids}}, {"receiver_id": {"$in": broker_ids}}]},
        lambda item: item["sender_id"] in broker_ids or item["receiver_id"] in broker_ids)


async def on_the_way(crop: str, since: datetime.datetime) -> list[dict]:
    """Shipments of this crop that have not arrived or been cancelled."""
    return await _find(
        {"crop": crop, "status": {"$in": ["pending", "in_transit"]}, "created_at": {"$gt": since}},
        lambda item: item["crop"] == crop and item["status"] in ("pending", "in_transit") and item["created_at"] > since)


async def pending_before(moment: datetime.datetime) -> list[dict]:
    return await _find({"status": "pending", "created_at": {"$lt": moment}},
                       lambda item: item["status"] == "pending" and item["created_at"] < moment)


async def _find(query: dict, matches) -> list[dict]:
    if settings.uses_local_storage:
        with _lock:
            found = [item for item in _load() if matches(item)]
        return sorted(found, key=lambda item: item["created_at"], reverse=True)
    cursor = shipment_log_collection.find(query).sort("created_at", DESCENDING)
    return [_from_mongo(item) async for item in cursor]
