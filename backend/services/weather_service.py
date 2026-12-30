"""
Weather advice for farmers (Module 4).

    weather_client    gets the data, with a timeout, retry and cache
    weather_rules     farm score, activities, planning, alerts, insights
    disease_weather   links the weather to crop diseases
    weather_insights  optional simpler wording by Gemini
"""

import asyncio
import datetime
from collections import Counter

from config.weather_limits import GUIDANCE_NOTE
from services import disease_scan_store, disease_weather, weather_client, weather_insights, weather_rules
from services.weather_client import PlaceNotFound, WeatherError

INDIA_OFFSET = 19800  # seconds
KMH = 3.6             # from metres per second
FORECAST_DAYS = 5


def _summary(entry: dict) -> tuple[str, str]:
    first = (entry.get("weather") or [{}])[0]
    return first.get("description", "unknown"), first.get("main", "Unknown")


def read_current(data: dict) -> dict:
    description, group = _summary(data)
    return {
        "temperature": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "wind_speed": round(data["wind"]["speed"] * KMH, 1),
        "rainfall": data.get("rain", {}).get("1h", 0),  # last hour
        "condition": description,
        "condition_group": group,
        "pressure": data["main"]["pressure"],
        "visibility": data.get("visibility", 0) / 1000,
    }


def local_zone(forecast: dict) -> datetime.timezone:
    return datetime.timezone(datetime.timedelta(seconds=forecast.get("city", {}).get("timezone", INDIA_OFFSET)))


def read_slots(data: dict) -> list[dict]:
    """Forecast steps in local time. OpenWeatherMap gives the end of each step in
    UTC, and its rain is the total of the 3 hours before that."""
    zone = local_zone(data)
    slots = []
    for entry in data["list"]:
        end = datetime.datetime.fromtimestamp(entry["dt"], zone)
        middle = end - weather_rules.SLOT / 2
        description, group = _summary(entry)
        slots.append({
            "start": end - weather_rules.SLOT, "middle": middle, "end": end, "date": middle.date(),
            "temp": entry["main"]["temp"],
            "humidity": entry["main"]["humidity"],
            "wind_speed": round(entry["wind"]["speed"] * KMH, 1),
            "rainfall": entry.get("rain", {}).get("3h", 0),
            "condition": description, "condition_group": group,
        })
    return slots


def daily_summary(slots: list[dict]) -> list[dict]:
    days = []
    for date in sorted({slot["date"] for slot in slots})[:FORECAST_DAYS]:
        of_day = [slot for slot in slots if slot["date"] == date]
        # A wet day is described by its wettest period, not by the most common one.
        wettest = max(of_day, key=lambda s: s["rainfall"])
        condition, group = Counter((s["condition"], s["condition_group"]) for s in of_day).most_common(1)[0][0]
        if wettest["rainfall"] > 0:
            condition, group = wettest["condition"], wettest["condition_group"]
        days.append({
            "date": date.isoformat(),
            "temp_max": round(max(s["temp"] for s in of_day), 1),
            "temp_min": round(min(s["temp"] for s in of_day), 1),
            "humidity": round(sum(s["humidity"] for s in of_day) / len(of_day)),
            "rainfall": round(sum(s["rainfall"] for s in of_day), 1),
            "condition": condition, "condition_group": group,
        })
    return days


async def get_weather(location: str) -> dict:
    """Current weather only. Also used by the crop and disease modules."""
    try:
        place = await weather_client.locate(location)
        reading = await weather_client.current(place.lat, place.lon)
    except WeatherError as error:
        return {"success": False, "error": str(error)}
    return {"success": True, "weather": {"location": place.label, **read_current(reading.data)}}


async def _scans_for(user_id: str, place_name: str) -> list[dict]:
    """The farmer's untreated scans for this place, or without a place."""
    scans = await disease_scan_store.find_active(user_id)
    name = place_name.split(",")[0].lower()
    return [s for s in scans if name in s["location"].lower() or s["location"].lower() == "unknown"]


async def get_farm_dashboard(location: str, user_id: str, crops: list[str] | None = None) -> dict:
    """Everything the weather screen shows. Raises WeatherError if there is no data."""
    place = await weather_client.locate(location)
    now_reading, forecast_reading = await asyncio.gather(
        weather_client.current(place.lat, place.lon), weather_client.forecast(place.lat, place.lon)
    )
    current = read_current(now_reading.data)
    all_slots = read_slots(forecast_reading.data)
    now = datetime.datetime.fromtimestamp(now_reading.data["dt"], local_zone(forecast_reading.data))
    slots = [slot for slot in all_slots if slot["end"] > now]
    if not slots:
        raise WeatherError("The weather service sent no forecast. Please try again in a few minutes.")
    days = daily_summary(slots)

    temp, humidity, wind = current["temperature"], current["humidity"], current["wind_speed"]
    today, tomorrow = now.date(), now.date() + datetime.timedelta(days=1)
    rain_today = max(current["rainfall"], weather_rules.rain_on(slots, today))
    rain_24h = max(current["rainfall"], weather_rules.rain_between(slots, now, now + weather_rules.DAY))
    next_day = [slot["temp"] for slot in slots[:8]]
    field = weather_rules.field_conditions(min(next_day), max(next_day), rain_24h, place.lat, today)
    score, breakdown = weather_rules.farm_score(temp, humidity, wind, rain_today, field)

    operations = weather_rules.evaluate(weather_rules.Conditions(
        temp_low=temp, temp_high=temp, humidity=humidity, wind=wind,
        rain=current["rainfall"], rain_soon=slots[0]["rainfall"],
        rain_today=rain_today, rain_24h=rain_24h,
        rain_tomorrow=weather_rules.rain_on(slots, tomorrow),
        rain_two_days=weather_rules.rain_on(slots, tomorrow, 2),
    ))
    spray_window = weather_rules.best_spray_window(slots, now)
    harvest_window = weather_rules.best_harvest_window(days)

    plans = disease_weather.action_plans(await _scans_for(user_id, place.label), temp, humidity, days, spray_window)
    risk = disease_weather.crop_disease_risk(temp, humidity, crops)
    for plan in plans:
        if plan["crop"] in risk:
            risk[plan["crop"]] = {
                "risk": "CONFIRMED", "disease_watch": plan["disease"], "reason": plan["weather_catalyst"],
                "action": plan["spray_action"], "confirmed": True,
            }

    insights, insights_source = await weather_insights.reword(
        weather_rules.insights(temp, humidity, wind, field, days, harvest_window)
    )
    return {
        "success": True,
        "location": place.label,
        "updated_at": min(now_reading.fetched_at, forecast_reading.fetched_at).isoformat(),
        "guidance_note": GUIDANCE_NOTE,
        "current": {**current, "rain_today": round(rain_today, 1)},
        "forecast": days,
        "hourly": [
            {**{k: v for k, v in slot.items() if k not in ("middle", "date")},
             "start": slot["start"].isoformat(), "end": slot["end"].isoformat(),
             "spraying": weather_rules.spraying(weather_rules.conditions_for(slots, [slot]))["status"]}
            for slot in slots
        ],
        "farm_score": score,
        "farm_score_status": weather_rules.score_status(score),
        "farm_score_breakdown": breakdown,
        "field_conditions": field,
        "operations": operations,
        "best_spray_window": spray_window,
        "best_harvest_window": harvest_window,
        "rain_total_mm": round(sum(day["rainfall"] for day in days), 1),
        "weekly_calendar": weather_rules.calendar(slots, days),
        "alerts": weather_rules.alerts(temp, humidity, wind, rain_today),
        "ai_insights": insights,
        "insights_source": insights_source,
        "crop_disease_risk": risk,
        "diagnosed_disease_action_plan": plans,
    }
