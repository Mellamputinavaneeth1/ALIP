"""
Notifications. Other modules call this when something happens.

send()          a message about one event, for example an accepted offer
open_alert()    a problem that lasts, for example unusual supply in a region
close_alert()   the problem has ended

A failure here is logged. It never undoes or blocks the event itself.
"""

import datetime
import functools
import logging
import math

from pymongo.errors import PyMongoError

from config.clock import as_utc, utc_now
from data.regions import REGIONS, resolve_region
from services import notification_store
from services.notification_store import Inbox

logger = logging.getLogger("uvicorn.error")

# An alert that returns within this time is opened again without counting as
# new, so a value that moves around a limit does not send many messages.
REOPEN_HOURS = 24  # project choice

ALL_BROKERS = "broker"


def one_user(user_id: str) -> str:
    return f"user:{user_id}"


def farmers_in(place: str) -> str:
    return f"farmer:{place_key(place)}"


def place_key(location: str) -> str:
    """The same key for "Bengaluru", "bangalore" and "Bangalore, Karnataka"."""
    text = " ".join(location.lower().split())
    name, _, state = (part.strip() for part in text.partition(","))
    region = resolve_region(name)
    if region and (not state or REGIONS[region]["state"].lower() == state):
        return region.lower()
    return text


def inbox_of(user: dict) -> Inbox:
    user_id, role = str(user["_id"]), user["role"]
    audiences = [one_user(user_id), role]
    if role == "farmer" and user.get("location"):
        audiences.append(farmers_in(user["location"]))
    joined = user.get("created_at")
    if isinstance(joined, str):  # the local file keeps it as text
        joined = datetime.datetime.fromisoformat(joined)
    return Inbox(user_id, audiences, as_utc(joined))


# ── Sending ───────────────────────────────────────────────────────────────────

def _never_fails(function):
    @functools.wraps(function)
    async def safe(*args, **kwargs):
        try:
            return await function(*args, **kwargs)
        except (PyMongoError, OSError) as error:
            logger.error("Notification not saved: %s", type(error).__name__)
    return safe


def _note(audience, kind, title, message, link, severity) -> dict:
    return {
        "audience": audience, "kind": kind, "title": title, "message": message, "link": link,
        "severity": severity, "key": None, "once": None, "active": False, "read_by": [],
        "created_at": utc_now(), "updated_at": utc_now(), "closed_at": None,
    }


@_never_fails
async def send(audience: str, kind: str, title: str, message: str, link: str | None = None,
               severity: str = "info", once: str | None = None) -> None:
    """With `once`, the same message is never sent a second time."""
    await notification_store.insert({**_note([audience], kind, title, message, link, severity), "once": once})


@_never_fails
async def open_alert(key: str, state: str, audience: list[str], kind: str, title: str, message: str,
                     link: str | None = None, severity: str = "warning") -> None:
    """Opens an alert, or updates the one that is already open.

    `state` says which problem it is. If it changes, for example from low to
    high supply, the old alert ends and a new one starts.
    """
    note = {**_note(audience, kind, title, message, link, severity), "key": key, "state": state, "active": True}
    last = await notification_store.latest(key, state)
    if not last or not last["active"]:
        await notification_store.close(key)  # the opposite problem, if that was open
    if last and (last["active"] or utc_now() - last["closed_at"] < datetime.timedelta(hours=REOPEN_HOURS)):
        await notification_store.update(last["_id"], {
            "title": title, "message": message, "severity": severity,
            "active": True, "closed_at": None, "updated_at": utc_now(),
        })
        return
    await notification_store.insert(note)


@_never_fails
async def close_alert(key: str) -> None:
    await notification_store.close(key)


@_never_fails
async def close_others(prefix: str, still_open: set[str]) -> None:
    """Ends alerts of one kind that the latest check no longer found."""
    for key in await notification_store.active_keys(prefix):
        if key not in still_open:
            await notification_store.close(key)


# ── Reading ───────────────────────────────────────────────────────────────────

def _view(note: dict, inbox: Inbox, role: str) -> dict:
    # The supply screen is for brokers only
    link = None if role == "farmer" and note["kind"] == "supply" else note["link"]
    return {
        "id": note["_id"], "link": link, "is_read": inbox.user_id in note["read_by"],
        "ended": bool(note["key"]) and not note["active"],
        **{key: note[key] for key in ("kind", "severity", "title", "message")},
        "created_at": note["created_at"].isoformat(), "updated_at": note["updated_at"].isoformat(),
    }


async def page_for(user: dict, unread_only: bool, page: int, page_size: int) -> dict:
    inbox = inbox_of(user)
    total, unread = await inbox.count(unread_only), await inbox.count(True)
    pages = max(1, math.ceil(total / page_size))
    page = min(page, pages)
    notes = await inbox.page(unread_only, (page - 1) * page_size, page_size)
    return {
        "success": True, "total": total, "unread": unread, "page": page, "pages": pages,
        "notifications": [_view(note, inbox, user["role"]) for note in notes],
    }


async def unread_for(user: dict) -> dict:
    """Small on purpose: the screen asks for this every 30 seconds."""
    inbox = inbox_of(user)
    newest = await inbox.page(unread=False, skip=0, limit=1)
    return {
        "success": True, "unread": await inbox.count(True),
        "newest": newest[0]["created_at"].isoformat() if newest else None,
    }
