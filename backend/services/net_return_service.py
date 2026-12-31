"""
The money left after a sale, with all costs. One formula for the app and the price test.

    weight that arrives x price x (1 - commission and fee) - truck - extra handling

The values and their sources are in docs/PRICE_TEST_PLAN.md. Several are
assumptions, so a user must be able to change them.
"""

import math
from dataclasses import dataclass

from data.crops import DEFAULT_TIER, PERISHABILITY_TIERS, TRANSPORT_RATES
from services.shipment_service import ROAD_FACTOR, calculate_transport_cost


@dataclass(frozen=True)
class Costs:
    commission: float = 0.07            # commission and market fee, part of the sale
    truck_factor: float = 1.0           # 2 means that the empty return trip is paid too
    handling_per_100kg: float = 30.0    # only for a load that is sent
    market_loss: float = 0.0196         # onion, NABCONS 2020-22
    road_loss_per_day: float = 0.01
    waiting_loss_per_day: float = 0.01
    road_factor: float = ROAD_FACTOR
    km_per_day: float = 400.0


# Lost weight for crops that spoil quickly, slower, or hardly. (at the market, for each day on the road)
# At the market: tomato 3.25% and onion 1.96% (NABCONS), used for their groups. The rest are assumptions.
LOSSES = {1: (0.0325, 0.02), 2: (0.0196, 0.01), 3: (0.005, 0.002)}


def costs_for(crop: str, commission: float | None = None, handling_per_100kg: float | None = None) -> Costs:
    """The usual costs of this crop, with the values that the user knows better."""
    market, road = LOSSES[PERISHABILITY_TIERS.get(crop, DEFAULT_TIER)]
    own = {"commission": commission, "handling_per_100kg": handling_per_100kg}
    return Costs(market_loss=market, road_loss_per_day=road, **{name: value for name, value in own.items() if value is not None})


def cheapest_truck(quantity_kg: float) -> str:
    return min(TRANSPORT_RATES, key=lambda kind: calculate_transport_cost(1, quantity_kg, kind)["total_cost"])


def travel_days(distance_km: float, costs: Costs = Costs()) -> int:
    return max(1, math.ceil(distance_km * costs.road_factor / costs.km_per_day))


def truck_per_100kg(distance_km: float, quantity_kg: float, costs: Costs = Costs(), truck: str | None = None) -> float:
    """`distance_km` is the straight line. Without a truck type, the cheapest one is used."""
    trip = calculate_transport_cost(distance_km * costs.road_factor, quantity_kg, truck or cheapest_truck(quantity_kg))
    return trip["total_cost"] / quantity_kg * 100 * costs.truck_factor


def net_at_home(price, waited_days=0, costs: Costs = Costs()):
    """Price and result in Rs per 100 kg. Works for numbers and numpy arrays."""
    return price * (1 - costs.waiting_loss_per_day * waited_days) * (1 - costs.market_loss) * (1 - costs.commission)


def net_if_sent(price, distance_km: float, quantity_kg: float, waited_days=0, costs: Costs = Costs()):
    """Price and result in Rs per 100 kg that left home."""
    arrives = 1 - costs.road_loss_per_day * travel_days(distance_km, costs)
    return (arrives * net_at_home(price, waited_days, costs)
            - truck_per_100kg(distance_km, quantity_kg, costs) - costs.handling_per_100kg)


def account(price_per_kg: float, quantity_kg: float, distance_km: float = 0, truck: str | None = None,
            costs: Costs = Costs()) -> dict:
    """The same formula as a list of amounts in rupees for the whole load. Without a distance: a sale at home."""
    sale = price_per_kg * quantity_kg
    on_the_road = costs.road_loss_per_day * travel_days(distance_km, costs) if distance_km else 0
    arrives = (1 - on_the_road) * (1 - costs.market_loss)
    parts = {
        "sale": sale, "lost_weight": sale * (1 - arrives), "commission": sale * arrives * costs.commission,
        "truck": truck_per_100kg(distance_km, quantity_kg, costs, truck) * quantity_kg / 100 if distance_km else 0,
        "handling": costs.handling_per_100kg * quantity_kg / 100 if distance_km else 0,
    }
    left = sale - sum(value for name, value in parts.items() if name != "sale")
    return {**{name: round(value) for name, value in parts.items()}, "money_left": round(left)}
