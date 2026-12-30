"""Rules for crop listings: who may do what, and what is checked."""

import datetime
import math

from config.clock import india_today, utc_now
from data import market_info
from data.crops import CROPS, PERISHABILITY_TIERS, resolve_crop
from data.regions import REGIONS, resolve_region
from models.market import InterestDecision, InterestInput, ListingAction, ListingInput
from services import listing_store
from services import notification_service as notifications
from services.listing_store import Filters
from services.regional_supply_service import record_pairs


class ListingError(Exception):
    """A clear message for the user, with the HTTP status that fits it."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


NOT_FOUND = "This listing was not found."
CHANGED = "This listing has just been changed. Please reload and try again."


# ── Checks ────────────────────────────────────────────────────────────────────

def find_region(name: str) -> str:
    region = resolve_region(name)
    if not region:
        raise ListingError(f"'{name}' is not a supported region. Please choose one from the list.")
    return region


def find_crop(name: str) -> str:
    crop = resolve_crop(name)
    if not crop:
        raise ListingError(f"'{name}' is not a supported crop. Please choose one from the list.")
    return crop


def _rupees(per_kg: float) -> str:
    return f"₹{per_kg:,.2f} per kg (₹{per_kg * 100:,.0f} per quintal)"


def _quantity_kg(data: ListingInput) -> float:
    if data.unit in market_info.CONTAINERS:
        if not data.kg_per_container:
            raise ListingError(f"Please enter the weight of one {data.unit}. It differs from place to place.")
        if data.kg_per_container > market_info.MAX_CONTAINER_KG:
            raise ListingError(f"One {data.unit} cannot weigh more than {market_info.MAX_CONTAINER_KG} kg.")
        quantity = data.quantity * data.kg_per_container
    else:
        quantity = data.quantity * market_info.UNITS_KG[data.unit]
    low, high = market_info.MIN_LISTING_KG, market_info.MAX_LISTING_KG
    if not low <= quantity <= high:
        raise ListingError(f"The quantity comes to {quantity:,.0f} kg. It must be between {low} and {high:,} kg.")
    return round(quantity, 2)


def _price_per_kg(crop: str, price: float) -> float:
    low, high = (limit / 100 for limit in market_info.PRICE_LIMITS[crop])
    if not low <= price <= high:
        raise ListingError(
            f"{_rupees(price)} looks like a typing error for {market_info.crop_label(crop)}. "
            "Check the price and whether it is per kg or per quintal."
        )
    return round(price, 2)


def price_notes(crop: str, region: str, price: float, today: datetime.date) -> list[str]:
    """Compares an asking price with the state and the support price. It never blocks."""
    notes = []
    state = REGIONS[region]["state"]
    usual = market_info.state_price(crop, state, today)
    if usual and usual["is_recent"]:
        low, high = market_info.USUAL_PRICE_RANGE[crop in market_info.FAST_PRICES]
        ratio = price / usual["price_per_kg"]
        if not low <= ratio <= high:
            word = "lower" if ratio < low else "higher"
            notes.append(f"Your price is much {word} than the usual {state} price of {_rupees(usual['price_per_kg'])}.")
    support = market_info.SUPPORT_PRICE.get(crop)
    if support and price * 100 < support:
        notes.append(f"Your price is below the government support price of ₹{support:,} per quintal.")
    return notes


def _notes(listing: dict, region: str, today: datetime.date) -> list[str]:
    crop = listing["crop_name"]
    notes = price_notes(crop, region, listing["price_per_kg"], today)
    limit, moisture = market_info.MOISTURE_LIMIT.get(crop), listing["moisture_percent"]
    if limit and moisture is not None and moisture > limit:
        notes.append(f"Moisture above {limit}% may lower the price. Drying the crop first can help.")
    if listing["quantity_kg"] > market_info.LARGE_LISTING_KG:
        notes.append(f"{listing['quantity_kg']:,.0f} kg is a large quantity. Please check it.")
    return notes


def _fields(data: ListingInput) -> tuple[dict, list[str]]:
    region, crop = find_region(data.location), find_crop(data.crop_name)
    if crop in market_info.NOT_LISTED:
        raise ListingError(market_info.NOT_LISTED[crop])
    fields = {
        "location": region.lower(),
        "crop_name": crop,
        "quantity_kg": _quantity_kg(data),
        "price_per_kg": _price_per_kg(crop, data.price / (100 if data.price_unit == "quintal" else 1)),
        "entered_quantity": data.quantity,
        "entered_unit": data.unit,
        "kg_per_container": data.kg_per_container if data.unit in market_info.CONTAINERS else None,
        "variety": data.variety,
        "quality": data.quality,
        "moisture_percent": data.moisture_percent if crop in market_info.MOISTURE_LIMIT else None,
        "contact": data.contact,
    }
    return fields, _notes(fields, region, india_today())


def _end_date(crop: str) -> datetime.datetime:
    days = market_info.LISTING_DAYS[PERISHABILITY_TIERS[crop]]
    return utc_now() + datetime.timedelta(days=days)


# ── What each person sees ─────────────────────────────────────────────────────

def _is_expired(listing: dict) -> bool:
    ends = listing.get("expires_at")
    return listing["status"] == "available" and ends is not None and ends <= utc_now()


def _public(listing: dict) -> dict:
    region = resolve_region(listing["location"]) or listing["location"].title()
    crop = listing["crop_name"]
    state = REGIONS.get(region, {}).get("state")
    ends = listing.get("expires_at")
    return {
        "id": listing["_id"],
        "farmer_name": listing.get("farmer_name"),
        "region": region, "state": state,
        "crop": crop, "crop_label": market_info.crop_label(crop),
        "status": "expired" if _is_expired(listing) else listing["status"],
        "created_at": listing["created_at"].isoformat(),
        "expires_at": ends.isoformat() if ends else None,
        "shipped_kg": listing.get("shipped_kg") or 0,
        **{key: listing.get(key) for key in (
            "quantity_kg", "price_per_kg", "entered_quantity", "entered_unit",
            "kg_per_container", "variety", "quality", "moisture_percent",
        )},
    }


def _interest_view(interest: dict) -> dict:
    return {
        "broker_id": interest["broker_id"], "broker_name": interest["broker_name"],
        "status": interest["status"], "message": interest["message"],
        "offer_price_per_kg": interest["offer_price_per_kg"],
        "created_at": interest["created_at"].isoformat(),
    }


def for_owner(listing: dict) -> dict:
    """Broker phone numbers appear only after the farmer accepts."""
    interests = [
        {**_interest_view(i), "broker_phone": i["broker_phone"] if i["status"] == "accepted" else None}
        for i in listing.get("interests", [])
    ]
    return {**_public(listing), "contact": listing.get("contact"), "interests": interests,
            "agreed_price_per_kg": listing.get("agreed_price_per_kg")}


def for_broker(listing: dict, broker_id: str) -> dict:
    """The farmer's phone number appears only to the broker they accepted."""
    mine = _interest_of(listing, broker_id)
    accepted = bool(mine) and mine["status"] == "accepted"
    return {
        **_public(listing),
        "has_owner": bool(listing.get("farmer_id")),
        "my_interest": _interest_view(mine) if mine else None,
        "contact": listing.get("contact") if accepted else None,
        "agreed_price_per_kg": listing.get("agreed_price_per_kg") if accepted else None,
    }


# ── What a broker has bought and can send (Module 7) ─────────────────────────

def accepted_by(listing: dict, broker_id: str) -> bool:
    """Whether the farmer has sold or reserved this listing for the broker."""
    interest = _interest_of(listing, broker_id)
    return listing["status"] in ("reserved", "sold") and bool(interest) and interest["status"] == "accepted"


def remaining_kg(listing: dict) -> float:
    return round(listing["quantity_kg"] - (listing.get("shipped_kg") or 0), 2)


def _check_not_shipped(listing: dict) -> None:
    if listing.get("shipped_kg"):
        raise ListingError("Part of this crop is already in a shipment, so the deal can no longer be cancelled.", 409)


# ── Farmers ───────────────────────────────────────────────────────────────────

async def add(data: ListingInput, farmer: dict) -> dict:
    fields, notes = _fields(data)
    listing = {
        **fields,
        "contact": fields["contact"] or farmer.get("phone"),
        "farmer_id": str(farmer["_id"]), "farmer_name": farmer["full_name"],
        "status": "available", "interests": [],
        "created_at": utc_now(), "updated_at": utc_now(),
        "expires_at": _end_date(fields["crop_name"]),
    }
    listing["_id"] = await listing_store.insert(listing)
    await record_pairs([_pair(listing)])
    return {"listing": for_owner(listing), "notes": notes}


async def edit(listing_id: str, data: ListingInput, farmer: dict) -> dict:
    listing = await _owned(listing_id, farmer)
    if listing["status"] not in ("available", "withdrawn"):
        raise ListingError(f"A {listing['status']} listing cannot be changed.", 409)
    before, waiting = _pair(listing), []
    fields, notes = _fields(data)
    if any(listing.get(key) != fields[key] for key in ("location", "crop_name", "quantity_kg", "price_per_kg")):
        # A broker agreed to the old offer, not to this one
        waiting = _set_pending(listing, "outdated")
    listing.update(fields, contact=fields["contact"] or farmer.get("phone"),
                   farmer_name=farmer["full_name"], expires_at=_end_date(fields["crop_name"]))
    await _save(listing)
    await record_pairs([before, _pair(listing)])
    for broker_id in waiting:
        await _tell_broker(broker_id, "A listing has changed",
                           f"{farmer['full_name']} changed the listing {_name(listing)}. "
                           "Your request was cancelled. You can send a new one.")
    return {"listing": for_owner(listing), "notes": notes}


async def mine(farmer: dict) -> list[dict]:
    return [for_owner(item) for item in await listing_store.of_farmer(str(farmer["_id"]))]


_ACTIONS = {  # action: (allowed from, new status)
    ListingAction.sold: (("available", "reserved"), "sold"),
    ListingAction.withdraw: (("available",), "withdrawn"),
    ListingAction.relist: (("available", "withdrawn"), "available"),
    ListingAction.release: (("reserved",), "available"),
}


async def change_status(listing_id: str, action: ListingAction, farmer: dict) -> dict:
    listing = await _owned(listing_id, farmer)
    allowed, new_status = _ACTIONS[action]
    if listing["status"] not in allowed:
        raise ListingError(f"This cannot be done while the listing is {listing['status']}.", 409)
    waiting, partner = [], None
    if action in (ListingAction.sold, ListingAction.withdraw):
        waiting = _set_pending(listing, "closed")
    if listing["status"] == "reserved":
        partner = next(i["broker_id"] for i in listing["interests"] if i["status"] == "accepted")
    if action == ListingAction.release:
        _check_not_shipped(listing)
        _cancel_deal(listing)
    if new_status == "available":
        if listing["crop_name"] not in market_info.PRICE_LIMITS or not resolve_region(listing["location"]):
            raise ListingError("Please edit this older listing first: choose a crop and region from the lists.")
        listing["expires_at"] = _end_date(listing["crop_name"])
    listing["status"] = new_status
    await _save(listing)
    await record_pairs([_pair(listing)])
    for broker_id in waiting:
        await _tell_broker(broker_id, "A listing has closed", f"{_name(listing)} is no longer for sale.")
    if partner and action == ListingAction.sold:
        await _tell_broker(partner, "Deal completed", f"{farmer['full_name']} marked {_name(listing)} as sold to you.")
    if partner and action == ListingAction.release:
        await _tell_broker(partner, "Deal cancelled", f"{farmer['full_name']} cancelled the deal for {_name(listing)}.",
                           "warning")
    return for_owner(listing)


async def decide(listing_id: str, broker_id: str, decision: InterestDecision, farmer: dict) -> dict:
    listing = await _owned(listing_id, farmer)
    interest = _interest_of(listing, broker_id)
    if not interest or interest["status"] != "pending":
        raise ListingError("This request is no longer waiting for an answer.", 409)
    if decision == InterestDecision.reject:
        interest["status"] = "rejected"
    else:
        if listing["status"] != "available" or _is_expired(listing):
            raise ListingError("Only an open listing can be reserved.", 409)
        interest["status"] = "accepted"
        listing["status"] = "reserved"
        listing["agreed_price_per_kg"] = interest["offer_price_per_kg"] or listing["price_per_kg"]
    await _save(listing)
    await record_pairs([_pair(listing)])
    if decision == InterestDecision.accept:
        await _tell_broker(broker_id, "Your offer was accepted",
                           f"{farmer['full_name']} accepted your offer for {_name(listing)} at "
                           f"{_rupees(listing['agreed_price_per_kg'])}. Open your requests for the contact details.")
    else:
        await _tell_broker(broker_id, "Your offer was not accepted",
                           f"{farmer['full_name']} did not accept your offer for {_name(listing)}.")
    return for_owner(listing)


async def announce_expired() -> None:
    """Tells farmers about listings that ran out in the last two days. Runs every hour."""
    for listing in await listing_store.expired_since(utc_now() - datetime.timedelta(days=2)):
        await notifications.send(
            notifications.one_user(listing["farmer_id"]), "listing", "Your listing has expired",
            f"Brokers no longer see {_name(listing)}. Renew it if you still have the crop.", "/my-listings",
            once=f"expired:{listing['_id']}:{listing['expires_at']:%Y-%m-%dT%H:%M}")


# ── Brokers ───────────────────────────────────────────────────────────────────

async def search(broker: dict, crop: str | None, region: str | None, state: str | None,
                 min_price: float | None, max_price: float | None,
                 sort: str, page: int, page_size: int) -> dict:
    regions = None
    if region:
        regions = [find_region(region).lower()]
    elif state:
        regions = [name.lower() for name, info in REGIONS.items() if info["state"].lower() == state.lower()]
        if not regions:
            raise ListingError(f"'{state}' is not a supported state.")
    filters = Filters(crop=find_crop(crop) if crop else None, regions=regions,
                      min_price=min_price, max_price=max_price)
    groups = await listing_store.totals(filters)
    total = sum(group["listings"] for group in groups)
    pages = max(1, math.ceil(total / page_size))
    page = min(page, pages)
    listings = await listing_store.search(filters, sort, (page - 1) * page_size, page_size)
    return {
        "success": True, "total": total, "page": page, "pages": pages,
        "total_quantity_kg": round(sum(group["quantity_kg"] for group in groups), 2),
        "regions": len({group["region"] for group in groups}),
        "crops": len({group["crop"] for group in groups}),
        "listings": [for_broker(item, str(broker["_id"])) for item in listings],
    }


async def ask(listing_id: str, data: InterestInput, broker: dict) -> dict:
    """A broker asks to buy. The farmer decides."""
    listing = await listing_store.get(listing_id)
    if not listing:
        raise ListingError(NOT_FOUND, 404)
    if listing["status"] != "available" or _is_expired(listing):
        raise ListingError("This listing is no longer open.", 409)
    if not listing.get("farmer_id"):
        raise ListingError("This older listing has no owner in ALIP, so nobody can answer a request.", 409)
    broker_id = str(broker["_id"])
    previous = _interest_of(listing, broker_id)
    if previous and previous["status"] == "pending":
        raise ListingError("You have already sent a request for this listing.", 409)
    if data.offer_price_per_kg:
        _price_per_kg(listing["crop_name"], data.offer_price_per_kg)
    interest = {
        "broker_id": broker_id, "broker_name": broker["full_name"], "broker_phone": broker.get("phone"),
        "offer_price_per_kg": data.offer_price_per_kg, "message": data.message,
        "status": "pending", "created_at": utc_now(),
    }
    listing["interests"] = [i for i in listing.get("interests", []) if i is not previous] + [interest]
    await _save(listing)
    offer = f"offers {_rupees(data.offer_price_per_kg)}" if data.offer_price_per_kg else "accepts your price"
    await _tell_farmer(listing, "A broker wants your crop", f"{broker['full_name']} {offer} for {_name(listing)}.")
    return for_broker(listing, broker_id)


async def withdraw_interest(listing_id: str, broker: dict) -> dict:
    listing = await listing_store.get(listing_id)
    interest = _interest_of(listing, str(broker["_id"])) if listing else None
    if not interest:
        raise ListingError(NOT_FOUND, 404)
    had_deal = interest["status"] == "accepted" and listing["status"] == "reserved"
    if had_deal:
        _check_not_shipped(listing)
        _cancel_deal(listing)
        listing["status"] = "available"
    elif interest["status"] != "pending":
        raise ListingError("This request can no longer be cancelled.", 409)
    interest["status"] = "cancelled"
    await _save(listing)
    await record_pairs([_pair(listing)])
    if had_deal:
        await _tell_farmer(listing, "Deal cancelled",
                           f"{broker['full_name']} cancelled the deal for {_name(listing)}. Your listing is open again.",
                           "warning")
    return for_broker(listing, str(broker["_id"]))


async def requests_of(broker: dict) -> list[dict]:
    broker_id = str(broker["_id"])
    return [for_broker(item, broker_id) for item in await listing_store.with_interest_from(broker_id)]


# ── Help for the form ─────────────────────────────────────────────────────────

def guide(crop_name: str, location: str) -> dict:
    """What is usual for this crop in this place."""
    crop, region = find_crop(crop_name), find_region(location)
    state = REGIONS[region]["state"]
    container = market_info.CONTAINER_KG.get((crop, state))
    limits = market_info.PRICE_LIMITS.get(crop)
    return {
        "success": True, "crop": crop, "crop_label": market_info.crop_label(crop),
        "region": region, "state": state,
        "not_listed": market_info.NOT_LISTED.get(crop),
        "container": {"unit": container[0], "kg": container[1]} if container else None,
        "moisture_limit": market_info.MOISTURE_LIMIT.get(crop),
        "price_limits_per_kg": [limit / 100 for limit in limits] if limits else None,
        "support_price_per_kg": (market_info.SUPPORT_PRICE.get(crop) or 0) / 100 or None,
        "state_price": market_info.state_price(crop, state, india_today()),
        "listing_days": market_info.LISTING_DAYS[PERISHABILITY_TIERS[crop]],
    }


# ── Shared steps ──────────────────────────────────────────────────────────────

def _pair(listing: dict) -> tuple[str, str]:
    return listing["location"], listing["crop_name"]


def _interest_of(listing: dict, broker_id: str) -> dict | None:
    return next((i for i in listing.get("interests", []) if i["broker_id"] == broker_id), None)


def _set_pending(listing: dict, status: str) -> list[str]:
    """Ends the waiting requests. Returns the brokers who sent them."""
    waiting = [i for i in listing.get("interests", []) if i["status"] == "pending"]
    for interest in waiting:
        interest["status"] = status
    return [interest["broker_id"] for interest in waiting]


def _name(listing: dict) -> str:
    """For example "500 kg of Onion in Pune"."""
    place = resolve_region(listing["location"]) or listing["location"].title()
    return f"{listing['quantity_kg']:,.0f} kg of {market_info.crop_label(listing['crop_name'])} in {place}"


async def _tell_farmer(listing: dict, title: str, message: str, severity: str = "info") -> None:
    await notifications.send(notifications.one_user(listing["farmer_id"]), "listing", title, message,
                             "/my-listings", severity)


async def _tell_broker(broker_id: str, title: str, message: str, severity: str = "info") -> None:
    await notifications.send(notifications.one_user(broker_id), "listing", title, message,
                             "/listings?view=requests", severity)


def _cancel_deal(listing: dict) -> None:
    for interest in listing.get("interests", []):
        if interest["status"] == "accepted":
            interest["status"] = "cancelled"
    listing["agreed_price_per_kg"] = None


async def _owned(listing_id: str, farmer: dict) -> dict:
    """The farmer's own listing. Someone else's looks the same as a missing one."""
    listing = await listing_store.get(listing_id)
    if not listing or listing.get("farmer_id") != str(farmer["_id"]):
        raise ListingError(NOT_FOUND, 404)
    return listing


async def _save(listing: dict) -> None:
    listing["updated_at"] = utc_now()
    if not await listing_store.save(listing):
        raise ListingError(CHANGED, 409)
