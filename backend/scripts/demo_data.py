"""
Invented sample data for presentations. Used by run_demo.py.

Everything is created through the app's own rules, and every person's name ends
with "(demo)". Only earlier days and earlier shipments are written directly,
because the app itself cannot create the past.
"""

import datetime
import json

from config.clock import india_today
from models.market import InterestDecision, InterestInput, ListingAction, ListingInput
from models.shipment import RatingInput, ShipmentAction, ShipmentInput
from models.user import UserRegister
from routes.auth import create_account
from services import listing_service, shipment_service, shipment_store, supply_history_service, user_store

PEOPLE = {
    "farmer": dict(full_name="Lakshmi (demo)", role="farmer", location="Guntur", phone="9000000001"),
    "farmer2": dict(full_name="Ravi (demo)", role="farmer", location="Nashik", phone="9000000002"),
    "farmer3": dict(full_name="Suresh (demo)", role="farmer", location="Warangal", phone="9000000003"),
    "broker": dict(full_name="Arjun (demo)", role="broker", location="Guntur", phone="9000000011",
                   storage_capacity=dict(cold_storage_kg=8_000, dry_storage_kg=5_000)),
    "broker2": dict(full_name="Meena (demo)", role="broker", location="Hyderabad", phone="9000000012",
                    storage_capacity=dict(cold_storage_kg=15_000, dry_storage_kg=20_000)),
    "broker3": dict(full_name="Karthik (demo)", role="broker", location="Chennai", phone="9000000013",
                    storage_capacity=dict(cold_storage_kg=2_000, dry_storage_kg=30_000)),
    # Has not entered any storage, to show the neutral score
    "broker4": dict(full_name="Priya (demo)", role="broker", location="Bangalore", phone="9000000014"),
}

# Owner, region, crop, kg, rupees per kg. The first one is the example of the document.
LISTINGS = [
    ("farmer", "Guntur", "tomato", 5_000, 10), ("farmer", "Guntur", "rice", 8_000, 23),
    ("farmer", "Vijayawada", "tomato", 1_200, 11),
    ("farmer2", "Nashik", "onion", 9_000, 17), ("farmer2", "Pune", "onion", 1_200, 19),
    ("farmer2", "Aurangabad", "soybean", 2_500, 70), ("farmer2", "Nashik", "tomato", 1_800, 14),
    ("farmer3", "Warangal", "rice", 6_000, 25), ("farmer3", "Warangal", "cotton", 1_500, 85),
    ("farmer3", "Karimnagar", "maize", 4_000, 22),
]

# Supply on earlier days, so that "unusual" has something to be compared with
EARLIER_KG = {
    ("guntur", "tomato"): (2300, 2600, 2100, 2500, 2400, 2700, 2200, 2500, 2600, 2300),
    ("nashik", "onion"): (8200, 9100, 8700, 9400, 8800, 9000, 8500, 9200, 8900, 9300),
    ("warangal", "rice"): (5200, 5600, 5900, 5400, 5800, 6100, 5700, 5500, 6000, 5900),
}

# Kg, receiver, days ago, stars from both sides (None = still on the way)
SHIPMENTS = [(1_000, "broker2", 9, (5, 4)), (700, "broker2", 5, (4, 5)), (500, "broker3", 1, None)]


def email(name: str) -> str:
    return f"{name}@example.com"


async def create(password: str) -> None:
    people = {}
    for name, details in PEOPLE.items():
        reply = await create_account(UserRegister(email=email(name), password=password, **details))
        people[name] = await user_store.find_by_id(reply["id"])

    for owner, region, crop, quantity, price in LISTINGS:
        await _list(people[owner], region, crop, quantity, price)
    await _shipments(people)
    _earlier_days()


async def _list(farmer: dict, region: str, crop: str, quantity: float, price: float) -> str:
    data = ListingInput(location=region, crop_name=crop, quantity=quantity, price=price)
    return (await listing_service.add(data, farmer))["listing"]["id"]


async def _shipments(people: dict) -> None:
    farmer, sender = people["farmer"], people["broker"]
    listing = await _list(farmer, "Guntur", "tomato", 2_500, 10)
    await listing_service.ask(listing, InterestInput(), sender)
    await listing_service.decide(listing, sender["_id"], InterestDecision.accept, farmer)
    await listing_service.change_status(listing, ListingAction.sold, farmer)

    past = {}
    for kilograms, receiver, days, stars in SHIPMENTS:
        partner = people[receiver]
        shipment = (await shipment_service.create(ShipmentInput(
            listing_id=listing, destination_region=partner["location"], quantity_kg=kilograms,
            receiver_id=partner["_id"], price_per_kg=14), sender))["id"]
        await shipment_service.act(shipment, ShipmentAction.accept, partner)
        await shipment_service.act(shipment, ShipmentAction.send, sender)
        if stars:
            await shipment_service.act(shipment, ShipmentAction.deliver, partner)
            await shipment_service.rate(shipment, RatingInput(stars=stars[0]), sender)
            await shipment_service.rate(shipment, RatingInput(stars=stars[1]), partner)
        past[shipment] = days

    saved = shipment_store._load()
    for item in saved:
        start = item["created_at"] - datetime.timedelta(days=past[item["_id"]])
        for step, hours in (("created_at", 0), ("accepted_at", 3), ("sent_at", 6), ("delivered_at", 20)):
            if item[step]:
                item[step] = start + datetime.timedelta(hours=hours)
    shipment_store._write(saved)


def _earlier_days() -> None:
    days = supply_history_service._load()
    for (region, crop), amounts in EARLIER_KG.items():
        for ago, amount in enumerate(reversed(amounts), start=1):
            day = supply_history_service._day(india_today() - datetime.timedelta(days=ago))
            days.append({"region": region, "crop": crop, "date": day.isoformat(),
                         "total_supply_kg": amount, "listing_count": 2, "recorded_at": day.isoformat()})
    supply_history_service.STORE_PATH.write_text(json.dumps(days, indent=2), encoding="utf-8")
