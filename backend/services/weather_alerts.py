"""Warns farmers about dangerous weather expected in the next 24 hours."""

import datetime
import logging

from config import weather_limits as limits
from services import notification_service as notifications
from services import notification_store, user_store, weather_client, weather_rules
from services.weather_client import WeatherError
from services.weather_service import local_zone, read_slots

logger = logging.getLogger("uvicorn.error")

PREFIX = "weather:"


def dangers(slots: list[dict], now: datetime.datetime) -> list[tuple[str, str, str]]:
    """(state, title, message) for each danger. Uses the limits of the weather module."""
    next_day = [slot for slot in slots if now < slot["end"] <= now + weather_rules.DAY + weather_rules.SLOT]
    if not next_day:
        return []
    high, low = max(slot["temp"] for slot in next_day), min(slot["temp"] for slot in next_day)
    rain = weather_rules.rain_between(slots, now, now + weather_rules.DAY)
    found = []
    if high > limits.HEAT_ALERT:
        found.append(("heat", "Extreme heat", f"Up to {high:.0f} °C is expected in the next 24 hours. "
                      "Avoid work at midday and check whether the soil is dry."))
    if low < limits.FIELD_WORK_TOO_COLD:
        found.append(("cold", "Risk of frost", f"The temperature may fall to {low:.0f} °C in the next 24 hours. "
                      "Cover young plants."))
    if rain >= limits.HEAVY_RAIN_WARNING:
        found.append(("rain", "Heavy rain", f"About {rain:.0f} mm of rain is expected in the next 24 hours. "
                      "Check drainage and postpone field work."))
    return found


async def check_all_places() -> None:
    """One check for each place where farmers live."""
    if not weather_client.is_set_up():
        return
    places = {notifications.place_key(place): place for place in await user_store.farmer_locations()}
    for key, place in places.items():
        try:
            await _check(key, place)
        except WeatherError as error:
            # No forecast does not mean that the danger is over, so alerts stay open
            logger.warning("No weather check for one place: %s", type(error).__name__)
    # Places where no farmer lives any more
    for alert in await notification_store.active_keys(PREFIX):
        if alert.removeprefix(PREFIX).rpartition(":")[0] not in places:
            await notifications.close_alert(alert)


async def _check(key: str, place: str) -> None:
    location = await weather_client.locate(place)
    forecast = await weather_client.forecast(location.lat, location.lon)
    now = datetime.datetime.now(local_zone(forecast.data))
    still_open = set()
    for state, title, message in dangers(read_slots(forecast.data), now):
        alert = f"{PREFIX}{key}:{state}"
        still_open.add(alert)
        await notifications.open_alert(
            alert, state, [notifications.farmers_in(place)], "weather",
            f"{title} in {location.label}", message, link="/weather", severity="danger")
    await notifications.close_others(f"{PREFIX}{key}:", still_open)
