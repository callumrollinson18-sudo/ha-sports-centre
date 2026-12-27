"""Competition-level caching and updates."""
import asyncio
from datetime import datetime, timedelta, timezone
import logging
from itertools import zip_longest
from time import monotonic
import xml.etree.ElementTree as ET

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from aiohttp import ClientError, ClientResponseError

from .account_feeds import cricket_matches
from . import api_sports, pro
from .const import API_SERVICES, PROVIDER_DEFAULTS, PARTNERS, PRO_FEEDS
from .const import ACCOUNT_FEEDS, DOMAIN, DEFAULT_LEAGUES, SPORTS, EXTRA_LEAGUES, CONF_LEAGUES, CONF_NEWS
from .normalize import espn_matches, nhl_matches, parse_time

_LOGGER = logging.getLogger(__name__)
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
NHL = "https://api-web.nhle.com/v1"

def public_match(match):
    return {k: v for k, v in match.items() if k != "events"}

class SportsCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        settings = {**entry.data, **entry.options}
        self.keys = list(dict.fromkeys(settings.get(CONF_LEAGUES, DEFAULT_LEAGUES)))
        self.preferences = {k: settings.get(k, v) for k, v in PROVIDER_DEFAULTS.items()}
        if self.preferences["auto_sources"] and settings.get("rugby_key"):
            for key in list(self.keys):
                partner = PARTNERS.get(key)
                if partner and partner not in self.keys:
                    self.keys.append(partner)
        interval = 15 if "nhl" in self.keys else 30
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=interval),
                         always_update=False)
        self.entry = entry
        self.badges = hass.data[DOMAIN]["badges"]
        self.badge_task = None
        self.badges_pending = False
        self.force_pending = False
        self.session = async_get_clientsession(hass)
        if settings.get(CONF_NEWS, True) and any(k not in ACCOUNT_FEEDS for k in self.keys):
            self.keys.append("news")
        self.usage = hass.data[DOMAIN].setdefault("api_usage", {}).setdefault(entry.entry_id, {})
        self.totals = {}
        self.racing = []
        self.backups = {}
        self.rugby_request = None
        self.cache = {}
        self.next_due = {}
        self.previous = {}
        self.seen = {}
        self.history = {}
        self.pro_tasks = {}
        self.pro_lock = asyncio.Lock()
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

    async def _api_request(self, key, resource, params):
        now = datetime.now(timezone.utc)
        day = now.date().isoformat()
        if self.usage.get(key, {}).get("day") != day:
            self.usage[key] = dict(day=day, requests=0, remaining=None, limit=None)
        usage = self.usage[key]
        if usage["remaining"] == 0:
            raise api_sports.FeedError("Daily allowance exhausted")
        host = API_SERVICES[key][2]
        url = f"https://{host}.api-sports.io/{resource}"
        headers = {"x-apisports-key": self.entry.options["rugby_key"]}
        async with self.sem, asyncio.timeout(18):
            usage["requests"] += 1
            if usage["remaining"] is not None:
                usage["remaining"] -= 1
            async with self.session.get(url, params=params, headers=headers, allow_redirects=False) as response:
                for field in ("limit", "remaining"):
                    value = response.headers.get("x-ratelimit-requests-" + field)
                    if isinstance(value, str) and value.isdecimal():
                        usage[field] = int(value)
                if response.status != 200:
                    response.raise_for_status()
                    raise ValueError("Unexpected response")
                payload = await response.json(content_type=None)
                if payload.get("errors"):
                    raise api_sports.rejection(payload["errors"])
                if not isinstance(payload.get("response"), list):
                    raise ValueError("Provider rejected request")
                return payload["response"]

    async def _api_scores(self, key):
        now = datetime.now(timezone.utc)
        params = {"date": now.date().isoformat()}

        if key == "api_f1":
            params = {"season": now.year}
        if key in ("rugby", "rugby_league"):
            rows = await (self.rugby_request or self._api_request("rugby", "games", params))
        else:
            rows = await self._api_request(key, API_SERVICES[key][3], params)
        if key == "api_nfl":
            # Avoid season restrictions and the January season boundary.
            rows = [r for r in rows if str((r.get("league") or {}).get("id")) == "1"]
        if key == "api_f1" and not rows:
            raise api_sports.FeedError("No race schedule returned")
        if key == "api_f1":
            lines, results = api_sports.weekend(rows, now)
            if not lines:
                raise api_sports.FeedError("No usable sessions")
            sections = [("Drivers", "drivers", params, "driver"), ("Constructors", "teams", params, "team")]
            for race in reversed(results):
                title = race["competition"]["name"] + " · " + race["type"]
                sections.append((title, "races", {"race": race["id"]}, "driver"))
            for title, resource, query, field in sections:
                try:
                    data = await self._api_request(key, "rankings/" + resource, query)
                    ranking = api_sports.ranking(data, field)
                except Exception as exc:
                    if self.preferences["failover"] and resource in ("drivers", "teams"):
                        try:
                            backup = await self._jolpica(now)
                        except Exception:
                            pass
                        else:
                            self.racing = backup
                            self.backups[key] = f"Rankings: {self._reason(exc)} · Showing Jolpica"
                            return []
                    lines.append(title + " · " + self._reason(exc))
                    break
                if ranking:
                    lines.extend([title, *ranking])
            self.racing = lines
            return []
        games = api_sports.games(key, rows)
        # Prefer live games and the nearest starts on busy worldwide schedules.
        def priority(game):
            start = parse_time(game["start"]) or now
            return (game["state"] != "live", abs((start - now).total_seconds()))
        games.sort(key=priority)
        self.totals[key] = len(games)
        games = games[:16]
        if self.preferences["supplement"] and key == "api_football" and games and games[0]["state"] == "live":
            match = games[0]
            try:
                rows = await self._api_request(key, "fixtures/statistics", {"fixture": match["id"].split(":")[-1]})
                stats = api_sports.statistics(rows)
                for label in ("Ball Possession", "Shots on Goal", "Corner Kicks"):
                    values = [stats.get(match[side]["name"], {}).get(label) for side in ("home", "away")]
                    if None not in values:
                        match["lines"].append(f"{label} · {values[0]} / {values[1]}")
            except Exception:
                # A plan can allow scores but exclude statistics.
                pass
        return games

    async def _account_scores(self, key):
        if key in API_SERVICES:
            return await self._api_scores(key)
        token = self.entry.options["cricapi_key"]
        url = "https://api.cricapi.com/v1/currentMatches"
        params = {"apikey": token, "offset": 0}
        headers = {}
        async with self.sem, asyncio.timeout(18):
            async with self.session.get(url, params=params, headers=headers, allow_redirects=False) as response:
                if response.status != 200:
                    response.raise_for_status()
                    raise ValueError("Redirect refused")
                return cricket_matches(await response.json(content_type=None))

    @staticmethod
    def _reason(exc):
        if isinstance(exc, api_sports.FeedError):
            return str(exc)
        if isinstance(exc, ClientResponseError):
            return {401: "API key rejected", 403: "Access denied", 429: "Request limit reached"}.get(
                exc.status, f"HTTP {exc.status}")
        if isinstance(exc, (ClientError, TimeoutError, OSError)):
            return "Connection failed or timed out"
        return "Unexpected provider response"

    async def _jolpica(self, now):
        base = f"https://api.jolpi.ca/ergast/f1/{now.year}"
        lines = api_sports.jolpica_weekend(await self._get(base + ".json"), now)
        for kind in ("Driver", "Constructor"):
            lines.append(kind + "s")
            try:
                data = await self._get(f"{base}/{kind.lower()}standings.json")
                lines.extend(api_sports.jolpica_table(data, kind) or ["Standings pending"])
            except Exception as exc:
                lines.append(self._reason(exc))
        return lines

    async def _account_with_backup(self, key):
        self.backups.pop(key, None)
        free_first = key == "api_f1" and (self.preferences["prefer_free"] or not self.entry.options.get("rugby_key"))
        if free_first:
            try:
                self.racing = await self._jolpica(datetime.now(timezone.utc))
            except Exception as exc:
                if not self.preferences["failover"] or not self.entry.options.get("rugby_key"):
                    raise
                self.backups[key] = f"Jolpica: {self._reason(exc)} · Showing API-Sports"
            else:
                self.backups[key] = "Schedule and standings via Jolpica"
                return []
        try:
            return await self._account_scores(key)
        except Exception as exc:
            if free_first or not self.preferences["failover"] or key not in ("api_f1", "api_nfl") or (key == "api_nfl" and "nfl" in self.keys):
                raise
            reason = self._reason(exc)
            try:
                if key == "api_f1":
                    self.racing = await self._jolpica(datetime.now(timezone.utc))
                    games = []
                    source = "Jolpica"
                else:
                    source = "ESPN"
                    games = await self._scoreboard("nfl")
                    for game in games:
                        game["league"] = key
                    self.totals[key] = len(games)
            except Exception as backup:
                raise api_sports.FeedError(f"{reason} · Backup: {self._reason(backup)}") from None
            self.backups[key] = f"API-Sports: {reason} · Showing {source}"
            return games

    async def _pro_schedule(self, path):
        # Serialise requests because the allowance is shared by every sport.
        async with self.pro_lock, self.sem, asyncio.timeout(18):
            day = datetime.now(timezone.utc).date().isoformat()
            if self.usage.get("pro", {}).get("day") != day:
                self.usage["pro"] = dict(day=day, requests=0, limit=100, remaining=None)
            usage = self.usage["pro"]
            if usage["remaining"] == 0 or (usage["remaining"] is None and usage["requests"] >= 100):
                raise api_sports.FeedError("Daily allowance exhausted")
            headers = {"x-api-key": self.entry.options["pro_key"]}
            url = f"https://api.sportsapipro.com/v2/{path}/schedule/{day}"
            usage["requests"] += 1
            if usage["remaining"] is not None:
                usage["remaining"] -= 1
            async with self.session.get(url, headers=headers, allow_redirects=False) as response:
                for field in ("remaining", "limit"):
                    value = response.headers.get("X-RateLimit-" + field.title())
                    if isinstance(value, str) and value.isdecimal():
                        usage[field] = int(value)
                if response.status != 200:
                    response.raise_for_status()
                    raise api_sports.FeedError("Unexpected response")
                data = await response.json(content_type=None)
                if data.get("success") is False or not isinstance(data.get("events"), list):
                    raise api_sports.rejection(data.get("error"))
                return data["events"]

    async def _refresh_pro(self, keys):
        paths = {PRO_FEEDS[k][1] for k in keys}
        self.pro_tasks = {path: asyncio.create_task(self._pro_schedule(path)) for path in paths}
        try:
            await asyncio.gather(*(self._refresh_key(k) for k in keys))
        finally:
            self.pro_tasks.clear()
        usage = self.usage.get("pro", {})
        now = datetime.now(timezone.utc)
        midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        seconds = (midnight - now).total_seconds()
        left = usage.get("remaining")
        if left is None:
            left = max(0, 100 - usage.get("requests", 0))
        # Reserve room for restarts. Spend at most 90 calls/day by default.
        budget = 90 if self.preferences["conserve"] else max(1, usage.get("limit", 100))
        delay = max(900, 86400 * len(paths) / budget, seconds / (left // len(paths) + 1))
        if any(self.cache[k]["stale"] for k in keys):
            delay = max(delay, 3600)
        due = monotonic() + (delay if left else seconds)
        for k in keys:
            self.cache[k]["quota"] = dict(usage)
            self.next_due[k] = due

    async def _scoreboard(self, key):
        if key in PRO_FEEDS:
            rows = await self.pro_tasks[PRO_FEEDS[key][1]]
            games = pro.matches(key, rows, datetime.now(timezone.utc))
            self.totals[key] = len(games)
            return games[:16]
        if key in ACCOUNT_FEEDS:
            return await self._account_with_backup(key)
        if key == "nhl":
            return await self._nhl()
        if key not in EXTRA_LEAGUES:
            return await self._football(key)
        sport, category, _ = EXTRA_LEAGUES[key]
        payload = await self._get(f"{ESPN}/{category}/{key}/scoreboard", scoreboard=True)
        if not isinstance(payload.get("events"), list):
            raise ValueError("Missing ESPN events")
        return espn_matches(payload, key, sport=sport)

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
        async def espn(path, source):
            data = await self._get(f"{ESPN}/{path}/news")
            if "articles" not in data:
                raise ValueError("Missing news articles")
            return [{"title": a.get("headline", ""), "source": source,
                     "url": (((a.get("links") or {}).get("web") or {}).get("href", ""))}
                    for a in data["articles"][:10]]

        feeds = {}
        for key in self.keys:
            if key == "news" or key in ACCOUNT_FEEDS:
                continue
            sport = SPORTS[key]
            if sport == "football":
                if "BBC Football" not in feeds:
                    feeds["BBC Football"] = (sport, bbc())
            else:
                path = "hockey/nhl" if key == "nhl" else f"{EXTRA_LEAGUES[key][1]}/{key}"
                source = "ESPN " + key.upper()
                feeds[source] = (sport, espn(path, source))
        result = await asyncio.gather(*(task for _, task in feeds.values()), return_exceptions=True)
        if all(isinstance(v, Exception) for v in result):
            raise ValueError("Selected headline feeds failed")
        older = self.cache.get("news", {}).get("headlines", [])
        groups = []
        errors = []
        for source, feed in zip(feeds, result):
            if isinstance(feed, Exception):
                errors.append(source)
                groups.append([x for x in older if x.get("source") == source])
            else:
                groups.append([dict(x, sport=feeds[source][0]) for x in feed if x.get("title")])
        # Share the ticker's limited slots across all selected sources.
        headlines = [item for row in zip_longest(*groups) for item in row if item]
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
                games = await self._scoreboard(key)
                live = sum(m["state"] == "live" for m in games)
                now = datetime.now(timezone.utc)
                imminent = any(m["state"] == "scheduled" and (start := parse_time(m["start"])) and -timedelta(minutes=15) <= start - now <= timedelta(minutes=15) for m in games)
                stamp = now.isoformat()
                # Cricket scores describe individual innings, not cumulative points.
                events = [] if SPORTS.get(key) == "cricket" else self._events(key, games, stamp)
                self.cache[key] = {
                    "matches": [public_match(m) for m in games],
                    "events": events, "live": live, "updated": stamp, "stale": False, "error": "",
                }
                if key in self.backups:
                    self.cache[key]["backup"] = self.backups[key]
                if key == "api_f1":
                    self.cache[key]["racing"] = self.racing
                elif key in API_SERVICES or key in PRO_FEEDS:
                    self.cache[key]["total_matches"] = self.totals[key]
                delay = 60 if imminent else 600
                if live:
                    # Allow for HA rounding the next scheduled poll to whole seconds.
                    delay = 14 if key == "nhl" else 45
            self.next_due[key] = monotonic() + delay
        except Exception as exc:
            old = self.cache.get(key, {})
            # Expose useful diagnostics, without leaking request headers or responses.
            if key in ACCOUNT_FEEDS or isinstance(exc, ClientResponseError):
                error = self._reason(exc)
            else:
                error = f"{type(exc).__name__}: {str(exc)[:160]}"
            if old.get("error") != error:
                _LOGGER.warning("Sports Centre feed %s failed: %s", key, error)
            self.cache[key] = {**old, "stale": True, "error": error}
            delay = 900 if isinstance(exc, ClientResponseError) and exc.status == 429 else 300 if isinstance(exc, ClientResponseError) and exc.status == 403 else 180
            self.next_due[key] = monotonic() + delay

        finally:
            if key in ACCOUNT_FEEDS:
                # Respect small quotas even when a provider returns an HTTP 200 error.
                delay = 3600 if self.cache.get(key, {}).get("stale") else 1800
                if key in API_SERVICES:
                    usage = self.usage.get("rugby" if key == "rugby_league" else key, {})
                    self.cache[key]["quota"] = dict(usage)
                    cost = {"api_f1": 5, "api_football": 2}.get(key, 1)
                    delay = max(delay, 10800 if key == "api_f1" else 1800)
                    if self.preferences["conserve"] and any(PARTNERS.get(k) == key for k in self.keys):
                        delay = max(delay, 3600)
                    if (left := usage.get("remaining")) is not None:
                        now = datetime.now(timezone.utc)
                        midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                        seconds = (midnight - now).total_seconds()
                        delay = seconds if not left else max(delay, seconds / (left // cost + 1))
                self.next_due[key] = monotonic() + delay

    async def _async_update_data(self):
        due = [k for k in self.keys if monotonic() >= self.next_due.get(k, 0)]
        if due:
            rugby = [k for k in self.keys if k in ("rugby", "rugby_league")]
            if any(k in due for k in rugby):
                due.extend(k for k in rugby if k not in due)
                if len(rugby) == 2:
                    params = {"date": datetime.now(timezone.utc).date().isoformat()}
                    self.rugby_request = asyncio.create_task(self._api_request("rugby", "games", params))
            try:
                jobs = [self._refresh_key(k) for k in due if k not in PRO_FEEDS]
                if any(k in PRO_FEEDS for k in due):
                    jobs.append(self._refresh_pro([k for k in self.keys if k in PRO_FEEDS]))
                await asyncio.gather(*jobs)
            finally:
                self.rugby_request = None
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
