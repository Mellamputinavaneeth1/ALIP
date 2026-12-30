"""Refuses requests that are too large, and adds safe headers to every reply."""

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders

JSON_LIMIT = 100 * 1024            # far more than any form in the app needs
PHOTO_LIMIT = 10 * 1024 * 1024
PHOTO_PATH = "/disease/predict"

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",   # replies contain personal details
}


class RequestGuard:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        is_photo = scope["path"] == PHOTO_PATH
        limit = PHOTO_LIMIT if is_photo else JSON_LIMIT
        message = "The photo is too large. The limit is 10 MB." if is_photo else "The request is too large."
        received = 0

        async def counted_receive():
            # The stated size can be missing or wrong, so the real size is counted too
            nonlocal received
            part = await receive()
            received += len(part.get("body", b""))
            if received > limit:
                raise HTTPException(status_code=413, detail=message)
            return part

        async def send_with_headers(part):
            if part["type"] == "http.response.start":
                MutableHeaders(scope=part).update(HEADERS)
            await send(part)

        stated = dict(scope["headers"]).get(b"content-length", b"0")
        if stated.isdigit() and int(stated) > limit:
            reply = JSONResponse({"detail": message}, status_code=413)
            return await reply(scope, receive, send_with_headers)
        await self.app(scope, counted_receive, send_with_headers)
