"""
How much each of the seven factors changed the order of the markets in ALIP's
former ranking (ml/seven_factors.py). The app now ranks by money left after costs.

The cases are rankings with the state prices of the app, one for each region and crop below,
with an empty platform: no invented listings, brokers or weather. A factor that
has the same value everywhere cannot change the order. That is a result too: it
shows which factors depend on people using ALIP.

This describes the ranking. It does not show that the ranking is right, because
there are no records of what brokers really earned to compare it with.
"""

import math
import statistics

from scipy.stats import kendalltau

from config.clock import india_today
from ml import seven_factors
from ml.seven_factors import WEIGHTS
from services.market_ranking_service import region_price

CASES = [(region, crop) for region in ("Guntur", "Warangal", "Nashik", "Indore", "Coimbatore")
         for crop in ("tomato", "onion", "rice", "maize")]
QUANTITY_KG = 20_000
NO_WEATHER_SCORE = 50                # what the app used without a forecast
CHANGES = (-0.5, -0.25, 0.25, 0.5)


def collect_cases() -> list[dict]:
    """One {region: {factor: score}} for each case with at least three markets."""
    cases = []
    for region, crop in CASES:
        prices = {name: region_price(name, crop, {}, india_today())["price_per_kg"]
                  for name in [region, *seven_factors.places_near(region)]}
        ranked = seven_factors.rank(region, crop, prices.pop(region), prices, QUANTITY_KG, "large",
                                    weather=NO_WEATHER_SCORE)
        places = {place["region"]: place["scores"] for place in ranked}
        if len(places) >= 3:
            cases.append({"region": region, "crop": crop, "places": places})
    return cases


def _totals(places: dict, weights: dict) -> list[float]:
    return [round(sum(scores[name] * weight for name, weight in weights.items()) / sum(weights.values()), 6)
            for scores in places.values()]


def _compare(cases: list[dict], weights: dict) -> dict:
    """Average agreement with the full ranking, and how often another market comes first."""
    agreement, changed = [], 0
    for case in cases:
        full, other = _totals(case["places"], WEIGHTS), _totals(case["places"], weights)
        tau = kendalltau(full, other).statistic
        agreement.append(0.0 if math.isnan(tau) else float(tau))  # undefined if every market is now equal
        changed += full.index(max(full)) != other.index(max(other))
    return {"kendall_tau": round(statistics.mean(agreement), 3), "best_market_changed": f"{changed} of {len(cases)}"}


def study(cases: list[dict]) -> dict:
    varies = {name: any(len({scores[name] for scores in case["places"].values()}) > 1 for case in cases)
              for name in WEIGHTS}
    return {
        "what_this_measures": "How far the order changes without a factor. 1 means the same order. "
                              "It does not show that the order is right.",
        "platform": "Empty: no listings, brokers or live weather, so nothing in the cases is invented.",
        "cases": len(cases), "markets_compared": sum(len(case["places"]) for case in cases),
        "same_everywhere": [name for name, value in varies.items() if not value],
        "without_factor": {
            name: _compare(cases, {other: weight for other, weight in WEIGHTS.items() if other != name})
            for name in WEIGHTS},
        "changed_weight": {
            name: {f"{change:+.0%}": _compare(cases, {**WEIGHTS, name: WEIGHTS[name] * (1 + change)})
                   for change in CHANGES}
            for name in WEIGHTS},
    }


def run_study() -> dict:
    return study(collect_cases())
