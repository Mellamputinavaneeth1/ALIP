"""
Turns weather values into a farm score and advice. No network and no AI here,
so every result can be explained. The limits are in config/weather_limits.py.
"""

import datetime
import math
from dataclasses import dataclass

from config import weather_limits as limits

ACTIVITIES = {
    "spraying": "Spraying", "irrigation": "Irrigation", "fertilizer": "Fertilizer",
    "harvesting": "Harvesting", "field_work": "Field work",
}
SLOT = datetime.timedelta(hours=3)
DAY = datetime.timedelta(hours=24)


@dataclass(frozen=True)
class Conditions:
    """Weather for one moment or period, with the rain expected after it (mm)."""
    temp_low: float
    temp_high: float
    humidity: float
    wind: float            # km/h
    rain: float            # during the moment or period itself
    rain_soon: float       # in the 3 hours after it
    rain_today: float
    rain_24h: float
    rain_tomorrow: float
    rain_two_days: float   # tomorrow and the day after


# ── Farm score ────────────────────────────────────────────────────────────────

def scale(value: float, zero_low: float, full_low: float, full_high: float, zero_high: float) -> int:
    """100 inside the full range, falling in a straight line to 0 at both ends."""
    if full_low <= value <= full_high:
        return 100
    if value < full_low:
        share = (value - zero_low) / (full_low - zero_low)
    else:
        share = (zero_high - value) / (zero_high - full_high)
    return round(100 * max(0.0, share))


def environmental_risk_score(temp: float, humidity: float, wind: float, rain_today: float) -> int:
    def lost(value, steps, below=False):
        return next((points for limit, points in steps if (value < limit if below else value > limit)), 0)

    return max(0, 100 - (
        lost(temp, limits.HEAT_RISK) + lost(temp, limits.COLD_RISK, below=True)
        + lost(humidity, limits.HUMIDITY_RISK) + lost(wind, limits.WIND_RISK)
        + lost(rain_today, limits.RAIN_RISK)
    ))


def solar_radiation(latitude: float, day: datetime.date) -> float:
    """Radiation above the atmosphere in MJ per m2 and day (FAO-56, equation 21)."""
    angle = 2 * math.pi * day.timetuple().tm_yday / 365
    lat = math.radians(latitude)
    distance = 1 + 0.033 * math.cos(angle)
    declination = 0.409 * math.sin(angle - 1.39)
    sunset = math.acos(max(-1.0, min(1.0, -math.tan(lat) * math.tan(declination))))
    return 24 * 60 / math.pi * 0.0820 * distance * (
        sunset * math.sin(lat) * math.sin(declination)
        + math.cos(lat) * math.cos(declination) * math.sin(sunset)
    )


def evapotranspiration(temp_min: float, temp_max: float, latitude: float, day: datetime.date) -> float:
    """Water lost from a grass field in mm per day (Hargreaves, FAO-56 equation 52)."""
    mean = (temp_min + temp_max) / 2
    radiation_mm = 0.408 * solar_radiation(latitude, day)
    return max(0.0, 0.0023 * (mean + 17.8) * math.sqrt(max(0.0, temp_max - temp_min)) * radiation_mm)


def field_conditions(temp_min, temp_max, rain_24h, latitude, day) -> dict:
    """No soil sensor or past rain is available, so this only estimates whether
    the next 24 hours add water to the soil or take it away."""
    et0 = evapotranspiration(temp_min, temp_max, latitude, day)
    balance = rain_24h - et0
    if balance > limits.SURPLUS_RANGE[2]:
        trend, detail = "wetter", "More rain than the field can lose. Check drainage."
    elif balance < 0:
        trend, detail = "drier", "The soil is likely to lose water. Check whether your crop needs irrigation."
    else:
        trend, detail = "steady", "Rain and evaporation are about equal."
    return {
        "score": min(scale(balance, *limits.SURPLUS_RANGE), scale(et0, *limits.EVAPORATION_RANGE)),
        "evapotranspiration_mm": round(et0, 1),
        "rain_24h_mm": round(rain_24h, 1),
        "water_balance_mm": round(balance, 1),
        "soil_moisture_trend": trend,
        "detail": detail,
        "is_estimate": True,
    }


def farm_score(temp, humidity, wind, rain_today, field: dict) -> tuple[int, dict]:
    parts = {
        "temperature": (scale(temp, *limits.TEMPERATURE_RANGE), f"{temp:.1f} °C"),
        "humidity": (scale(humidity, *limits.HUMIDITY_RANGE), f"{humidity:.0f}%"),
        "wind": (scale(wind, *limits.WIND_RANGE), f"{wind:.1f} km/h"),
        "rainfall": (scale(rain_today, *limits.RAIN_RANGE), f"{rain_today:.1f} mm today"),
        "environmental_risk": (environmental_risk_score(temp, humidity, wind, rain_today), "Heat, cold, damp, wind and rain"),
        "field_conditions": (field["score"], f"Estimated evaporation {field['evapotranspiration_mm']} mm a day"),
    }
    total = round(sum(limits.SCORE_WEIGHTS[name] * score for name, (score, _) in parts.items()))
    breakdown = {
        name: {"score": score, "status": score_status(score), "detail": detail}
        for name, (score, detail) in parts.items()
    }
    return total, breakdown


def score_status(score: float) -> str:
    return "good" if score >= limits.GOOD_SCORE else "warning" if score >= limits.FAIR_SCORE else "critical"


# ── Activities ────────────────────────────────────────────────────────────────

def _result(status: str, explanation: str) -> dict:
    return {"status": status, "explanation": explanation}


def spraying(c: Conditions) -> dict:
    if c.rain > 0:
        return _result("unsafe", "Rain would wash the spray off.")
    if c.rain_soon > 0:
        return _result("unsafe", "Rain is expected within 3 hours and would wash the spray off.")
    if c.wind > limits.SPRAY_WIND_UNSAFE:
        return _result("unsafe", f"Wind of {c.wind:.0f} km/h would carry the spray away.")
    if c.humidity > limits.SPRAY_HUMIDITY_UNSAFE:
        return _result("unsafe", f"Humidity of {c.humidity:.0f}% is too high for the spray to dry.")
    if c.wind >= limits.SPRAY_WIND_WARNING:
        return _result("warning", f"Wind of {c.wind:.0f} km/h can cause drift.")
    if c.humidity >= limits.SPRAY_HUMIDITY_WARNING:
        return _result("warning", f"Humidity of {c.humidity:.0f}% slows drying.")
    return _result("safe", "No rain, light wind and moderate humidity.")


def irrigation(c: Conditions) -> dict:
    if c.rain_today > limits.IRRIGATION_RAIN_UNSAFE:
        return _result("unsafe", f"{c.rain_today:.1f} mm of rain today. More water could flood the roots.")
    if c.rain_tomorrow > 0:
        return _result("warning", f"{c.rain_tomorrow:.1f} mm of rain is expected tomorrow. Consider waiting.")
    return _result("safe", "No rain is expected tomorrow. Irrigate if your crop needs water.")


def fertilizer(c: Conditions) -> dict:
    if c.rain > 0 or c.rain_24h > 0:
        return _result("unsafe", "Rain within 24 hours could wash the fertilizer away.")
    if c.humidity > limits.FERTILIZER_HUMIDITY_WARNING:
        return _result("warning", f"Humidity of {c.humidity:.0f}% can make fertilizer stick to leaves.")
    return _result("safe", "No rain is expected within 24 hours.")


def harvesting(c: Conditions) -> dict:
    if c.rain_today > 0:
        return _result("unsafe", "Rain today makes the harvest wet and raises the risk of mould.")
    if c.humidity > limits.HARVEST_HUMIDITY_UNSAFE:
        return _result("unsafe", f"Humidity of {c.humidity:.0f}% raises the risk of mould.")
    if c.rain_two_days > 0:
        return _result("warning", "Rain is expected within two days. Plan drying and storage.")
    return _result("safe", "No rain is expected for two days.")


def field_work(c: Conditions) -> dict:
    if c.temp_high > limits.FIELD_WORK_TOO_HOT:
        return _result("unsafe", f"{c.temp_high:.0f} °C is dangerous for outdoor work.")
    if c.temp_low < limits.FIELD_WORK_TOO_COLD:
        return _result("unsafe", f"{c.temp_low:.0f} °C is too cold for outdoor work.")
    if c.rain_today > limits.HEAVY_RAIN:
        return _result("unsafe", f"Heavy rain today ({c.rain_today:.1f} mm).")
    if c.rain_today > limits.MODERATE_RAIN:
        return _result("warning", f"Moderate rain today ({c.rain_today:.1f} mm). The soil may be soft.")
    return _result("safe", "Temperature and rain are suitable.")


def evaluate(c: Conditions) -> dict:
    checks = (spraying, irrigation, fertilizer, harvesting, field_work)
    return {name: {"label": label, **check(c)} for (name, label), check in zip(ACTIVITIES.items(), checks)}


# ── Forecast ──────────────────────────────────────────────────────────────────

def rain_between(slots: list[dict], start: datetime.datetime, end: datetime.datetime) -> float:
    return sum(slot["rainfall"] for slot in slots if slot["start"] < end and slot["end"] > start)


def rain_on(slots: list[dict], first: datetime.date, days: int = 1) -> float:
    last = first + datetime.timedelta(days=days - 1)
    return sum(slot["rainfall"] for slot in slots if first <= slot["date"] <= last)


def conditions_for(slots: list[dict], period: list[dict]) -> Conditions:
    start, date = period[0]["start"], period[0]["date"]
    tomorrow = date + datetime.timedelta(days=1)
    temps = [slot["temp"] for slot in period]
    return Conditions(
        temp_low=min(temps), temp_high=max(temps),
        humidity=max(slot["humidity"] for slot in period),
        wind=max(slot["wind_speed"] for slot in period),
        rain=sum(slot["rainfall"] for slot in period),
        rain_soon=rain_between(slots, period[-1]["end"], period[-1]["end"] + SLOT),
        rain_today=rain_on(slots, date),
        rain_24h=rain_between(slots, start, start + DAY),
        rain_tomorrow=rain_on(slots, tomorrow),
        rain_two_days=rain_on(slots, tomorrow, 2),
    )


def best_spray_window(slots: list[dict], now: datetime.datetime) -> dict:
    """First 3-hour daytime period in the next 48 hours that is safe for spraying."""
    for slot in slots:
        in_time = now <= slot["start"] < now + 2 * DAY
        daytime = slot["start"].hour >= 5 and slot["end"].hour <= 18 and slot["end"].date() == slot["start"].date()
        if in_time and daytime and spraying(conditions_for(slots, [slot]))["status"] == "safe":
            return {"available": True, "start": slot["start"].isoformat(), "end": slot["end"].isoformat(),
                    "reason": "No rain, light wind and moderate humidity in the forecast."}
    return {"available": False, "start": None, "end": None,
            "reason": "No safe daytime period in the next 48 hours."}


def best_harvest_window(days: list[dict]) -> dict:
    """First run of two or more dry days."""
    run: list[dict] = []
    for day in [*days, None]:
        if day and day["rainfall"] == 0 and day["humidity"] <= limits.HARVEST_HUMIDITY_UNSAFE:
            run.append(day)
            continue
        if len(run) >= 2:
            return {"available": True, "start_date": run[0]["date"], "dry_days": len(run),
                    "reason": f"{len(run)} dry days in a row."}
        run = []
    return {"available": False, "start_date": None, "dry_days": 0,
            "reason": "No two dry days in a row in the forecast."}


def _period_name(slot: dict) -> str | None:
    hour = slot["middle"].hour
    return "morning" if 6 <= hour < 12 else "afternoon" if 12 <= hour < 18 else "evening" if hour >= 18 else None


def calendar(slots: list[dict], days: list[dict]) -> list[dict]:
    """Advice for each morning, afternoon and evening."""
    forecast_end = slots[-1]["end"] if slots else None
    plan = []
    for day in days:
        date = datetime.date.fromisoformat(day["date"])
        midnight = datetime.datetime.combine(date, datetime.time(), forecast_end.tzinfo)
        schedule, unsafe = {}, 0
        for name in ("morning", "afternoon", "evening"):
            period = [slot for slot in slots if slot["date"] == date and _period_name(slot) == name]
            if not period:
                continue  # already over today
            # Advice that depends on later rain is left out where the forecast ends.
            needs_until = {
                "fertilizer": period[0]["start"] + DAY, "irrigation": midnight + 2 * DAY, "harvesting": midnight + 3 * DAY,
            }
            groups = {"safe": [], "warning": [], "unsafe": []}
            for activity, result in evaluate(conditions_for(slots, period)).items():
                known = needs_until.get(activity, forecast_end) <= forecast_end
                if result["status"] == "unsafe" or known:
                    groups[result["status"]].append(result["label"])
            unsafe = max(unsafe, len(groups["unsafe"]))
            schedule[name] = {"recommended": groups["safe"], "caution": groups["warning"], "avoid": groups["unsafe"]}
        rating = "optimal" if unsafe == 0 else "moderate" if unsafe <= 2 else "poor"
        plan.append({**day, "schedule": schedule, "day_rating": rating})
    return plan


# ── Alerts and insights ───────────────────────────────────────────────────────

def alerts(temp: float, humidity: float, wind: float, rain_today: float) -> list[dict]:
    found = []

    def add(kind, title, message, action):
        found.append({"type": kind, "title": title, "message": message, "action": action})

    if temp > limits.HEAT_ALERT:
        add("danger", "Extreme heat", f"{temp:.1f} °C. Crops and workers can suffer heat stress.",
            "Avoid work at midday and check whether the soil is dry.")
    if temp < limits.FIELD_WORK_TOO_COLD:
        add("danger", "Risk of frost", f"{temp:.1f} °C. Young plants can be damaged.", "Cover seedlings.")
    if rain_today > limits.HEAVY_RAIN:
        add("danger", "Heavy rain", f"{rain_today:.1f} mm today. Low fields can flood.",
            "Check drainage and postpone field work.")
    if wind > limits.SPRAY_WIND_UNSAFE:
        add("warning", "Strong wind", f"{wind:.0f} km/h.", "Do not spray until the wind drops.")
    if humidity > limits.HUMIDITY_ALERT:
        add("warning", "Very high humidity", f"{humidity:.0f}%. Fungal diseases spread more easily.",
            "Check leaves for spots.")
    return found


def insights(temp, humidity, wind, field: dict, days: list[dict], harvest: dict) -> list[str]:
    """Short sentences that connect the weather to the farm."""
    found = []
    if humidity > limits.SPRAY_HUMIDITY_WARNING:
        found.append(f"Humidity is {humidity:.0f}%. Leaves stay wet longer, which helps fungal diseases. Check lower leaves for spots.")
    elif humidity < 30:
        found.append(f"Humidity is only {humidity:.0f}%. Plants lose water faster, so watch for wilting.")

    rain = sum(day["rainfall"] for day in days[:3])
    if rain > 15:
        found.append(f"About {rain:.0f} mm of rain is expected in the next 3 days. Clear drainage channels.")
    elif rain == 0:
        found.append(f"No rain is expected in the next 3 days. A grass field would lose about {field['evapotranspiration_mm']} mm of water a day.")

    if wind > limits.SPRAY_WIND_UNSAFE:
        found.append(f"Wind is {wind:.0f} km/h, so spray would drift to other fields.")
    if days and days[0]["temp_min"] < 10:
        found.append(f"The temperature may fall to {days[0]['temp_min']:.0f} °C. Protect young plants.")
    if harvest["available"]:
        found.append(f"The forecast has {harvest['dry_days']} dry days in a row, which helps with harvesting and drying.")
    return found
