"""
Alerts about unusual supply, for brokers and for farmers in the region.

A region is compared with its own past. The fixed limits of the basic check
are not used here: they are smaller than one normal harvest of a small farm.
"""

from data import market_info
from data.regions import REGIONS, resolve_region
from services import notification_service as notifications

PREFIX = "supply:"
# A smaller change is not worth a message (project choice)
SMALLEST_CHANGE_KG = 1000


def key_of(region: str, crop: str) -> str:
    return f"{PREFIX}{region}:{crop}"


async def check(region: str, crop: str, quantity: float, comparison: dict, month: int) -> None:
    """`comparison` comes from regional_supply_service.supply_level()."""
    level, usual = comparison["level"], comparison["usual_kg"]
    if level not in ("lower", "higher") or abs(quantity - usual) < SMALLEST_CHANGE_KG:
        await notifications.close_alert(key_of(region, crop))
        return

    name = resolve_region(region) or region.title()
    label = market_info.crop_label(crop)
    message = (f"{quantity:,.0f} kg of {label} is on offer in {name} on ALIP. "
               f"The usual amount in the last weeks was {usual:,.0f} kg.")
    harvest = market_info.is_harvest_time(crop, REGIONS.get(name, {}).get("state"), month)
    if level == "higher" and harvest is True:
        message += " It is harvest time here, so more supply is normal."
    if level == "lower" and harvest is False:
        message += " It is outside harvest time here, so less supply is normal."

    await notifications.open_alert(
        key_of(region, crop), level, [notifications.ALL_BROKERS, notifications.farmers_in(name)], "supply",
        f"{label}: {'more' if level == 'higher' else 'less'} than usual in {name}", message,
        link=f"/supply?region={name}",
    )
