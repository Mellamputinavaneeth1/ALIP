"""
The only place that reads and writes notifications.

STORAGE_MODE=mongo uses the `market_alerts` collection. STORAGE_MODE=local uses
a JSON file, for development. Records that older versions left in the collection
have no audience, so nobody sees them.

One notification can be for many people, so each keeps a list of who read it.
"""

import datetime
import json
import uuid
from threading import Lock

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError

from config.clock import as_utc, utc_now
from config.database import market_alerts_collection
from config.settings import settings

STORE_PATH = settings.local_data_dir / "local_notifications.json"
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


def _write(notes: list[dict]) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STORE_PATH.write_text(json.dumps(notes, indent=2, default=lambda value: value.isoformat()), encoding="utf-8")


def _change(matches, change) -> int:
    """Changes every matching record in the file. Returns how many."""
    with _lock:
        notes = _load()
        found = [note for note in notes if matches(note)]
        for note in found:
            change(note)
        if found:
            _write(notes)
        return len(found)


# ── MongoDB ───────────────────────────────────────────────────────────────────

def _from_mongo(note: dict | None) -> dict | None:
    if note is None:
        return None
    return {key: str(value) if key == "_id" else as_utc(value) if isinstance(value, datetime.datetime) else value
            for key, value in note.items()}


async def create_indexes() -> None:
    await market_alerts_collection.create_index([("audience", ASCENDING), ("created_at", DESCENDING)])
    # Two servers can never open the same alert, or send the same message, twice
    await market_alerts_collection.create_index(
        "key", unique=True, name="one_active_alert", partialFilterExpression={"active": True})
    await market_alerts_collection.create_index(
        "once", unique=True, name="send_once", partialFilterExpression={"once": {"$type": "string"}})


# ── Writing ───────────────────────────────────────────────────────────────────

async def insert(note: dict) -> bool:
    """False if this alert is already open or this message was already sent."""
    if settings.uses_local_storage:
        with _lock:
            notes = _load()
            for old in notes:
                if (note["active"] and old["active"] and old["key"] == note["key"]) or (
                        note.get("once") and old.get("once") == note["once"]):
                    return False
            _write([*notes, {**note, "_id": str(uuid.uuid4())}])
        return True
    try:
        await market_alerts_collection.insert_one(dict(note))
        return True
    except DuplicateKeyError:
        return False


async def latest(key: str, state: str) -> dict | None:
    """The newest alert about this problem, open or ended."""
    if settings.uses_local_storage:
        with _lock:
            found = [note for note in reversed(_load()) if note["key"] == key and note["state"] == state]
        return max(found, key=lambda note: note["created_at"], default=None)
    return _from_mongo(await market_alerts_collection.find_one(
        {"key": key, "state": state}, sort=[("created_at", DESCENDING)]))


async def update(note_id: str, fields: dict) -> None:
    if settings.uses_local_storage:
        _change(lambda note: note["_id"] == note_id, lambda note: note.update(fields))
        return
    try:
        await market_alerts_collection.update_one({"_id": ObjectId(note_id)}, {"$set": fields})
    except DuplicateKeyError:
        pass  # another server has just opened the same alert


async def close(key: str) -> None:
    fields = {"active": False, "closed_at": utc_now()}
    if settings.uses_local_storage:
        _change(lambda note: note["active"] and note["key"] == key, lambda note: note.update(fields))
        return
    await market_alerts_collection.update_many({"key": key, "active": True}, {"$set": fields})


async def active_keys(prefix: str) -> list[str]:
    if settings.uses_local_storage:
        with _lock:
            return [note["key"] for note in _load() if note["active"] and note["key"].startswith(prefix)]
    cursor = market_alerts_collection.find({"active": True, "key": {"$gte": prefix, "$lt": prefix + "\uffff"}}, {"key": 1})
    return [note["key"] async for note in cursor]


# ── Reading, for one person ───────────────────────────────────────────────────

class Inbox:
    """What one person may see: messages for them, and for their role and region.

    Ended alerts from before they joined are left out.
    """

    def __init__(self, user_id: str, audiences: list[str], joined: datetime.datetime | None):
        self.user_id, self.audiences, self.joined = user_id, audiences, joined

    def _query(self, unread: bool = False) -> dict:
        query = {"audience": {"$in": self.audiences}}
        if self.joined:
            query["$or"] = [{"active": True}, {"created_at": {"$gte": self.joined}}]
        if unread:
            query["read_by"] = {"$ne": self.user_id}
        return query

    def _matches(self, note: dict, unread: bool = False) -> bool:
        return (
            any(audience in self.audiences for audience in note["audience"])
            and (not self.joined or note["active"] or note["created_at"] >= self.joined)
            and not (unread and self.user_id in note["read_by"])
        )

    async def page(self, unread: bool, skip: int, limit: int) -> list[dict]:
        if settings.uses_local_storage:
            with _lock:
                found = [note for note in reversed(_load()) if self._matches(note, unread)]
            found.sort(key=lambda note: note["created_at"], reverse=True)
            return found[skip:skip + limit]
        cursor = market_alerts_collection.find(self._query(unread)).sort([("created_at", DESCENDING), ("_id", DESCENDING)])
        return [_from_mongo(note) async for note in cursor.skip(skip).limit(limit)]

    async def count(self, unread: bool = False) -> int:
        if settings.uses_local_storage:
            with _lock:
                return sum(self._matches(note, unread) for note in _load())
        return await market_alerts_collection.count_documents(self._query(unread))

    async def mark_read(self, note_id: str) -> bool:
        """False if this person has no such notification."""
        if settings.uses_local_storage:
            return _change(lambda note: note["_id"] == note_id and self._matches(note), self._add_reader) > 0
        if not ObjectId.is_valid(note_id):
            return False
        result = await market_alerts_collection.update_one(
            {**self._query(), "_id": ObjectId(note_id)}, {"$addToSet": {"read_by": self.user_id}})
        return result.matched_count > 0

    async def mark_all_read(self, up_to: datetime.datetime) -> None:
        """Up to the newest one on the screen, so a later one stays unread."""
        if settings.uses_local_storage:
            _change(lambda note: self._matches(note, True) and note["created_at"] <= up_to, self._add_reader)
            return
        await market_alerts_collection.update_many(
            {"$and": [self._query(True), {"created_at": {"$lte": up_to}}]}, {"$addToSet": {"read_by": self.user_id}})

    def _add_reader(self, note: dict) -> None:
        if self.user_id not in note["read_by"]:
            note["read_by"].append(self.user_id)
