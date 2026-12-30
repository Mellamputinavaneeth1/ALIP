"""
Ranks the regions a broker could send a crop to, with seven weighted factors.

Every factor uses the destination's own data. Where that is missing, a neutral
score is used and the reason says so.
"""

import datetime

from config.clock import india_today, utc_now
from data.crops import BASE_PRICES, DEFAULT_TIER, PERISHABILITY_TIERS
from data.market_info import is_harvest_time, state_price
from data.regions import REGIONS, resolve_region
from services import listing_store, reliability_service, shipment_store, supply_history_service, user_store
from services.demand_ml_service import daily_need
from services.listing_store import Filters
from services.price_trajectory_service import compute_price_trajectory
from services.region_service import get_distance_between
from services.seasonal_context_service import get_seasonal_context
from services.shipment_service import MAX_DISTANCE_KM, calculate_transport_cost
from services.urgency_service import compute_urgency
from services.weather_risk_service import assess_routes

WEIGHTS = {  # from the document
    "demand_gap": 0.20, "reliability": 0.20, "price_advantage": 0.15, "transport": 0.15,
    "storage": 0.10, "weather": 0.10, "saturation": 0.10,
}
MAX_SATURATION = 1.2                 # from the document
SATURATION_LEVELS = ((0.4, "LOW"), (0.8, "MEDIUM"), (MAX_SATURATION, "HIGH"))

# Project choices
FAR_COST_PER_100KG = 500             # a transport cost with the score 0
LISTINGS_FOR_A_PRICE = 3             # so one odd listing cannot set the price of a region
WEATHER_CHECKS = 10                  # places checked before the final order, to stay within the free limit
ACTIVE_DAYS = 14                     # an older shipment that nobody closed no longer counts
WAIT_DAYS = 3                        # "waiting" means selling at home after this many days
NEUTRAL_STORAGE = 50


def _clamp(value: float) -> int:
    return round(max(0, min(100, value)))


def _kg(value: float) -> str:
    return f"{value:,.0f} kg"


# ── The seven factors. Each returns (score, reason) ───────────────────────────

def demand_gap_score(gap_kg: float, quantity_kg: float) -> tuple[int, str]:
    if gap_kg <= 0:
        return 0, "The daily need is already covered."
    return _clamp(gap_kg / quantity_kg * 100), f"{_kg(gap_kg)} a day is still needed, and you want to send {_kg(quantity_kg)}."


def price_score(destination: dict, source: dict) -> tuple[int, str]:
    difference = destination["price_per_kg"] / source["price_per_kg"] - 1
    word = "higher" if difference >= 0 else "lower"
    return _clamp(50 + 100 * difference), (
        f"₹{destination['price_per_kg']:,.2f} per kg, {abs(difference):.0%} {word} than at home ({destination['source']}).")


def transport_score(cost: dict, distance_km: float) -> tuple[int, str]:
    trucks = "1 truck" if cost["trucks"] == 1 else f"{cost['trucks']} trucks"
    return _clamp(100 - cost["cost_per_100kg"] / FAR_COST_PER_100KG * 100), (
        f"₹{cost['cost_per_100kg']:,.0f} per 100 kg for {distance_km:,.0f} km with {trucks}.")


def saturation_score(present_kg: float, need_kg: float) -> tuple[int, str]:
    return _clamp(100 - present_kg / need_kg * 100), (
        f"{_kg(present_kg)} is on offer or on its way, against a need of {_kg(need_kg)} a day.")


def storage_score(broker: dict, crop: str, quantity_kg: float) -> tuple[int, str]:
    """Crops that spoil quickly need cold storage, the middle group dry storage or a yard."""
    storage = broker.get("storage_capacity") or {}
    cold, dry, yard = (storage.get(f"{name}_kg") or 0 for name in ("cold_storage", "dry_storage", "open_yard"))
    if not cold + dry + yard:
        return NEUTRAL_STORAGE, "This broker has not entered any storage, so the neutral score is used."
    tier = PERISHABILITY_TIERS.get(crop, DEFAULT_TIER)
    kind, space = {1: ("cold storage", cold), 2: ("dry storage or yard", dry + yard),
                   3: ("storage", cold + dry + yard)}[tier]
    return _clamp(space / quantity_kg * 100), f"{_kg(space)} of {kind} for {_kg(quantity_kg)}."


def reliability_reason(result: dict) -> str:
    if not result["finished"]:
        return "New on ALIP, so the neutral score is used."
    return f"{result['delivered']} of {result['finished']} shipments completed."


def total_score(scores: dict[str, float]) -> int:
    return round(sum(scores[name] * weight for name, weight in WEIGHTS.items()))


def exclusion(distance_km: float, saturation: float, weather_level: str | None, crop: str) -> str | None:
    """The three rules from the document that remove a place completely."""
    if distance_km > MAX_DISTANCE_KM:
        return f"{distance_km:,.0f} km away, more than {MAX_DISTANCE_KM} km"
    if saturation >= MAX_SATURATION:
        return f"The market is full: {saturation:.1f} times its daily need is there or on its way"
    if weather_level == "CRITICAL" and PERISHABILITY_TIERS.get(crop) == 1:
        return "Critical weather for a crop that spoils quickly"
    return None


# ── Money ─────────────────────────────────────────────────────────────────────

def money(quantity_kg: float, source_price: float, price: float, transport: float, bought_at: float | None) -> dict:
    profit = quantity_kg * (price - source_price) - transport
    return {
        "revenue": round(quantity_kg * price), "revenue_at_home": round(quantity_kg * source_price),
        "transport": round(transport), "profit": round(profit),
        "roi": round(profit / transport, 2) if transport else None,
        "profit_after_purchase": round(quantity_kg * (price - bought_at) - transport) if bought_at else None,
    }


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
            "value": reliability * WEIGHTS["reliability"] + storage * WEIGHTS["storage"],
        })
    rated.sort(key=lambda broker: (-broker.pop("value"), broker["name"]))
    return rated


# ── Ranking ───────────────────────────────────────────────────────────────────

def _stars(score: int) -> int:
    return 5 if score >= 80 else 4 if score >= 65 else 3 if score >= 50 else 2 if score >= 35 else 1


def _allocate(destinations: list[dict], wanted_kg: float, source_price: float, truck_type: str,
              bought_at: float | None, price_later: float) -> dict:
    """Fills the best profitable destination first, then the next one."""
    left, plan = wanted_kg, []
    for place in destinations:
        kilograms = round(min(left, place["room_kg"]), 2)
        if kilograms < 1:
            continue
        transport = calculate_transport_cost(place["distance_km"], kilograms, truck_type)["total_cost"]
        result = money(kilograms, source_price, place["price"]["price_per_kg"], transport, bought_at)
        if result["profit"] <= 0:
            continue
        plan.append({"region": place["region"], "quantity_kg": kilograms, **result})
        left -= kilograms
    sent = sum(row["quantity_kg"] for row in plan)
    profit = sum(row["profit"] for row in plan)
    return {
        "wanted_kg": round(wanted_kg, 2), "send_kg": round(sent, 2), "not_placed_kg": round(wanted_kg - sent, 2),
        "plan": plan, "profit": profit,
        "gain_over_waiting": round(profit + sent * (source_price - price_later)) if plan else 0,
        "wait_days": WAIT_DAYS,
    }


async def rank_destinations(source_region: str, crop_name: str, quantity_kg: float, broker_id: str,
                            truck_type: str = "medium", bought_at: float | None = None, top_n: int = 5) -> dict:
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
    excess = max(0, min(quantity_kg, state["supply_kg"] - state["threshold_kg"]))
    wanted = excess or quantity_kg       # without an excess, all of it is compared
    source_price = region_price(source, crop, offers, today)
    trajectory = compute_price_trajectory(crop, source_price["price_per_kg"], state["oversupply_ratio"])

    candidates, excluded = [], []
    for region, info in REGIONS.items():
        if region == source:
            continue
        distance = get_distance_between(source, region)
        place_need = daily_need(region, crop)["threshold_kg"]
        listed = offers.get(region.lower(), {}).get("quantity_kg", 0)
        coming = incoming.get(region.lower(), 0)
        present = listed + coming
        reason = exclusion(distance, present / place_need, None, crop)
        if reason:
            excluded.append({"region": region, "state": info["state"], "distance_km": distance, "reason": reason,
                             "too_far": distance > MAX_DISTANCE_KM})
            continue

        room = MAX_SATURATION * place_need - present
        send = min(wanted, room)
        price = region_price(region, crop, offers, today)
        cost = calculate_transport_cost(distance, send, truck_type)
        receivers = _best_brokers(brokers.get(region, []), crop, send)
        if receivers:
            best = receivers[0]
            reliability = best["reliability"], f"{best['name']}: {best['reliability_reason']}"
            storage = best["storage"], f"{best['name']}: {best['storage_reason']}"
        else:
            nobody = "No broker is registered here, so the neutral score is used."
            reliability, storage = (reliability_service.NEUTRAL, nobody), (NEUTRAL_STORAGE, nobody)
        candidates.append({
            "region": region, "state": info["state"], "distance_km": distance,
            "need_kg": place_need, "listed_kg": listed, "incoming_kg": coming, "room_kg": round(room, 2),
            "has_listings": region.lower() in offers,
            "quantity_kg": round(send, 2), "price": price, "transport": cost, "brokers": receivers,
            "saturation": next(name for limit, name in SATURATION_LEVELS if present / place_need < limit),
            "money": money(send, source_price["price_per_kg"], price["price_per_kg"], cost["total_cost"], bought_at),
            "factors": {
                "demand_gap": demand_gap_score(place_need - present, wanted),
                "reliability": reliability,
                "price_advantage": price_score(price, source_price),
                "transport": transport_score(cost, distance),
                "storage": storage,
                "saturation": saturation_score(present, place_need),
            },
        })

    # The weather is one tenth of the score, so only the best places are checked
    candidates.sort(key=lambda place: -sum(score * WEIGHTS[name] for name, (score, _) in place["factors"].items()))
    checked = candidates[:max(WEATHER_CHECKS, top_n)]
    weather = await assess_routes(REGIONS[source], {place["region"]: REGIONS[place["region"]] for place in checked}, crop)
    destinations = []
    for place in checked:
        risk = weather[place["region"]]
        reason = exclusion(place["distance_km"], 0, risk["level"], crop)
        if reason:
            excluded.append({**{key: place[key] for key in ("region", "state", "distance_km")},
                             "reason": f"{reason}. {risk['reason']}", "too_far": False})
            continue
        factors = {**place.pop("factors"), "weather": (risk["score"], risk["reason"])}
        score = total_score({name: value for name, (value, _) in factors.items()})
        destinations.append({
            **place, "score": score, "stars": _stars(score), "weather": risk,
            "factors": [{"name": name, "weight": WEIGHTS[name], "score": factors[name][0], "reason": factors[name][1]}
                        for name in WEIGHTS],
        })
    destinations.sort(key=lambda place: (-place["score"], place["distance_km"]))
    destinations = destinations[:top_n]

    urgency = compute_urgency(state["oversupply_ratio"], state["z"]["z_score"], state["trend"], crop, state["days_over"])
    plan = _allocate(destinations, wanted, source_price["price_per_kg"], truck_type, bought_at,
                     trajectory["day_prices"][WAIT_DAYS])
    excluded.sort(key=lambda place: place["distance_km"])
    return {
        "success": True, "region": source, "crop": crop, "crop_label": need["crop_label"],
        "truck_type": truck_type, "source": state, "source_price": source_price,
        "excess_kg": round(excess, 2), "message": _message(state, need["crop_label"].lower(), source, destinations, plan),
        "urgency": urgency, "price_trajectory": trajectory,
        "seasonal_context": get_seasonal_context(
            crop, state["trend"], state["oversupplied"],
            harvest_here=is_harvest_time(crop, REGIONS[source]["state"], today.month)),
        "destinations": destinations, "excluded": excluded, "allocation": plan,
    }


def _message(state: dict, crop: str, source: str, destinations: list[dict], plan: dict) -> str:
    if state["oversupplied"]:
        start = (f"{source} has {state['oversupply_ratio']} times the {crop} that ALIP buyers there are "
                 f"expected to need in a day.")
    else:
        start = f"There is no oversupply of {crop} in {source}, so you do not have to move it."
    if not destinations:
        return f"{start} No other region is suitable right now."
    if not plan["plan"]:
        return f"{start} After transport, none of the regions below pays more than selling at home today."
    first = plan["plan"][0]
    text = (f"{start} Best profitable choice: send {_kg(first['quantity_kg'])} to {first['region']}, "
            f"for about ₹{first['profit']:,.0f} more than selling at home today.")
    richest = max(destinations, key=lambda place: place["money"]["profit"])
    if richest["region"] != first["region"] and richest["money"]["profit"] > first["profit"]:
        text += (f" {richest['region']} could earn more, about ₹{richest['money']['profit']:,.0f}, "
                 "but has a lower total score.")
    return text
