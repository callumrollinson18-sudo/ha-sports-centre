"""Public, content-addressed images only. No arbitrary URLs or filesystem paths."""
import asyncio
import re
import sqlite3

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .badges import PREFIX


class BadgeView(HomeAssistantView):
    url = PREFIX + "{digest}"
    name = "sports_centre:badges"
    requires_auth = False

    def __init__(self, cache):
        self.cache = cache

    async def get(self, request, digest):
        if not re.fullmatch("[a-f0-9]{64}", digest):
            raise web.HTTPNotFound
        try:
            row = await asyncio.to_thread(self.cache.read, digest)
        except sqlite3.Error:
            raise web.HTTPServiceUnavailable from None
        if not row:
            raise web.HTTPNotFound
        mime, body = row
        return web.Response(body=body, content_type=mime, headers={
            "Cache-Control": "public, max-age=2592000, immutable",
            "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'",
            "X-Content-Type-Options": "nosniff",
        })
