"""
The only place that reads and writes crop listings.

STORAGE_MODE=mongo uses MongoDB and nothing else: if the database is down, the
request fails with 503. STORAGE_MODE=local uses a JSON file, for development.
"""

import datetime
import json
import uuid
from dataclasses import dataclass, field
from threading import Lock

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

from config.clock import as_utc, utc_now
from config.database import market_collection
from config.settings import settings

STORE_PATH = settings.local_data_dir / "local_market_listings.json"
_lock = Lock()

SORTS = {
    "newest": ("created_at", DESCENDING),
    "price_low": ("price_per_kg", ASCENDING),
    "price_high": ("price_per_kg", DESCENDING),
    "quantity": ("quantity_kg", DESCENDING),
}


@dataclass
class Filters:
    """Which listings to read. By default, those that are open right now."""

    crop: str | None = None
    regions: list[str] | None = None     # lowercase standard names
    min_price: float | None = None       # rupees per kg
    max_price: float | None = None
    now: datetime.datetime = field(default_factory=utc_now)

    def as_query(self) -> dict:
        # A listing saved before Module 5 has no end date and stays open.
        query = {
            "status": "available",
            "$or": [{"expires_at": {"$gt": self.now}}, {"expires_at": None}],
        }
        if self.crop:
            query["crop_name"] = self.crop
        if self.regions is not None:
            query["location"] = {"$in": self.regions}
        price = {}
        if self.min_price is not None:
            price["$gte"] = self.min_price
        if self.max_price is not None:
            price["$lte"] = self.max_price
        if price:
            query["price_per_kg"] = price
        return query

    def matches(self, listing: dict) -> bool:
        ends = listing.get("expires_at")
        price = listing["price_per_kg"]
        return (
            listing["status"] == "available"
            and (ends is None or ends > self.now)
            and (not self.crop or listing["crop_name"] == self.crop)
            and (self.regions is None or listing["location"] in self.regions)
            and (self.min_price is None or price >= self.min_price)
            and (self.max_price is None or price <= self.max_price)
        )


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


def _write(listings: list[dict]) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(listings, indent=2, default=lambda value: value.isoformat())
    STORE_PATH.write_text(text, encoding="utf-8")


# ── MongoDB ───────────────────────────────────────────────────────────────────

def _from_mongo(listing: dict | None) -> dict | None:
    """The same shape as a local listing: text id, times with a time zone."""
    if listing is None:
        return None
    listing["_id"] = str(listing["_id"])
    for record in (listing, *listing.get("interests", [])):
        for key, value in record.items():
            if isinstance(value, datetime.datetime):
                record[key] = as_utc(value)
    return listing


async def create_indexes() -> None:
    await market_collection.create_index([("status", ASCENDING), ("location", ASCENDING), ("crop_name", ASCENDING)])
    await market_collection.create_index([("farmer_id", ASCENDING)])
    await market_collection.create_index([("interests.broker_id", ASCENDING)])


# ── Used by the services ──────────────────────────────────────────────────────

async def insert(listing: dict) -> str:
    listing = {**listing, "version": 1}
    if settings.uses_local_storage:
        with _lock:
            listing["_id"] = str(uuid.uuid4())
            _write([*_load(), listing])
        return listing["_id"]
    return str((await market_collection.insert_one(listing)).inserted_id)


async def get(listing_id: str) -> dict | None:
    if settings.uses_local_storage:
        with _lock:
            return next((item for item in _load() if item["_id"] == listing_id), None)
    if not ObjectId.is_valid(listing_id):
        return None
    return _from_mongo(await market_collection.find_one({"_id": ObjectId(listing_id)}))


async def save(listing: dict) -> bool:
    """Saves a listing read earlier. False if someone else changed it since then."""
    read_version = listing.get("version")
    changed = {**listing, "version": (read_version or 0) + 1}
    if settings.uses_local_storage:
        with _lock:
            listings = _load()
            for index, item in enumerate(listings):
                if item["_id"] == listing["_id"] and item.get("version") == read_version:
                    listings[index] = changed
                    _write(listings)
                    return True
        return False
    del changed["_id"]
    result = await market_collection.replace_one(
        {"_id": ObjectId(listing["_id"]), "version": read_version}, changed
    )
    return result.matched_count == 1


async def search(filters: Filters, sort: str = "newest", skip: int = 0, limit: int = 20) -> list[dict]:
    key, direction = SORTS[sort]
    if settings.uses_local_storage:
        with _lock:
            found = [item for item in _load() if filters.matches(item)]
        found.sort(key=lambda item: item["_id"])
        found.sort(key=lambda item: item[key], reverse=direction == DESCENDING)
        return found[skip:skip + limit]
    cursor = market_collection.find(filters.as_query()).sort([(key, direction), ("_id", ASCENDING)])
    return [_from_mongo(item) async for item in cursor.skip(skip).limit(limit)]


async def totals(filters: Filters) -> list[dict]:
    """Open supply for each region and crop."""
    if settings.uses_local_storage:
        with _lock:
            found = [item for item in _load() if filters.matches(item)]
        groups: dict[tuple, dict] = {}
        for item in found:
            pair = (item["location"], item["crop_name"])
            price, quantity = item["price_per_kg"], item["quantity_kg"]
            group = groups.setdefault(pair, {"quantity_kg": 0, "listings": 0, "value": 0,
                                             "min_price": price, "max_price": price})
            group["quantity_kg"] += quantity
            group["listings"] += 1
            group["value"] += price * quantity
            group["min_price"] = min(group["min_price"], price)
            group["max_price"] = max(group["max_price"], price)
        rows = [{"region": region, "crop": crop, **group} for (region, crop), group in groups.items()]
    else:
        cursor = market_collection.aggregate([
            {"$match": filters.as_query()},
            {"$group": {
                "_id": {"region": "$location", "crop": "$crop_name"},
                "quantity_kg": {"$sum": "$quantity_kg"},
                "listings": {"$sum": 1},
                "value": {"$sum": {"$multiply": ["$quantity_kg", "$price_per_kg"]}},
                "min_price": {"$min": "$price_per_kg"},
                "max_price": {"$max": "$price_per_kg"},
            }},
        ])
        rows = [{**row.pop("_id"), **row} async for row in cursor]
    for row in rows:
        # A large listing counts more than a small one
        row["average_price"] = round(row.pop("value") / row["quantity_kg"], 2)
        row["quantity_kg"] = round(row["quantity_kg"], 2)
    return sorted(rows, key=lambda row: (row["region"], row["crop"]))


async def expired_since(start: datetime.datetime) -> list[dict]:
    """Listings with an owner that ran out between `start` and now."""
    now = utc_now()
    return await _find_newest(
        {"status": "available", "farmer_id": {"$ne": None}, "expires_at": {"$gt": start, "$lte": now}},
        lambda item: item["status"] == "available" and item.get("farmer_id")
        and item.get("expires_at") and start < item["expires_at"] <= now,
    )


async def of_farmer(farmer_id: str) -> list[dict]:
    return await _find_newest({"farmer_id": farmer_id}, lambda item: item.get("farmer_id") == farmer_id)


async def with_interest_from(broker_id: str) -> list[dict]:
    return await _find_newest(
        {"interests.broker_id": broker_id},
        lambda item: any(i["broker_id"] == broker_id for i in item.get("interests", [])),
    )


async def _find_newest(query: dict, matches) -> list[dict]:
    if settings.uses_local_storage:
        with _lock:
            found = [item for item in _load() if matches(item)]
        return sorted(found, key=lambda item: item["created_at"], reverse=True)
    cursor = market_collection.find(query).sort("created_at", DESCENDING)
    return [_from_mongo(item) async for item in cursor]
