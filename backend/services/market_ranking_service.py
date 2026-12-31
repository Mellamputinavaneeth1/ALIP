"""
Ranks the regions a broker could send a crop to, by the money left after all costs.

This rule earned more than the former seven-factor ranking in a test on past
onion prices (docs/PRICE_TEST_RESULTS.md). Need, brokers, storage and weather are
shown for each place, but do not change the order.
"""

import datetime

from config.clock import india_today, utc_now
from data.crops import BASE_PRICES, DEFAULT_TIER, PERISHABILITY_TIERS
from data.market_info import is_harvest_time, state_price
from data.regions import REGIONS, resolve_region
from services import listing_store, reliability_service, shipment_store, supply_history_service, user_store
from services.demand_ml_service import daily_need
from services.listing_store import Filters
from services.net_return_service import Costs, account, costs_for, travel_days
from services.price_trajectory_service import compute_price_trajectory
from services.region_service import get_distance_between
from services.seasonal_context_service import get_seasonal_context
from services.shipment_service import MAX_DISTANCE_KM, ROAD_FACTOR, calculate_transport_cost
from services.urgency_service import compute_urgency
from services.weather_risk_service import assess_routes

MAX_SATURATION = 1.2                 # from the document: above this, a market counts as full
SATURATION_LEVELS = ((0.4, "LOW"), (0.8, "MEDIUM"), (float("inf"), "HIGH"))

# Project choices
LISTINGS_FOR_A_PRICE = 3             # so one odd listing cannot set the price of a region
WEATHER_CHECKS = 10                  # places checked before the final order, to stay within the free limit
ACTIVE_DAYS = 14                     # an older shipment that nobody closed no longer counts
NEUTRAL_STORAGE = 50                 # only for the order of the brokers in one region


def _clamp(value: float) -> int:
    return round(max(0, min(100, value)))


def _kg(value: float) -> str:
    return f"{value:,.0f} kg"


# ── What is worth knowing about a place ───────────────────────────────────────

def market_reason(present_kg: float, need_kg: float) -> str:
    return f"By our estimate, ALIP buyers need {_kg(need_kg)} a day there. {_kg(present_kg)} is on offer or on its way."


def load_warning(quantity_kg: float, present_kg: float, need_kg: float) -> str | None:
    """A large load can lower the price. The formula does not count this."""
    share = (quantity_kg + present_kg) / need_kg
    if share < MAX_SATURATION:
        return None
    return (f"With this load, the place has {share:,.1f} times what ALIP buyers there need in a day, by our estimate. "
            "The price could fall, so agree on it before you send the truck.")


def storage_score(broker: dict, crop: str, quantity_kg: float) -> tuple[int, str]:
    """Crops that spoil quickly need cold storage, the middle group dry storage or a yard."""
    storage = broker.get("storage_capacity") or {}
    cold, dry, yard = (storage.get(f"{name}_kg") or 0 for name in ("cold_storage", "dry_storage", "open_yard"))
    if not cold + dry + yard:
        return NEUTRAL_STORAGE, "This broker has not entered any storage."
    tier = PERISHABILITY_TIERS.get(crop, DEFAULT_TIER)
    kind, space = {1: ("cold storage", cold), 2: ("dry storage or yard", dry + yard),
                   3: ("storage", cold + dry + yard)}[tier]
    return _clamp(space / quantity_kg * 100), f"{_kg(space)} of {kind} for {_kg(quantity_kg)}."


def reliability_reason(result: dict) -> str:
    if not result["finished"]:
        return "New on ALIP, no finished shipments yet."
    return f"{result['delivered']} of {result['finished']} shipments completed."


def exclusion(distance_km: float, weather_level: str | None, crop: str) -> str | None:
    """The rules from the document that remove a place completely."""
    if distance_km > MAX_DISTANCE_KM:
        return f"{distance_km:,.0f} km away, more than {MAX_DISTANCE_KM} km"
    if weather_level == "CRITICAL" and PERISHABILITY_TIERS.get(crop) == 1:
        return "Critical weather for a crop that spoils quickly"
    return None


# ── Money ─────────────────────────────────────────────────────────────────────

def money(quantity_kg: float, home: dict, price: float, distance_km: float, truck_type: str, costs: Costs,
          bought_at: float | None) -> dict:
    """All amounts of the sale in rupees. `home` is the account of selling at home."""
    result = account(price, quantity_kg, distance_km, truck_type, costs)
    gain = result["money_left"] - home["money_left"]
    return {**result, "gain": gain, "roi": round(gain / result["truck"], 2) if result["truck"] else None,
            "profit_after_purchase": _after_purchase(result, quantity_kg, bought_at)}


def _after_purchase(result: dict, quantity_kg: float, bought_at: float | None) -> int | None:
    return round(result["money_left"] - quantity_kg * bought_at) if bought_at else None


def region_price(region: str, crop: str, offers: dict[str, dict], today: datetime.date) -> dict:
    """ALIP listings if there are enough, then the state price, then a general estimate."""
    offer = offers.get(region.lower())
    if offer and offer["listings"] >= LISTINGS_FOR_A_PRICE:
        return {"price_per_kg": offer["average_price"], "source": f"average of {offer['listings']} ALIP listings"}
    usual = state_price(crop, REGIONS[region]["state"], today)
    if usual:
        date = datetime.date.fromisoformat(usual["date"])
        return {"price_per_kg": usual["price_per_kg"], "source": f"{usual['state']} price of {date.day} {date:%B %Y}"}
    return {"price_per_kg": BASE_PRICES[crop], "source": "general estimate, no local price"}


# ── The source region ─────────────────────────────────────────────────────────

def _trend(past: list[float]) -> str:
    """The last three recorded days against the three before them."""
    if len(past) < 6 or not sum(past[-6:-3]):
        return "unknown"
    change = sum(past[-3:]) / sum(past[-6:-3]) - 1
    if abs(change) <= 0.05:
        return "stable"
    word = "increasing" if change > 0 else "decreasing"
    return f"rapidly_{word}" if abs(change) > 0.15 else word


async def _source_state(region: str, crop: str, quantity_kg: float, listed_kg: float) -> dict:
    need = daily_need(region, crop)
    supply, threshold = quantity_kg + listed_kg, need["threshold_kg"]
    today = india_today().isoformat()
    history = await supply_history_service.get_supply_history(region, crop, days=30)
    past = [day["total_supply_kg"] for day in history if day["date"][:10] < today]
    days_over = 0
    for amount in reversed(past):
        if amount <= threshold:
            break
        days_over += 1
    return {
        "quantity_kg": quantity_kg, "other_listings_kg": round(listed_kg, 2), "supply_kg": round(supply, 2),
        "threshold_kg": threshold, "need": need, "oversupply_ratio": round(supply / threshold, 2),
        "oversupplied": supply > threshold, "z": supply_history_service.compute_zscore(past, supply),
        "trend": _trend(past), "days_over": days_over,
    }


# ── Receiving brokers ─────────────────────────────────────────────────────────

async def _brokers_by_region(own_id: str) -> dict[str, list[dict]]:
    brokers = [broker for broker in await user_store.brokers() if str(broker["_id"]) != own_id]
    scores = await reliability_service.scores_of([str(broker["_id"]) for broker in brokers])
    result: dict[str, list[dict]] = {}
    for broker in brokers:
        region = resolve_region(broker["location"])
        if region:
            result.setdefault(region, []).append({**broker, "reliability": scores[str(broker["_id"])]})
    return result


def _best_brokers(brokers: list[dict], crop: str, quantity_kg: float) -> list[dict]:
    rated = []
    for broker in brokers:
        storage, storage_reason = storage_score(broker, crop, quantity_kg)
        reliability = broker["reliability"]["score"]
        rated.append({
            "id": str(broker["_id"]), "name": broker["full_name"], "is_new": broker["reliability"]["is_new"],
            "reliability": reliability, "reliability_reason": reliability_reason(broker["reliability"]),
            "storage": storage, "storage_reason": storage_reason,
            "value": 2 * reliability + storage,  # reliability counts twice, as in the document
        })
    rated.sort(key=lambda broker: (-broker.pop("value"), broker["name"]))
    return rated


# ── Ranking ───────────────────────────────────────────────────────────────────

async def rank_destinations(source_region: str, crop_name: str, quantity_kg: float, broker_id: str,
                            truck_type: str = "medium", bought_at: float | None = None, top_n: int = 5,
                            commission: float | None = None, handling_per_100kg: float | None = None) -> dict:
    """The full analysis. Raises NotSupported for an unknown crop or region."""
    need = daily_need(source_region, crop_name)
    source, crop, today = need["region"], need["crop"], india_today()
    offers = {row["region"]: row for row in await listing_store.totals(Filters(crop=crop))}
    incoming: dict[str, float] = {}
    for shipment in await shipment_store.on_the_way(crop, utc_now() - datetime.timedelta(days=ACTIVE_DAYS)):
        place = shipment["destination_region"]
        incoming[place] = incoming.get(place, 0) + shipment["quantity_kg"]
    brokers = await _brokers_by_region(broker_id)

    state = await _source_state(source, crop, quantity_kg, offers.get(source.lower(), {}).get("quantity_kg", 0))
    source_price = region_price(source, crop, offers, today)
    trajectory = compute_price_trajectory(crop, source_price["price_per_kg"], state["oversupply_ratio"])
    costs = costs_for(crop, commission, handling_per_100kg)
    home = account(source_price["price_per_kg"], quantity_kg, costs=costs)

    candidates, excluded = [], []
    for region, info in REGIONS.items():
        if region == source:
            continue
        distance = get_distance_between(source, region)
        reason = exclusion(distance, None, crop)
        if reason:
            excluded.append({"region": region, "state": info["state"], "distance_km": distance, "reason": reason,
                             "too_far": True})
            continue

        place_need = daily_need(region, crop)["threshold_kg"]
        listed = offers.get(region.lower(), {}).get("quantity_kg", 0)
        coming = incoming.get(region.lower(), 0)
        present = listed + coming
        price = region_price(region, crop, offers, today)
        receivers = _best_brokers(brokers.get(region, []), crop, quantity_kg)
        if receivers:
            best = receivers[0]
            reliability, storage = (f"{best['name']}: {best[name]}" for name in ("reliability_reason", "storage_reason"))
        else:
            reliability = storage = "No broker is registered here."
        candidates.append({
            "region": region, "state": info["state"], "distance_km": distance,
            "road_km": round(distance * ROAD_FACTOR), "travel_days": travel_days(distance, costs),
            "need_kg": place_need, "listed_kg": listed, "incoming_kg": coming,
            "has_listings": region.lower() in offers, "price": price, "brokers": receivers,
            "transport": calculate_transport_cost(distance * ROAD_FACTOR, quantity_kg, truck_type),
            "saturation": next(name for limit, name in SATURATION_LEVELS if present / place_need < limit),
            "warning": load_warning(quantity_kg, present, place_need),
            "money": money(quantity_kg, home, price["price_per_kg"], distance, truck_type, costs, bought_at),
            "facts": {"market": market_reason(present, place_need), "reliability": reliability, "storage": storage},
        })

    # Only the best places are checked for dangerous weather, to stay within the free limit
    candidates.sort(key=lambda place: (-place["money"]["money_left"], place["distance_km"]))
    checked = candidates[:max(WEATHER_CHECKS, top_n)]
    weather = await assess_routes(REGIONS[source], {place["region"]: REGIONS[place["region"]] for place in checked}, crop)
    destinations = []
    for place in checked:
        risk = weather[place["region"]]
        reason = exclusion(place["distance_km"], risk["level"], crop)
        if reason:
            excluded.append({**{key: place[key] for key in ("region", "state", "distance_km")},
                             "reason": f"{reason}. {risk['reason']}", "too_far": False})
            continue
        destinations.append({**place, "weather": risk, "facts": {**place["facts"], "weather": risk["reason"]}})
    destinations = destinations[:top_n]
    suggestion = destinations[0]["region"] if destinations and destinations[0]["money"]["gain"] > 0 else None

    urgency = compute_urgency(state["oversupply_ratio"], state["z"]["z_score"], state["trend"], crop, state["days_over"])
    excluded.sort(key=lambda place: place["distance_km"])
    return {
        "success": True, "region": source, "crop": crop, "crop_label": need["crop_label"], "quantity_kg": quantity_kg,
        "truck_type": truck_type, "source": state, "source_price": source_price,
        "home": {**home, "profit_after_purchase": _after_purchase(home, quantity_kg, bought_at)},
        "costs": {"commission_percent": round(costs.commission * 100, 2), "handling_per_100kg": costs.handling_per_100kg,
                  "market_loss_percent": round(costs.market_loss * 100, 2),
                  "road_loss_percent_per_day": round(costs.road_loss_per_day * 100, 2), "road_factor": costs.road_factor},
        "message": _message(state, need["crop_label"].lower(), source, quantity_kg, destinations, suggestion),
        "urgency": urgency, "price_trajectory": trajectory,
        "seasonal_context": get_seasonal_context(
            crop, state["trend"], state["oversupplied"],
            harvest_here=is_harvest_time(crop, REGIONS[source]["state"], today.month)),
        "destinations": destinations, "excluded": excluded, "suggestion": suggestion,
    }


def _message(state: dict, crop: str, source: str, quantity_kg: float, destinations: list[dict], suggestion: str | None) -> str:
    if state["oversupplied"]:
        start = (f"{source} has {state['oversupply_ratio']} times the {crop} that ALIP buyers there "
                 f"need in a day, by our estimate.")
    else:
        start = f"There is no oversupply of {crop} in {source}, so you do not have to move it."
    if not destinations:
        return f"{start} No other region is suitable right now."
    if not suggestion:
        return f"{start} Our suggestion: sell at home. After all costs, none of the regions below leaves more money."
    return (f"{start} Our suggestion: send {_kg(quantity_kg)} to {suggestion}. After all costs, about "
            f"₹{destinations[0]['money']['gain']:,.0f} more is left than if you sell at home today.")
