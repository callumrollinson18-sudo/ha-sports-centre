"""Persistent badge library. Network work runs separately from score polling."""
import asyncio
from contextlib import closing
from hashlib import sha256
import json
from io import BytesIO
import re
import sqlite3
import time
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from aiohttp import ClientError
from PIL import Image

DAY = 86400
PREFIX = "/sports_centre_badges/"
NHL_LOGO = "https://assets.nhle.com/logos/nhl/svg/NHL_light.svg"
HOSTS = {"images.cricketdata.org", "media.api-sports.io", "a.espncdn.com", "a1.espncdn.com", "a2.espncdn.com", "a3.espncdn.com",
         "a4.espncdn.com", "assets.nhle.com", "www.thesportsdb.com",
         "r2.thesportsdb.com", "images.thesportsdb.com"}
ALIASES = {"tamworth": "Tamworth", "tamworth fc": "Tamworth",
           "kidderminster": "Kidderminster Harriers"}


def image_type(raw):
    if re.search(rb"<svg\b", raw[:4096]):
        if b"<!ENTITY" in raw.upper():
            return None
        try:
            root = ET.fromstring(raw)
        except (ET.ParseError, LookupError, ValueError):
            return None
        for node in root.iter():
            if node.tag.split("}")[-1].lower() in {"script", "foreignobject"}:
                return None
            if any(attr.lower().startswith("on") for attr in node.attrib):
                return None
        if root.tag == "{http://www.w3.org/2000/svg}svg":
            return "image/svg+xml"
        return None
    try:
        with Image.open(BytesIO(raw), formats=("PNG", "JPEG", "WEBP")) as img:
            if min(img.size) < 8 or max(img.size) > 4096:
                return None
            img.load()
            return Image.MIME[img.format]
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


def lookup_name(name):
    return ALIASES.get(name.casefold(), name)


def team_badge(payload, name, sport):
    """Only accept an unambiguous exact club match within the sport."""
    def clean(value):
        return re.sub(r"\s+f\.?c\.?$", "", str(value).casefold().strip())

    expected = {"nhl": "Ice Hockey", "football": "Soccer", "basketball": "Basketball",
                "baseball": "Baseball", "american_football": "American Football", "cricket": "Cricket", "rugby_union": "Rugby", "rugby_league": "Rugby League",
                "afl": "Australian Football", "handball": "Handball", "volleyball": "Volleyball",
                "mma": "Fighting"}.get(sport)
    teams = payload.get("teams") or []
    matches = [t for t in teams if isinstance(t, dict) and t.get("strSport") == expected
               and clean(lookup_name(name)) == clean(t.get("strTeam"))]
    if len(matches) == 1:
        return matches[0].get("strBadge") or matches[0].get("strTeamBadge")
    return None


def team_key(sport, team):
    return f"{sport}:{team.get('badge_id') or team['name'].casefold()}"


def candidates(data):
    result = {}
    for source in data.values():
        for game in source.get("matches", []):
            sport = game["sport"]
            league = "league:" + game["league"]
            logo = NHL_LOGO if sport == "nhl" else game.get("league_logo")
            if logo:
                result[league] = ([logo], None, sport)
            for side in ("home", "away"):
                team = game[side]
                urls, _, _ = result.setdefault(team_key(sport, team), ([], team["name"], sport))
                for url in [team.get("logo"), *team.get("alternate_logos", [])]:
                    if url and url not in urls:
                        urls.append(url)
    return result


class BadgeCache:
    def __init__(self, path, session):
        self.path = path
        self.session = session
        self.urls = {}
        self._gate = asyncio.Lock()
        self._next_lookup = 0
        self._lock = asyncio.Lock()
        self._slots = asyncio.Semaphore(4)

    def _sync(self, now, keys, updates):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS badges (
                key TEXT PRIMARY KEY, seen REAL, due REAL, digest TEXT, mime TEXT, body BLOB)""")
            db.execute("CREATE INDEX IF NOT EXISTS by_digest ON badges(digest)")
            db.executemany("UPDATE badges SET seen=? WHERE key=? AND seen<?",
                           [(now, k, now-DAY) for k in keys])
            db.execute("DELETE FROM badges WHERE seen<?", (now-90*DAY,))
            for key, result in updates:
                mime, raw = result or (None, None)
                digest = sha256(raw).hexdigest() if raw else None
                db.execute("""INSERT INTO badges VALUES(?,?,?,?,?,?)
                    ON CONFLICT(key) DO UPDATE SET seen=excluded.seen,due=excluded.due,
                    digest=coalesce(excluded.digest,digest),mime=coalesce(excluded.mime,mime),
                    body=coalesce(excluded.body,body)""",
                           (key, now, now+(30 if raw else 1)*DAY, digest,
                            mime, raw))
            return {k: (due, digest) for k, due, digest in db.execute(
                "SELECT key,due,digest FROM badges")}

    def read(self, digest):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT mime,body FROM badges WHERE digest=?", (digest,)).fetchone()

    async def _get(self, url, params=None):
        try:
            parts = urlsplit(url)
            if (parts.scheme != "https" or parts.netloc not in HOSTS
                    or not url.startswith("https://" + parts.netloc + "/")):
                return None
            async with asyncio.timeout(8):
                async with self.session.get(url, params=params, allow_redirects=False) as resp:
                    if resp.status != 200:
                        return None
                    data = bytearray()
                    async for chunk in resp.content.iter_chunked(65536):
                        data.extend(chunk)
                        if len(data) > 1_048_576:
                            return None
                    return bytes(data)
        except (ClientError, TimeoutError, ValueError, OSError):
            return None

    async def _download(self, item, api_key):
        # A malformed image or lookup response must not discard the other results.
        try:
            return await self._try_sources(item, api_key)
        except (TypeError, ValueError, OSError, KeyError, OverflowError):
            return None

    async def _try_sources(self, item, api_key):
        urls, name, sport = item
        async with self._slots:
            for url in urls:
                raw = await self._get(url)
                mime = await asyncio.to_thread(image_type, raw) if raw else None
                if mime:
                    return mime, raw
            if not name or name == "TBD" or not re.fullmatch(r"[A-Za-z0-9_-]+", api_key):
                return None
            async with self._gate:
                await asyncio.sleep(max(0, self._next_lookup-time.monotonic()))
                self._next_lookup = time.monotonic()+3
                result = await self._get(
                    f"https://www.thesportsdb.com/api/v1/json/{api_key}/searchteams.php",
                    {"t": lookup_name(name)})
            try:
                url = team_badge(json.loads(result or b"{}"), name, sport)
            except (ValueError, TypeError, AttributeError):
                return None
            if isinstance(url, str):
                raw = await self._get(url)
                mime = await asyncio.to_thread(image_type, raw) if raw else None
                if mime:
                    return mime, raw
        return None

    async def refresh(self, data, api_key="", force=False, restored=None):
        async with self._lock:
            items = candidates(data)
            now = time.time()
            state = await asyncio.to_thread(self._sync, now, items, [])
            self.urls = {k: PREFIX+d for k, (_, d) in state.items() if d}
            if restored:
                restored()
            due = [k for k in items if force or state.get(k, (0,))[0] <= now]
            # Save batches so cancellation or a restart doesn't discard completed downloads.
            for i in range(0, len(due), 12):
                batch = due[i:i+12]
                results = await asyncio.gather(*(self._download(items[k], api_key) for k in batch))
                state = await asyncio.to_thread(self._sync, now, (), list(zip(batch, results)))
                self.urls = {k: PREFIX+d for k, (_, d) in state.items() if d}

    def project(self, data):
        """Keep source URLs private to the fetcher and never mutate coordinator snapshots."""
        def local(game):
            match = dict(game, league_logo=self.urls.get("league:"+game["league"], ""))
            for side in ("home", "away"):
                team = game[side]
                url = self.urls.get(team_key(game["sport"], team), "")
                match[side] = dict(team, logo=url, alternate_logos=[])
            return match

        return {k: dict(v, matches=[local(m) for m in v["matches"]]) if "matches" in v else v
                for k, v in data.items()}
