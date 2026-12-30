"""
Supply History Service
======================
Tracks daily supply levels per region/crop in the ``supply_history``
MongoDB collection.  Provides helpers for recording snapshots,
querying historical trends, computing z-score anomaly metrics, and
cleaning up stale records.

Document schema
---------------
{
    "region":          str   – lowercase region name
    "crop":            str   – lowercase crop name
    "date":            datetime – the day in India, saved as midnight
    "total_supply_kg": float – aggregate supply for the day
    "listing_count":   int   – number of active listings
    "recorded_at":     datetime – full UTC timestamp of last upsert
}
"""

import datetime
import json
from threading import Lock
from typing import Any

import numpy as np
from pymongo import ASCENDING
from pymongo.errors import PyMongoError

from config.clock import india_today, utc_now
from config.database import db
from config.settings import settings

# ---------------------------------------------------------------------------
# Collection handle
# ---------------------------------------------------------------------------
supply_history_collection = db["supply_history"]


# ---------------------------------------------------------------------------
# Index creation (called once when the app starts, see main.py)
# ---------------------------------------------------------------------------
async def create_indexes() -> None:
    """Create a compound unique index on (region, crop, date).

    This ensures one document per region+crop+day and makes
    historical range queries efficient.
    """
    await supply_history_collection.create_index(
        [("region", ASCENDING), ("crop", ASCENDING), ("date", ASCENDING)],
        unique=True,
    )


# ---------------------------------------------------------------------------
# Local file, used with STORAGE_MODE=local
# ---------------------------------------------------------------------------
STORE_PATH = settings.local_data_dir / "local_supply_history.json"
_lock = Lock()


def _load() -> list[dict]:
    return json.loads(STORE_PATH.read_text(encoding="utf-8")) if STORE_PATH.exists() else []


def _day(date: datetime.date) -> datetime.datetime:
    """MongoDB stores no plain dates, so a day is saved as its midnight."""
    return datetime.datetime(date.year, date.month, date.day)


# ---------------------------------------------------------------------------
# 1. record_supply
# ---------------------------------------------------------------------------
async def record_supply(region: str, crop: str, total_supply_kg: float, listing_count: int) -> None:
    """Saves today's total. A second call on the same Indian day replaces it."""
    key = {"region": region.strip().lower(), "crop": crop.strip().lower(), "date": _day(india_today())}
    values = {"total_supply_kg": total_supply_kg, "listing_count": listing_count, "recorded_at": utc_now()}
    if not settings.uses_local_storage:
        await supply_history_collection.update_one(key, {"$set": values}, upsert=True)
        return
    key["date"], values["recorded_at"] = key["date"].isoformat(), values["recorded_at"].isoformat()
    with _lock:
        others = [day for day in _load() if any(day[name] != key[name] for name in key)]
        STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STORE_PATH.write_text(json.dumps([*others, {**key, **values}], indent=2), encoding="utf-8")


# ---------------------------------------------------------------------------
# 2. Reading
# ---------------------------------------------------------------------------
async def get_supply_history(region: str, crop: str, days: int = 30) -> list[dict[str, Any]]:
    """The last *days* days, oldest first, as {date, total_supply_kg, listing_count}."""
    pair = {"region": region.strip().lower(), "crop": crop.strip().lower()}
    first = _day(india_today() - datetime.timedelta(days=days))
    if settings.uses_local_storage:
        with _lock:
            found = [day for day in _load() if day["date"] >= first.isoformat()
                     and day["region"] == pair["region"] and day["crop"] == pair["crop"]]
        found.sort(key=lambda day: day["date"])
    else:
        cursor = supply_history_collection.find({**pair, "date": {"$gte": first}}).sort("date", ASCENDING)
        found = [{**day, "date": day["date"].isoformat()} async for day in cursor]
    return [{key: day[key] for key in ("date", "total_supply_kg", "listing_count")} for day in found]


async def recent_pairs(days: int) -> list[tuple[str, str]]:
    """Every (region, crop) that had supply in the last *days* days."""
    first = _day(india_today() - datetime.timedelta(days=days))
    if settings.uses_local_storage:
        with _lock:
            return list(dict.fromkeys(
                (day["region"], day["crop"]) for day in _load()
                if day["date"] >= first.isoformat() and day["total_supply_kg"] > 0))
    cursor = supply_history_collection.aggregate([
        {"$match": {"date": {"$gte": first}, "total_supply_kg": {"$gt": 0}}},
        {"$group": {"_id": {"region": "$region", "crop": "$crop"}}},
    ])
    return [(row["_id"]["region"], row["_id"]["crop"]) async for row in cursor]


# ---------------------------------------------------------------------------
# 3. compute_zscore  (synchronous – pure math)
# ---------------------------------------------------------------------------
Z_LEVELS = ((1.5, "normal"), (2.5, "elevated"), (3.5, "significant"))  # from the document
DAYS_NEEDED = 7


def compute_zscore(past_days: list[float], current_supply: float) -> dict[str, Any]:
    """How unusual today's supply is. `past_days` must not include today.

    `z_score` is None if it cannot be calculated: with fewer than seven days, or
    if every day had exactly the same supply.
    """
    days = len(past_days)
    result = {"z_score": None, "anomaly_level": "unknown", "days": days, "days_needed": DAYS_NEEDED,
              "average_kg": round(float(np.mean(past_days)), 2) if days else None}
    if days < DAYS_NEEDED:
        return {**result, "interpretation": f"Needs {DAYS_NEEDED} earlier days of supply. There are {days} so far."}
    spread = float(np.std(past_days))
    if spread < 1e-6:
        return {**result, "interpretation": "Every earlier day had the same supply, so there is no usual variation to compare with."}
    z = (current_supply - float(np.mean(past_days))) / spread
    level = next((name for limit, name in Z_LEVELS if abs(z) < limit), "critical")
    side = "above" if z > 0 else "below"
    text = "Supply is within its normal variation." if level == "normal" else \
        f"Supply is {'slightly' if level == 'elevated' else 'clearly' if level == 'significant' else 'far'} {side} normal."
    return {**result, "z_score": round(z, 2), "anomaly_level": level, "interpretation": text}


# ---------------------------------------------------------------------------
# 4. cleanup_old_records
# ---------------------------------------------------------------------------
async def cleanup_old_records(days_to_keep: int = 90) -> int:
    """Delete supply-history records older than *days_to_keep* days.

    Parameters
    ----------
    days_to_keep:
        Number of days of history to retain (default 90).

    Returns
    -------
    int
        Number of documents deleted.
    """
    try:
        cutoff = datetime.datetime.utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0,
        ) - datetime.timedelta(days=days_to_keep)

        result = await supply_history_collection.delete_many(
            {"date": {"$lt": cutoff}},
        )
        return result.deleted_count
    except PyMongoError:
        return 0
    except Exception:
        return 0
