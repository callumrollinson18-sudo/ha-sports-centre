"""Exercise the disk cache without Home Assistant or live HTTP."""
import importlib.util
from io import BytesIO
from PIL import Image
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

path = Path(__file__).parents[1] / "custom_components/sports_centre/badges.py"
spec = importlib.util.spec_from_file_location("badges", path)
badges = importlib.util.module_from_spec(spec)
spec.loader.exec_module(badges)

SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="10"/></svg>'
URL = "https://a.espncdn.com/example.png"


def fixture():
    game = {"sport": "football", "league": "eng.5", "league_logo": URL,
            "home": {"name": "Tamworth", "logo": URL+"1"},
            "away": {"name": "Kidderminster", "logo": URL+"2"}}
    return {"eng.5": {"matches": [game, game]}}


class TestBadges(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "cache.sqlite3"
        self.cache = badges.BadgeCache(self.path, None)
        self.cache._get = AsyncMock(return_value=SVG)
        self.data = fixture()

    async def test_cache_lifecycle(self):
        with patch.object(badges.time, "time", return_value=1000) as clock:
            await self.cache.refresh(self.data)
            self.assertEqual(self.cache._get.await_count, 3)
            cache = badges.BadgeCache(self.path, None)
            cache._get = AsyncMock(return_value=None)
            await cache.refresh(self.data)
            cache._get.assert_not_called()
            match = cache.project(self.data)["eng.5"]["matches"][0]
            local = match["home"]["logo"]
            self.assertTrue(local.startswith(badges.PREFIX))
            self.assertEqual(match["league_logo"], local)
            digest = local.removeprefix(badges.PREFIX)
            self.assertEqual(cache.read(digest), ("image/svg+xml", SVG))
            clock.return_value += 30 * badges.DAY
            await cache.refresh(self.data)
            self.assertEqual(cache._get.await_count, 3)
            self.assertEqual(cache.read(digest)[1], SVG)
            await cache.refresh(self.data)
            self.assertEqual(cache._get.await_count, 3)
            clock.return_value += badges.DAY
            await cache.refresh(self.data)
            self.assertEqual(cache._get.await_count, 6)
            await cache.refresh(self.data, force=True)
            self.assertEqual(cache._get.await_count, 9)
            clock.return_value += 91 * badges.DAY
            await cache.refresh({})
            self.assertIsNone(cache.read(digest))

    async def test_secondary_and_missing(self):
        self.cache._get.side_effect = [b"bad", b'{"teams":[{"strSport":"Soccer",'
            b'"strTeam":"Kidderminster Harriers","strBadge":"https://r2.thesportsdb.com/crest.png"}]}', SVG]
        result = await self.cache._download(([URL], "Kidderminster", "football"), "test")
        self.assertEqual(result, ("image/svg+xml", SVG))
        self.assertEqual(self.cache._get.await_args_list[1].args[1], {"t": "Kidderminster Harriers"})
        self.cache._get = AsyncMock(return_value=b"bad")
        await self.cache.refresh(self.data)
        await self.cache.refresh(self.data)
        self.assertEqual(self.cache._get.await_count, 3)
        self.assertFalse(self.cache.urls)

    async def test_nhl_and_png(self):
        image = BytesIO()
        Image.new("RGBA", (64, 64), "white").save(image, "PNG")
        data = fixture()
        match = data["eng.5"]["matches"][0]
        match.update(sport="nhl", league="nhl")
        self.cache._get.return_value = image.getvalue()
        await self.cache.refresh(data)
        self.cache._get.assert_any_await(badges.NHL_LOGO)
        digest = self.cache.urls["league:nhl"].removeprefix(badges.PREFIX)
        self.assertEqual(self.cache.read(digest), ("image/png", image.getvalue()))
        self.assertIsNone(badges.image_type(SVG.replace(b"<circle", b"<script")))

    async def test_reject_untrusted(self):
        cache = badges.BadgeCache(self.path, None)
        for url in ("http://a.espncdn.com/a", "https://localhost/x", URL.replace(".com", ".com.fake")):
            self.assertIsNone(await cache._get(url))
        self.assertIsNone(badges.image_type(b"<html>error</html>"))
        self.assertIsNone(badges.team_badge({"teams": [{"strSport": "Rugby",
            "strTeam": "Tamworth", "strBadge": URL}]}, "Tamworth", "football"))
