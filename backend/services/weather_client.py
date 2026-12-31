"""
The only place that talks to OpenWeatherMap. Every module uses it.

Requests use https, stop after a few seconds, are tried twice, and are kept for
a short time so that repeated requests for one place do not use up the quota.
"""

import asyncio
import datetime
import logging
import os
import time
from dataclasses import dataclass

import httpx

from data.regions import REGIONS, STATES, resolve_region

logger = logging.getLogger("uvicorn.error")
# httpx logs full request addresses, which would include the API key.
logging.getLogger("httpx").setLevel(logging.WARNING)

CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/direct"

ATTEMPTS = 2
ATTEMPT_SECONDS = 2.5
WEATHER_CACHE_SECONDS = 10 * 60
PLACE_CACHE_SECONDS = 24 * 60 * 60
MAX_CACHED = 500

# Preparing this takes about 0.2 seconds and blocks the server. The market
# comparison asks for 20 places at once, so it is prepared only once.
_SECURE = httpx.create_ssl_context()

_cache: dict[tuple, tuple[float, "Reading"]] = {}


class WeatherError(Exception):
    """The message is safe to show to the user."""


class PlaceNotFound(WeatherError):
    pass


@dataclass(frozen=True)
class Reading:
    data: dict | list
    fetched_at: datetime.datetime


@dataclass(frozen=True)
class Location:
    label: str
    lat: float
    lon: float


def clear_cache() -> None:
    _cache.clear()


def is_set_up() -> bool:
    return bool(os.getenv("WEATHER_API_KEY", "").strip())


async def _send(url: str, params: dict) -> httpx.Response:
    async with httpx.AsyncClient(timeout=ATTEMPT_SECONDS, verify=_SECURE) as client:
        return await client.get(url, params=params)


async def _get(url: str, params: dict, keep_seconds: int) -> Reading:
    key = (url, *sorted(params.items()))
    cached = _cache.get(key)
    if cached and cached[0] > time.monotonic():
        return cached[1]

    api_key = os.getenv("WEATHER_API_KEY", "").strip()
    if not api_key:
        raise WeatherError("Live weather is not set up on this server.")

    problem = ""
    for _ in range(ATTEMPTS):
        try:
            response = await asyncio.wait_for(
                _send(url, {**params, "appid": api_key}), ATTEMPT_SECONDS
            )
            if response.status_code == 200:
                reading = Reading(response.json(), datetime.datetime.now(datetime.timezone.utc))
                _remember(key, reading, keep_seconds)
                return reading
            problem = f"status {response.status_code}"
            if response.status_code < 500:
                break  # asking again would not help
        except (httpx.HTTPError, TimeoutError, ValueError) as error:
            # The error text can contain the address with the key.
            problem = type(error).__name__

    logger.error("Weather request failed: %s", problem)
    raise WeatherError("The weather service is not responding. Please try again in a few minutes.")


def _remember(key: tuple, reading: Reading, keep_seconds: int) -> None:
    now = time.monotonic()
    if len(_cache) >= MAX_CACHED:
        for old in [k for k, (expires, _) in _cache.items() if expires <= now]:
            del _cache[old]
    while len(_cache) >= MAX_CACHED:
        del _cache[next(iter(_cache))]
    _cache[key] = (now + keep_seconds, reading)


async def locate(text: str) -> Location:
    """Finds a place in India, such as "Guntur" or "Aurangabad, Bihar"."""
    parts = [part.strip() for part in text.split(",")]
    state = next((part.lower() for part in parts[1:] if part.lower() in STATES), None)

    region = resolve_region(text)
    if region and state in (None, REGIONS[region]["state"].lower()):
        details = REGIONS[region]
        return Location(f"{region}, {details['state']}", details["lat"], details["lng"])

    if parts[0]:
        found = await _get(GEOCODING_URL, {"q": f"{parts[0].lower()},IN", "limit": 5}, PLACE_CACHE_SECONDS)
        for place in found.data:
            place_state = place.get("state", "")
            if state in (None, place_state.lower()):
                label = f"{place['name']}, {place_state}" if place_state else place["name"]
                return Location(label, place["lat"], place["lon"])
    raise PlaceNotFound(f"No place called '{text.strip()}' was found in India. Check the spelling or use the nearest city.")


def _position(lat: float, lon: float) -> dict:
    return {"lat": round(lat, 2), "lon": round(lon, 2), "units": "metric"}


async def current(lat: float, lon: float) -> Reading:
    return await _get(CURRENT_URL, _position(lat, lon), WEATHER_CACHE_SECONDS)


async def forecast(lat: float, lon: float) -> Reading:
    """5 days in steps of 3 hours. Times are in UTC."""
    return await _get(FORECAST_URL, _position(lat, lon), WEATHER_CACHE_SECONDS)
