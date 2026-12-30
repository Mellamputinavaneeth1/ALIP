"""
How risky the weather is for a truck, at the source, the midpoint and the destination.

Rain, wind and temperature each give a score from 0 to 100. The worst one counts,
because one flooded place stops the truck even if the rest is dry. The limits are
in config/weather_limits.py.
"""

import asyncio
import datetime

from config.weather_limits import TRANSPORT_HEAT_C, TRANSPORT_RAIN_MM, TRANSPORT_WIND_KMH
from data.crops import DEFAULT_TIER, PERISHABILITY_TIERS
from services import weather_client

DAY = datetime.timedelta(hours=24)
MAX_WAIT_DAYS = {1: 2, 2: 4, 3: 4}   # project choice, by perishability tier. The forecast covers 5 days
UNKNOWN_SCORE = 50
GOOD = ("LOW", "MEDIUM")
WHAT = {"rain": "{:.0f} mm of rain", "wind": "wind of {:.0f} km/h", "heat": "{:.0f} °C"}


async def fetch_forecast(lat: float, lng: float) -> list[dict]:
    """The next 5 days in steps of 3 hours. Empty if the weather is not available."""
    try:
        reading = await weather_client.forecast(lat, lng)
    except weather_client.WeatherError:
        return []
    return [
        {
            "dt": datetime.datetime.fromtimestamp(step["dt"], datetime.timezone.utc),
            "temp": step["main"]["temp"],
            "rain_mm": step.get("rain", {}).get("3h", 0.0),
            "wind_kmh": step["wind"]["speed"] * 3.6,
        }
        for step in reading.data["list"]
    ]


# ── Scores ────────────────────────────────────────────────────────────────────

def _score(value: float, limits: tuple[float, float, float]) -> float:
    """100 at zero, 80 at the first limit, 55 at the second, 25 at the third, then down to 0."""
    points = [(0, 100), (limits[0], 80), (limits[1], 55), (limits[2], 25), (limits[2] * 2, 0)]
    for (low, high_score), (high, low_score) in zip(points, points[1:]):
        if value < high:
            return high_score - (max(value, low) - low) / (high - low) * (high_score - low_score)
    return 0


def _heat_score(temp: float) -> float:
    comfortable, *limits = TRANSPORT_HEAT_C
    return _score(max(0, temp - comfortable), tuple(limit - comfortable for limit in limits))


def level_of(score: float) -> str:
    # A value exactly at a limit already belongs to the worse level
    return "LOW" if score > 80 else "MEDIUM" if score > 55 else "HIGH" if score > 25 else "CRITICAL"


def _day_risks(forecast: list[dict]) -> list[dict]:
    """The worst risk in each 24 hours, starting now."""
    if not forecast:
        return []
    start, days = forecast[0]["dt"], []
    for number in range(5):
        steps = [step for step in forecast if number * DAY <= step["dt"] - start < (number + 1) * DAY]
        if not steps:
            break
        values = {
            "rain": sum(step["rain_mm"] for step in steps),
            "wind": max(step["wind_kmh"] for step in steps),
            "heat": max(step["temp"] for step in steps),
        }
        scores = {
            "rain": _score(values["rain"], TRANSPORT_RAIN_MM),
            "wind": _score(values["wind"], TRANSPORT_WIND_KMH),
            "heat": _heat_score(values["heat"]),
        }
        worst = min(scores, key=scores.get)
        days.append({"score": scores[worst], "cause": WHAT[worst].format(values[worst])})
    return days


# ── A whole route ─────────────────────────────────────────────────────────────

def _unknown() -> dict:
    return {"score": UNKNOWN_SCORE, "level": "UNKNOWN", "send_day": 0, "timing": "Weather not known. Check it before sending.",
            "reason": "There is no weather forecast, so the neutral score of 50 is used."}


def _timing(days: list[dict], tier: int) -> tuple[int, str]:
    if days[0]["level"] in GOOD:
        later = next((day for day in days[1:3] if day["level"] not in GOOD), None)
        return 0, "Send today, the weather gets worse after that." if later else "Good to send today."
    for number, day in enumerate(days[1:MAX_WAIT_DAYS[tier] + 1], start=1):
        if day["level"] in GOOD:
            return number, f"Wait {number} {'day' if number == 1 else 'days'} for better weather."
    if tier == 1:
        return 0, "No good weather soon, and this crop cannot wait. Look for a closer market."
    return 0, "No good weather in the forecast. Protect the load or wait."


def route_risk(places: dict[str, list[dict]], crop: str) -> dict:
    """`places` is {name: forecast} for the source, the midpoint and the destination."""
    by_place = {name: _day_risks(forecast) for name, forecast in places.items()}
    if not all(by_place.values()):
        return _unknown()  # a missing place could be the dangerous one
    tier = PERISHABILITY_TIERS.get(crop, DEFAULT_TIER)
    days = []
    for number in range(min(len(risks) for risks in by_place.values())):
        place = min(by_place, key=lambda name: by_place[name][number]["score"])
        risk = by_place[place][number]
        days.append({**risk, "place": place, "level": level_of(risk["score"])})
    today = days[0]
    # Crops that spoil quickly suffer more from the same weather
    factor = 1.0
    if tier == 1 and today["level"] in ("HIGH", "CRITICAL"):
        factor = 0.5
    elif tier == 2 and today["level"] == "HIGH":
        factor = 0.7
    send_day, timing = _timing(days, tier)
    if today["level"] == "LOW":
        reason = "No risk from rain, wind or heat in the next 24 hours."
    else:
        reason = f"Worst in the next 24 hours: {today['cause']} {today['place']}."
    if factor < 1:
        reason += f" The score is multiplied by {factor}, because this crop spoils easily."
    return {"score": round(today["score"] * factor), "level": today["level"],
            "send_day": send_day, "timing": timing, "reason": reason}


async def assess_routes(source: dict, destinations: dict[str, dict], crop: str) -> dict[str, dict]:
    """The risk for each destination. All places are asked at the same time, each one once."""
    def position(place: dict) -> tuple[float, float]:
        return round(place["lat"], 2), round(place["lng"], 2)

    start = position(source)
    routes = {}
    for name, place in destinations.items():
        end = position(place)
        middle = round((start[0] + end[0]) / 2, 2), round((start[1] + end[1]) / 2, 2)
        routes[name] = {"at the source": start, "halfway": middle, "at the destination": end}
    wanted = list(dict.fromkeys(point for route in routes.values() for point in route.values()))
    forecasts = dict(zip(wanted, await asyncio.gather(*(fetch_forecast(*point) for point in wanted))))
    return {
        name: route_risk({label: forecasts[point] for label, point in route.items()}, crop)
        for name, route in routes.items()
    }
