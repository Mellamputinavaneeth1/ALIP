"""
Slows down password guessing.

After 5 failed logins for one email from one address, further tries are refused
for up to 15 minutes. Counts are kept in memory, so they reset when the server
restarts and are not shared between several server processes.
"""

import math
import time

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60
MAX_TRACKED = 10_000

_attempts: dict[tuple[str, str], list[float]] = {}


def _recent(key: tuple[str, str], now: float) -> list[float]:
    return [t for t in _attempts.get(key, []) if now - t < WINDOW_SECONDS]


def seconds_until_allowed(key: tuple[str, str]) -> int:
    """0 if a login may be tried now, otherwise how long to wait."""
    now = time.monotonic()
    recent = _recent(key, now)
    if len(recent) < MAX_FAILURES:
        return 0
    return math.ceil(WINDOW_SECONDS - (now - recent[0]))


def record_attempt(key: tuple[str, str]) -> None:
    """Call before checking the password, so parallel guesses also count."""
    now = time.monotonic()
    if len(_attempts) >= MAX_TRACKED:
        for old_key in [k for k in _attempts if not _recent(k, now)]:
            del _attempts[old_key]
    _attempts[key] = _recent(key, now) + [now]


def clear(key: tuple[str, str]) -> None:
    """Call after a successful login."""
    _attempts.pop(key, None)


def reset() -> None:
    _attempts.clear()
