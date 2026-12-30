"""Checks that run by themselves while the app is running."""

import asyncio
import logging
from contextlib import asynccontextmanager

from services import listing_service, regional_supply_service, shipment_service, weather_alerts

logger = logging.getLogger("uvicorn.error")

HOUR = 3600
JOBS = (
    (regional_supply_service.record_today, HOUR),
    (listing_service.announce_expired, HOUR),
    (shipment_service.cancel_unsent, HOUR),
    (weather_alerts.check_all_places, 3 * HOUR),
)


async def _repeat(job, seconds: int) -> None:
    while True:
        try:
            await job()
        except Exception as error:  # one failed run must not stop the later ones
            logger.error("%s failed: %s", job.__name__, type(error).__name__)
        await asyncio.sleep(seconds)


@asynccontextmanager
async def running():
    tasks = [asyncio.create_task(_repeat(job, seconds)) for job, seconds in JOBS]
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
