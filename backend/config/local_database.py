"""
Stand-in for MongoDB when STORAGE_MODE=local.

Every operation fails at once with a normal PyMongo connection error. Users and
listings then use their existing JSON file fallback without waiting for a
network timeout. Features with no fallback return a 503 response.
"""

from pymongo.errors import ConnectionFailure

MESSAGE = "This feature needs MongoDB. The app is running with STORAGE_MODE=local."


async def _unavailable(*args, **kwargs):
    raise ConnectionFailure(MESSAGE)


class _LocalCursor:
    def _same(self, *args, **kwargs):
        return self

    sort = limit = skip = _same
    to_list = staticmethod(_unavailable)

    def __aiter__(self):
        return self

    async def __anext__(self):
        raise ConnectionFailure(MESSAGE)


class _LocalCollection:
    def find(self, *args, **kwargs):
        return _LocalCursor()

    aggregate = find

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return _unavailable


class LocalDatabase:
    command = staticmethod(_unavailable)

    def __getitem__(self, name):
        return _LocalCollection()
