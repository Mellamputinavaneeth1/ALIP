"""
Rules for shipments between regions: transport cost, allowed steps and ratings.

    pending -> in transit -> delivered
       \\____________\\____ cancelled

A shipment takes stock from a listing that a farmer sold to the sender. With a
receiving broker, that broker accepts first and confirms the arrival. Without
one, the sender confirms it.
"""

import datetime
import math

from config.clock import utc_now
from data.crops import TRANSPORT_RATES
from data.market_info import crop_label
from data.regions import resolve_region
from models.shipment import RatingInput, ShipmentAction, ShipmentInput
from services import listing_store, notification_service, reliability_service, shipment_store, user_store
from services.listing_service import ListingError, accepted_by, find_region, remaining_kg
from services.region_service import get_distance_between

MAX_DISTANCE_KM = 500          # from the document
ROAD_FACTOR = 1.3              # road distance / straight line, an assumption
EXPIRY_DAYS = 7                # a shipment that never leaves is cancelled
NOT_FOUND = "This shipment was not found."
CHANGED = "This shipment has just been changed. Please reload and try again."


class ShipmentError(ListingError):
    """A clear message for the user, with the HTTP status that fits it."""


# ── Cost ──────────────────────────────────────────────────────────────────────

def calculate_transport_cost(distance_km: float, quantity_kg: float, truck_type: str) -> dict:
    """Distance x rate, for as many trucks as the quantity needs."""
    truck = TRANSPORT_RATES[truck_type]
    trucks = max(1, math.ceil(quantity_kg / truck["capacity_kg"]))
    total = distance_km * truck["rate_per_km"] * trucks
    return {
        "truck_type": truck_type, "truck_label": truck["label"], "rate_per_km": truck["rate_per_km"],
        "trucks": trucks, "total_cost": round(total, 2),
        "cost_per_100kg": round(total / quantity_kg * 100, 2),
    }


# ── What each person sees ─────────────────────────────────────────────────────

def _allowed(shipment: dict, broker_id: str) -> list[str]:
    status, accepted = shipment["status"], shipment["accepted_at"]
    sends, receives = broker_id == shipment["sender_id"], broker_id == shipment["receiver_id"]
    actions = []
    if status == "pending":
        if receives and not accepted:
            actions.append("accept")
        if sends and (accepted or not shipment["receiver_id"]):
            actions.append("send")
        actions.append("cancel")
    elif status == "in_transit":
        if receives or not shipment["receiver_id"]:
            actions.append("deliver")
        if sends:
            actions.append("cancel")
    return actions


def _rating_by(shipment: dict, broker_id: str) -> dict | None:
    return next((rating for rating in shipment["ratings"] if rating["rater_id"] == broker_id), None)


def view(shipment: dict, broker_id: str) -> dict:
    """Phone numbers appear only after the receiving broker has accepted."""
    sends = broker_id == shipment["sender_id"]
    other = "receiver" if sends else "sender"
    mine = _rating_by(shipment, broker_id)
    partner = None
    if shipment["receiver_id"]:
        partner = {"name": shipment[f"{other}_name"],
                   "phone": shipment[f"{other}_phone"] if shipment["accepted_at"] else None}
    who = shipment["cancelled_by"]
    return {
        "id": shipment["_id"], "role": "sender" if sends else "receiver", "partner": partner,
        "crop_label": crop_label(shipment["crop"]),
        "source_region": resolve_region(shipment["source_region"]),
        "destination_region": resolve_region(shipment["destination_region"]),
        **{key: shipment[key] for key in (
            "crop", "status", "quantity_kg", "price_per_kg", "distance_km", "truck_type", "trucks",
            "transport_cost", "notes", "expired")},
        **{key: shipment[key].isoformat() if shipment[key] else None for key in (
            "created_at", "accepted_at", "sent_at", "delivered_at", "cancelled_at")},
        "cancelled_by_me": who == broker_id if who else None,
        "actions": _allowed(shipment, broker_id),
        "can_rate": bool(shipment["status"] == "delivered" and shipment["receiver_id"] and not mine),
        "my_rating": {"stars": mine["stars"], "comment": mine["comment"]} if mine else None,
    }


async def mine(broker: dict) -> dict:
    broker_id = str(broker["_id"])
    shipments = await shipment_store.of_brokers([broker_id])
    return {"shipments": [view(item, broker_id) for item in shipments],
            "reliability": reliability_service.score_of(broker_id, shipments)}


async def stock(broker: dict) -> list[dict]:
    """What farmers sold to this broker and has not been sent yet."""
    broker_id = str(broker["_id"])
    listings = await listing_store.with_interest_from(broker_id)
    return [
        {
            "listing_id": item["_id"], "crop": item["crop_name"], "crop_label": crop_label(item["crop_name"]),
            "region": resolve_region(item["location"]), "remaining_kg": remaining_kg(item),
            "price_per_kg": item["agreed_price_per_kg"], "farmer_name": item["farmer_name"],
        }
        for item in listings
        if accepted_by(item, broker_id) and remaining_kg(item) > 0 and resolve_region(item["location"])
    ]


# ── Steps ─────────────────────────────────────────────────────────────────────

async def _receiver(receiver_id: str, sender_id: str, region: str) -> dict:
    if receiver_id == sender_id:
        raise ShipmentError("You cannot be the receiving broker of your own shipment.")
    receiver = await user_store.find_by_id(receiver_id)
    if not receiver or receiver["role"] != "broker" or resolve_region(receiver.get("location")) != region:
        raise ShipmentError(f"This broker is not registered in {region}.")
    return receiver


async def create(data: ShipmentInput, broker: dict) -> dict:
    broker_id = str(broker["_id"])
    listing = await listing_store.get(data.listing_id)
    if not listing or not accepted_by(listing, broker_id):
        raise ShipmentError("You can only send a crop that a farmer has sold to you.", 404)
    left = remaining_kg(listing)
    if data.quantity_kg > left:
        raise ShipmentError(f"Only {left:,.0f} kg of this listing is left to send.")
    source, destination = find_region(listing["location"]), find_region(data.destination_region)
    if source == destination:
        raise ShipmentError("The crop is already in this region.")
    distance = get_distance_between(source, destination)
    if distance > MAX_DISTANCE_KM:
        raise ShipmentError(f"{destination} is {distance:,.0f} km away. The limit is {MAX_DISTANCE_KM} km.")
    receiver = await _receiver(data.receiver_id, broker_id, destination) if data.receiver_id else {}
    transport = calculate_transport_cost(distance * ROAD_FACTOR, data.quantity_kg, data.truck_type)

    # First the stock, so the same crop can never be sent twice
    await _change_stock(listing, data.quantity_kg)
    shipment = {
        "sender_id": broker_id, "sender_name": broker["full_name"], "sender_phone": broker.get("phone"),
        "receiver_id": str(receiver["_id"]) if receiver else None,
        "receiver_name": receiver.get("full_name"), "receiver_phone": receiver.get("phone"),
        "listing_id": listing["_id"], "crop": listing["crop_name"],
        "source_region": source.lower(), "destination_region": destination.lower(),
        "quantity_kg": data.quantity_kg, "price_per_kg": data.price_per_kg, "notes": data.notes,
        "distance_km": distance, "truck_type": data.truck_type, "trucks": transport["trucks"],
        "transport_cost": transport["total_cost"],
        "status": "pending", "ratings": [], "cancelled_by": None, "expired": False,
        "created_at": utc_now(), "accepted_at": None, "sent_at": None, "delivered_at": None, "cancelled_at": None,
    }
    try:
        shipment["_id"] = await shipment_store.insert(shipment)
    except Exception:
        await _return_stock(shipment)
        raise
    if receiver:
        await _tell(shipment["receiver_id"], "A broker wants to send you a crop",
                    f"{broker['full_name']} offers {_name(shipment)}. Please accept or refuse.")
    return view(shipment, broker_id)


async def act(shipment_id: str, action: ShipmentAction, broker: dict) -> dict:
    broker_id = str(broker["_id"])
    shipment = await _of(shipment_id, broker_id)
    if action.value not in _allowed(shipment, broker_id):
        raise ShipmentError(_why_not(shipment, action), 409)
    answered = bool(shipment["accepted_at"])
    if action == ShipmentAction.accept:
        shipment["accepted_at"] = utc_now()
        title, message = "Shipment accepted", "agreed to receive"
    elif action == ShipmentAction.send:
        shipment.update(status="in_transit", sent_at=utc_now())
        title, message = "Shipment on its way", "has sent"
    elif action == ShipmentAction.deliver:
        shipment.update(status="delivered", delivered_at=utc_now())
        title, message = "Shipment delivered", "confirmed the arrival of"
    else:
        shipment.update(status="cancelled", cancelled_at=utc_now(), cancelled_by=broker_id)
        refused = broker_id == shipment["receiver_id"] and not answered
        title, message = ("Shipment refused", "does not want") if refused else ("Shipment cancelled", "cancelled")
    await _save(shipment)
    if action == ShipmentAction.cancel:
        await _return_stock(shipment)
    other = shipment["receiver_id"] if broker_id == shipment["sender_id"] else shipment["sender_id"]
    if other:
        await _tell(other, title, f"{broker['full_name']} {message} {_name(shipment)}.",
                    "warning" if action == ShipmentAction.cancel else "info")
    return view(shipment, broker_id)


async def rate(shipment_id: str, data: RatingInput, broker: dict) -> dict:
    """One rating per person and shipment. It is always about the other broker."""
    broker_id = str(broker["_id"])
    shipment = await _of(shipment_id, broker_id)
    if not shipment["receiver_id"]:
        raise ShipmentError("This shipment has no other broker to rate.", 409)
    if shipment["status"] != "delivered":
        raise ShipmentError("You can rate the other broker after the delivery.", 409)
    if _rating_by(shipment, broker_id):
        raise ShipmentError("You have already rated this shipment.", 409)
    shipment["ratings"].append(
        {"rater_id": broker_id, "stars": data.stars, "comment": data.comment, "rated_at": utc_now()})
    await _save(shipment)
    other = shipment["receiver_id"] if broker_id == shipment["sender_id"] else shipment["sender_id"]
    await _tell(other, "You received a rating", f"{broker['full_name']} gave you {data.stars} of 5 stars for {_name(shipment)}.")
    return view(shipment, broker_id)


async def cancel_unsent() -> None:
    """Cancels shipments that never left, so the crop becomes free again. Runs every hour."""
    for shipment in await shipment_store.pending_before(utc_now() - datetime.timedelta(days=EXPIRY_DAYS)):
        unanswered = shipment["receiver_id"] and not shipment["accepted_at"]
        shipment.update(status="cancelled", cancelled_at=utc_now(), expired=True,
                        cancelled_by=shipment["receiver_id"] if unanswered else shipment["sender_id"])
        if not await shipment_store.save(shipment):
            continue  # someone has just changed it
        await _return_stock(shipment)
        for person in filter(None, (shipment["sender_id"], shipment["receiver_id"])):
            await _tell(person, "Shipment cancelled",
                        f"{_name(shipment)} did not leave within {EXPIRY_DAYS} days.", "warning")


# ── Shared steps ──────────────────────────────────────────────────────────────

def _why_not(shipment: dict, action: ShipmentAction) -> str:
    if action == ShipmentAction.send and shipment["status"] == "pending":
        return "The receiving broker has to accept first."
    if action == ShipmentAction.deliver and shipment["status"] == "in_transit":
        return "The receiving broker confirms the arrival."
    status = shipment["status"].replace("_", " ")
    return f"This cannot be done now. The shipment is {status}."


def _name(shipment: dict) -> str:
    """For example "900 kg of Onion from Pune to Mumbai"."""
    return (f"{shipment['quantity_kg']:,.0f} kg of {crop_label(shipment['crop'])} from "
            f"{resolve_region(shipment['source_region'])} to {resolve_region(shipment['destination_region'])}")


async def _tell(user_id: str, title: str, message: str, severity: str = "info") -> None:
    await notification_service.send(notification_service.one_user(user_id), "shipment", title, message,
                                    "/shipments", severity)


async def _of(shipment_id: str, broker_id: str) -> dict:
    """Only for the two brokers. Someone else's shipment looks the same as a missing one."""
    shipment = await shipment_store.get(shipment_id)
    if not shipment or broker_id not in (shipment["sender_id"], shipment["receiver_id"]):
        raise ShipmentError(NOT_FOUND, 404)
    return shipment


async def _save(shipment: dict) -> None:
    if not await shipment_store.save(shipment):
        raise ShipmentError(CHANGED, 409)


async def _change_stock(listing: dict, kilograms: float) -> None:
    listing["shipped_kg"] = max(0, round((listing.get("shipped_kg") or 0) + kilograms, 2))
    listing["updated_at"] = utc_now()
    if not await listing_store.save(listing):
        raise ShipmentError(CHANGED, 409)


async def _return_stock(shipment: dict) -> None:
    """Tries again if the farmer changes the listing at the same moment."""
    for _ in range(5):
        listing = await listing_store.get(shipment["listing_id"])
        if not listing:
            return
        try:
            return await _change_stock(listing, -shipment["quantity_kg"])
        except ShipmentError:
            continue
    raise ShipmentError("The shipment is cancelled, but its quantity could not be returned to the listing.", 503)
