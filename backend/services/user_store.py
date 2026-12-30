"""
The only place that reads and writes user accounts.

STORAGE_MODE=mongo uses MongoDB and nothing else: if the database is down, the
request fails with 503. Accounts are never written to or checked against local
files in that mode, because an old local copy could let the wrong person in.
STORAGE_MODE=local uses a JSON file and is for development.
"""

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.collation import Collation
from pymongo.errors import DuplicateKeyError

from config.database import users_collection
from config.settings import settings
from services import local_auth_store

# Treats A@x.com and a@x.com as the same address, including in older records.
IGNORE_CASE = Collation(locale="en", strength=2)


class EmailAlreadyUsed(Exception):
    pass


async def create_indexes() -> None:
    await users_collection.create_index(
        "email", unique=True, collation=IGNORE_CASE, name="unique_email"
    )


async def find_by_email(email: str) -> dict | None:
    if settings.uses_local_storage:
        return await local_auth_store.find_user_by_email(email)
    return await users_collection.find_one({"email": email}, collation=IGNORE_CASE)


async def find_by_id(user_id: str) -> dict | None:
    if settings.uses_local_storage:
        return await local_auth_store.find_user_by_id(user_id)
    if not ObjectId.is_valid(user_id):
        return None
    return await users_collection.find_one({"_id": ObjectId(user_id)})


async def farmer_locations() -> list[str]:
    """Every place where at least one farmer lives, for weather warnings."""
    if settings.uses_local_storage:
        return await local_auth_store.farmer_locations()
    found = await users_collection.distinct("location", {"role": "farmer"})
    return [place for place in found if place]


async def brokers() -> list[dict]:
    """Brokers with a place in their profile, without their password."""
    if settings.uses_local_storage:
        return await local_auth_store.brokers()
    return [user async for user in users_collection.find(
        {"role": "broker", "location": {"$nin": [None, ""]}}, {"password": 0})]


async def insert(user: dict) -> str:
    if await find_by_email(user["email"]):
        raise EmailAlreadyUsed
    if settings.uses_local_storage:
        return await local_auth_store.insert_user(user)
    try:
        result = await users_collection.insert_one(user)
    except DuplicateKeyError:  # two people registered at the same moment
        raise EmailAlreadyUsed from None
    return str(result.inserted_id)


async def update(user_id: str, fields: dict) -> dict | None:
    if settings.uses_local_storage:
        return await local_auth_store.update_user(user_id, fields)
    return await users_collection.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": fields},
        return_document=ReturnDocument.AFTER,
    )
