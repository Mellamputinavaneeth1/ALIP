"""
Slows down password guessing and the mass creation of accounts.

- Logins: after 5 failures for one email from one address, further tries are
  refused for up to 15 minutes.
- Registrations: at most 20 an hour from one address. Many phones can share an
  address, so the limit is not lower.

Counts are kept in memory, so they reset when the server restarts and are not
shared between several server processes.
"""

import math
import time

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60
MAX_REGISTRATIONS = 20
REGISTRATION_SECONDS = 60 * 60
MAX_TRACKED = 10_000


class Limiter:
    def __init__(self, most: int, seconds: int):
        self.most = most
        self.seconds = seconds
        self._attempts: dict = {}

    def _recent(self, key, now: float) -> list[float]:
        return [t for t in self._attempts.get(key, []) if now - t < self.seconds]

    def seconds_until_allowed(self, key) -> int:
        """0 if it may be tried now, otherwise how long to wait."""
        now = time.monotonic()
        recent = self._recent(key, now)
        if len(recent) < self.most:
            return 0
        return math.ceil(self.seconds - (now - recent[0]))

    def record_attempt(self, key) -> None:
        """Call before the slow work, so parallel tries also count."""
        now = time.monotonic()
        if len(self._attempts) >= MAX_TRACKED:
            for old_key in [k for k in self._attempts if not self._recent(k, now)]:
                del self._attempts[old_key]
        self._attempts[key] = self._recent(key, now) + [now]

    def clear(self, key) -> None:
        """Call after a successful login."""
        self._attempts.pop(key, None)

    def reset(self) -> None:
        self._attempts.clear()


logins = Limiter(MAX_FAILURES, WINDOW_SECONDS)
registrations = Limiter(MAX_REGISTRATIONS, REGISTRATION_SECONDS)


def reset() -> None:
    logins.reset()
    registrations.reset()
