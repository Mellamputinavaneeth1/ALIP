"""
ALIP's former market ranking, with seven weighted factors.

The app no longer uses it: in the price test it earned less than the rule "most
money left after all costs" (docs/PRICE_TEST_RESULTS.md). It stays here so that
the price test and the factor study can be repeated. Until 31 December 2026 this
code was in services/market_ranking_service.py.
"""

from data.regions import REGIONS
from services import reliability_service
from services.demand_ml_service import daily_need
from services.net_return_service import cheapest_truck
from services.region_service import get_distance_between
from services.shipment_service import MAX_DISTANCE_KM, calculate_transport_cost

WEIGHTS = {  # from the document
    "demand_gap": 0.20, "reliability": 0.20, "price_advantage": 0.15, "transport": 0.15,
    "storage": 0.10, "weather": 0.10, "saturation": 0.10,
}
MAX_SATURATION = 1.2                 # from the document
FAR_COST_PER_100KG = 500             # a transport cost with the score 0
NEUTRAL_STORAGE = 50
TOP_N = 5                            # the app showed five regions


def _clamp(value: float) -> int:
    return round(max(0, min(100, value)))


def demand_gap_score(gap_kg: float, quantity_kg: float) -> int:
    return 0 if gap_kg <= 0 else _clamp(gap_kg / quantity_kg * 100)


def price_score(price: float, home_price: float) -> int:
    return _clamp(50 + 100 * (price / home_price - 1))


def transport_score(cost_per_100kg: float) -> int:
    return _clamp(100 - cost_per_100kg / FAR_COST_PER_100KG * 100)


def total_score(scores: dict[str, float]) -> int:
    return round(sum(scores[name] * weight for name, weight in WEIGHTS.items()))


def rank(home: str, crop: str, home_price: float, prices: dict[str, float], load_kg: float, truck: str,
         weather: int = 100) -> list[dict]:
    """The order on an empty platform: no listings, brokers or weather. Prices in Rs per kg."""
    threshold = daily_need(home, crop)["threshold_kg"]
    wanted = max(0, min(load_kg, load_kg - threshold)) or load_kg
    ranked = []
    for region, price in prices.items():
        distance, need = get_distance_between(home, region), daily_need(region, crop)["threshold_kg"]
        room = MAX_SATURATION * need
        cost = calculate_transport_cost(distance, min(wanted, room), truck)
        scores = {
            "demand_gap": demand_gap_score(need, wanted), "price_advantage": price_score(price, home_price),
            "transport": transport_score(cost["cost_per_100kg"]), "saturation": 100,
            "reliability": reliability_service.NEUTRAL, "storage": NEUTRAL_STORAGE, "weather": weather,
        }
        ranked.append({"region": region, "score": total_score(scores), "scores": scores, "distance_km": distance,
                       "room_kg": round(room, 2), "price": price, "wanted_kg": wanted})
    return sorted(ranked, key=lambda place: (-place["score"], place["distance_km"]))


def plan(home: str, crop: str, home_price: float, prices: dict[str, float], load_kg: float) -> list[tuple[str, float]]:
    """[(region, kg)]: fills the first place that earns something by the former formula, then the next one."""
    truck, result, left = cheapest_truck(load_kg), [], None
    for place in rank(home, crop, home_price, prices, load_kg, truck)[:TOP_N]:
        left = place["wanted_kg"] if left is None else left
        kilograms = round(min(left, place["room_kg"]), 2)
        if kilograms < 1:
            continue
        transport = calculate_transport_cost(place["distance_km"], kilograms, truck)["total_cost"]
        if round(kilograms * (place["price"] - home_price) - transport) <= 0:
            continue
        result.append((place["region"], kilograms))
        left -= kilograms
    return result


def places_near(home: str) -> list[str]:
    return [region for region in REGIONS if region != home and get_distance_between(home, region) <= MAX_DISTANCE_KM]
