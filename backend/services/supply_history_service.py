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
def compute_zscore(
    supply_history: list[float],
    current_supply: float,
) -> dict[str, Any]:
    """Compute z-score anomaly metrics for *current_supply* against
    a list of historical supply values.

    Parameters
    ----------
    supply_history:
        Historical supply values (e.g. ``total_supply_kg`` for each day).
    current_supply:
        Today's supply value to evaluate.

    Returns
    -------
    dict
        Keys: ``mean_30d``, ``std_30d``, ``z_score``, ``anomaly_level``,
        ``interpretation``, ``data_points``, ``sufficient_data``.

    Notes
    -----
    Anomaly levels based on absolute z-score:

    * ``< 1.0`` → **normal** – "Supply within normal variation"
    * ``1.0 – 2.0`` → **elevated** – "Supply above average, worth monitoring"
    * ``2.0 – 3.0`` → **significant** – "Supply significantly above normal — HIGH anomaly"
    * ``> 3.0`` → **critical** – "Extreme supply spike — CRITICAL anomaly"

    If fewer than 7 data points are available the function returns
    ``sufficient_data=False`` with ``z_score=0`` and
    ``anomaly_level="insufficient_data"``.
    """
    data_points = len(supply_history)

    # ---- Insufficient data guard ----
    if data_points < 7:
        return {
            "mean_30d": 0.0,
            "std_30d": 0.0,
            "z_score": 0.0,
            "anomaly_level": "insufficient_data",
            "interpretation": (
                f"Only {data_points} data point(s) available; "
                "need at least 7 for meaningful analysis"
            ),
            "data_points": data_points,
            "sufficient_data": False,
        }

    # ---- Compute statistics ----
    arr = np.array(supply_history, dtype=np.float64)
    mean_val = float(np.mean(arr))
    std_val = float(np.std(arr, ddof=0))  # population std

    if std_val == 0:
        z_score = 0.0
    else:
        z_score = float((current_supply - mean_val) / std_val)

    # ---- Classify anomaly ----
    abs_z = abs(z_score)
    if abs_z >= 3.0:
        anomaly_level = "critical"
        interpretation = "Extreme supply spike — CRITICAL anomaly"
    elif abs_z >= 2.0:
        anomaly_level = "significant"
        interpretation = "Supply significantly above normal — HIGH anomaly"
    elif abs_z >= 1.0:
        anomaly_level = "elevated"
        interpretation = "Supply above average, worth monitoring"
    else:
        anomaly_level = "normal"
        interpretation = "Supply within normal variation"

    return {
        "mean_30d": round(mean_val, 2),
        "std_30d": round(std_val, 2),
        "z_score": round(z_score, 2),
        "anomaly_level": anomaly_level,
        "interpretation": interpretation,
        "data_points": data_points,
        "sufficient_data": True,
    }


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
