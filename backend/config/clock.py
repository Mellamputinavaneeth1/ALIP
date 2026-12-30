"""Time in ALIP: saved in UTC, shown and counted per day in Indian time."""

import datetime

INDIA = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def india_today() -> datetime.date:
    return utc_now().astimezone(INDIA).date()


def as_utc(value: datetime.datetime | None) -> datetime.datetime | None:
    """MongoDB returns UTC times without a time zone. This adds it."""
    if value and value.tzinfo is None:
        return value.replace(tzinfo=datetime.timezone.utc)
    return value
