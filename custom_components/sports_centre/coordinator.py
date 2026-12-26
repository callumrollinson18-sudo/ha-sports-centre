"""Competition-level caching and updates."""
import asyncio
from datetime import datetime, timedelta, timezone
import logging
from time import monotonic
import xml.etree.ElementTree as ET

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from aiohttp import ClientResponseError

from .const import DOMAIN, LEAGUES, CONF_LEAGUES, CONF_NEWS
from .normalize import espn_matches, nhl_matches, parse_time

_LOGGER = logging.getLogger(__name__)
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
NHL = "https://api-web.nhle.com/v1"

def public_match(match):
    return {k: v for k, v in match.items() if k != "events"}

class SportsCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=15 if "nhl" in entry.data.get(CONF_LEAGUES, LEAGUES) else 30), always_update=False)
        self.entry = entry
        self.badges = hass.data[DOMAIN]["badges"]
        self.badge_task = None
        self.badges_pending = False
        self.force_pending = False
        self.session = async_get_clientsession(hass)
        self.keys = list(entry.data.get(CONF_LEAGUES, LEAGUES))
        if entry.data.get(CONF_NEWS, True):
            self.keys.append("news")
        self.cache = {}
        self.next_due = {}
        self.previous = {}
        self.seen = {}
        self.history = {}
        self.sem = asyncio.Semaphore(3)

    async def _get(self, url, *, params=None, xml=False, scoreboard=False):
        async with self.sem:
            async with asyncio.timeout(18):
                # Use the session's standard user agent for football scoreboards.
                headers = {"Accept": "application/json"} if scoreboard else {"User-Agent": "HomeAssistant-SportsCentre/0.1 (personal dashboard)"}
                async with self.session.get(url, params=params, headers=headers) as response:
                    response.raise_for_status()
                    if xml:
                        raw = await response.read()
                        if len(raw) > 1_000_000 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                            raise ValueError("Unexpected XML feed")
                        return raw
                    result = await response.json(content_type=None)
                    if not isinstance(result, dict):
                        raise ValueError("Invalid JSON feed")
                    return result

    async def _football(self, key):
        """Use the unfiltered scoreboard URL validated on the user's PC."""
        url = f"{ESPN}/soccer/{key}/scoreboard"
        payload = await self._get(url, scoreboard=True)
        if "events" not in payload:
            raise ValueError("Missing ESPN events")
        return espn_matches(payload, key, self.previous.get(key))

    async def _nhl(self):
        payload = await self._get(f"{NHL}/score/now")
        if "games" not in payload:
            raise ValueError("Missing NHL games")
        games = nhl_matches(payload)
        if not games:
            schedule = await self._get(f"{NHL}/schedule/now")
            if "gameWeek" in schedule:
                games = nhl_matches(schedule)
                now = datetime.now(timezone.utc)
                games = [m for m in games if (parse_time(m["start"]) or now) >= now - timedelta(days=2)]
        return games

    async def _news(self):
        async def bbc():
            raw = await self._get("https://feeds.bbci.co.uk/sport/football/rss.xml", xml=True)
            root = await asyncio.to_thread(ET.fromstring, raw)
            return [{"title": item.findtext("title", ""), "source": "BBC Football", "url": item.findtext("link", "")} for item in root.findall("./channel/item")[:10]]
        async def espn():
            data = await self._get(f"{ESPN}/hockey/nhl/news")
            if "articles" not in data:
                raise ValueError("Missing news articles")
            return [{"title": a.get("headline", ""), "source": "ESPN NHL", "url": (((a.get("links") or {}).get("web") or {}).get("href", ""))} for a in data["articles"][:10]]
        result = await asyncio.gather(bbc(), espn(), return_exceptions=True)
        if all(isinstance(v, Exception) for v in result):
            raise ValueError("Both headline feeds failed")
        older = self.cache.get("news", {}).get("headlines", [])
        headlines = []
        errors = []
        sources = ["BBC Football", "ESPN NHL"]
        for source, feed in zip(sources, result):
            if isinstance(feed, Exception):
                errors.append(source)
                headlines.extend(x for x in older if x.get("source") == source)
            else:
                headlines.extend(x for x in feed if x.get("title"))
        return headlines, errors

    def _events(self, key, matches, stamp):
        prior = self.previous.get(key, {})
        seen = self.seen.setdefault(key, {})
        history = self.history.setdefault(key, [])
        # Keep events for present matches only, plus recently observed events.
        cutoff = datetime.now(timezone.utc) - timedelta(hours=30)
        history[:] = [x for x in history if (parse_time(x.get("observed")) or cutoff) >= cutoff]
        current_ids = {m["id"] for m in matches}
        for ident in list(seen):
            if seen[ident] not in current_ids:
                del seen[ident]
        for match in matches:
            ident = match["id"]
            old = prior.get(ident)
            new_events = []
            for event in match["events"]:
                if event["id"] in seen:
                    continue
                seen[event["id"]] = ident
                # Do not announce old events from historical fixtures on first load.
                if match["state"] == "live" or (old and old["state"] == "live"):
                    new_events.append(event)
            if old and match["state"] in ("live", "final") and old["state"] in ("scheduled", "live"):
                for side in ("home", "away"):
                    before = old[side]["score"]
                    after = match[side]["score"]
                    if before is None or after is None or after <= before:
                        continue
                    if any(e["kind"] == "GOAL" and (e.get("team") == match[side]["name"] or not e.get("team")) for e in new_events):
                        continue
                    new_events.append({
                        "id": f"{ident}:score:{side}:{after}:{match['home']['score']}:{match['away']['score']}",
                        "kind": "SCORE UPDATE", "team": match[side]["name"], "clock": match["status"] or match["clock"],
                        "player": "", "match_id": ident,
                    })
            for event in new_events:
                if any(x["id"] == event["id"] for x in history):
                    continue
                history.append({**event, "observed": stamp,
                    "match": f"{match['home']['short']} {match['home']['score'] if match['home']['score'] is not None else '–'}–{match['away']['score'] if match['away']['score'] is not None else '–'} {match['away']['short']}"})
        self.previous[key] = {m["id"]: public_match(m) for m in matches}
        history[:] = history[-24:]
        return list(reversed(history))

    async def _refresh_key(self, key):
        stamp = datetime.now(timezone.utc).isoformat()
        try:
            if key == "news":
                news, errors = await self._news()
                self.cache[key] = {"headlines": news, "updated": stamp, "stale": bool(errors), "error": ", ".join(errors)}
                delay = 600
            else:
                games = await (self._nhl() if key == "nhl" else self._football(key))
                live = sum(m["state"] == "live" for m in games)
                now = datetime.now(timezone.utc)
                imminent = any(m["state"] == "scheduled" and (start := parse_time(m["start"])) and -timedelta(minutes=15) <= start - now <= timedelta(minutes=15) for m in games)
                stamp = now.isoformat()
                events = self._events(key, games, stamp)
                self.cache[key] = {
                    "matches": [public_match(m) for m in games],
                    "events": events, "live": live, "updated": stamp, "stale": False, "error": "",
                }
                delay = 60 if imminent else 600
                if live:
                    # Allow for HA rounding the next scheduled poll to whole seconds.
                    delay = 14 if key == "nhl" else 45
            self.next_due[key] = monotonic() + delay
        except Exception as exc:
            old = self.cache.get(key, {})
            # Expose useful diagnostics, without leaking request headers or responses.
            error = f"HTTP {exc.status}" if isinstance(exc, ClientResponseError) else f"{type(exc).__name__}: {str(exc)[:160]}"
            if old.get("error") != error:
                _LOGGER.warning("Sports Centre feed %s failed: %s", key, error)
            self.cache[key] = {**old, "stale": True, "error": error}
            delay = 900 if isinstance(exc, ClientResponseError) and exc.status == 429 else 300 if isinstance(exc, ClientResponseError) and exc.status == 403 else 180
            self.next_due[key] = monotonic() + delay

    async def _async_update_data(self):
        due = [k for k in self.keys if monotonic() >= self.next_due.get(k, 0)]
        if due:
            await asyncio.gather(*(self._refresh_key(k) for k in due))
            self.schedule_badges()
        return self.badges.project(self.cache)

    def schedule_badges(self, force=False):
        if self.badge_task and not self.badge_task.done():
            self.badges_pending = True
            self.force_pending |= force
            return
        self.badge_task = self.entry.async_create_background_task(
            self.hass, self._refresh_badges(force), "Sports Centre badge refresh")

    def _publish_badges(self):
        if self.data is not None:
            updated = self.badges.project(self.cache)
            if updated != self.data:
                # A badge update must not reset the scoreboard polling interval.
                self.data = updated
                self.async_update_listeners()

    async def _refresh_badges(self, force):
        try:
            while True:
                snapshot = dict(self.cache)
                await self.badges.refresh(snapshot, self.entry.options.get("sportsdb_key", ""),
                                          force, self._publish_badges)
                self._publish_badges()
                if not self.badges_pending:
                    break
                self.badges_pending = False
                force = self.force_pending
                self.force_pending = False
        except Exception as exc:
            _LOGGER.warning("Badge refresh failed (%s). Score polling continues.", type(exc).__name__)
