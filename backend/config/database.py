from motor.motor_asyncio import AsyncIOMotorClient

from config.local_database import LocalDatabase
from config.settings import settings

if settings.uses_local_storage:
    db = LocalDatabase()
else:
    client = AsyncIOMotorClient(
        settings.mongodb_url,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        socketTimeoutMS=5000,
    )
    db = client[settings.database_name]


async def ping_database():
    await db.command("ping")

# Collections
users_collection = db["users"]
farmer_collection = db["farmer_data"]
broker_collection = db["broker_data"]
market_collection = db["market_data"]
market_alerts_collection = db["market_alerts"]

# New collections for Broker Demand Analysis module
supply_history_collection = db["supply_history"]
shipment_log_collection = db["shipment_log"]
deal_ratings_collection = db["deal_ratings"]

# Collection for Disease Scans & Weather Advisory correlation
disease_scans_collection = db["disease_scans"]

