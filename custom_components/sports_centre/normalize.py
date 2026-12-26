"""Pure feed normalisation; no Home Assistant dependencies."""
from datetime import datetime, timezone

def as_text(value, default=""):
    return str(value) if value is not None else default

def parse_time(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return None

def score(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

def localized(value):
    if isinstance(value, dict):
        return value.get("default", "")
    return as_text(value)

def espn_badges(team):
    """Prefer feed artwork, then try ESPN's standard soccer badge by team ID."""
    links = [team.get("logo")]
    logos = team.get("logos")
    if isinstance(logos, list):
        links.extend(item.get("href") for item in logos if isinstance(item, dict))
    ident = str(team.get("id", ""))
    if ident.isascii() and ident.isdecimal():
        links.append(f"https://a.espncdn.com/i/teamlogos/soccer/500/{ident}.png")
    return list(dict.fromkeys(url for url in links if isinstance(url, str) and url.startswith("https://")))


def espn_team(comp):
    t = comp.get("team") or {}
    badges = espn_badges(t)
    return {
        "name": t.get("shortDisplayName") or t.get("displayName") or t.get("name") or "TBD",
        "short": t.get("abbreviation") or t.get("shortDisplayName") or "TBD",
        "badge_id": str(t.get("id") or ""),
        "logo": badges[0] if badges else "",
        "alternate_logos": badges[1:],
        "color": t.get("color") or "",
        "score": score(comp.get("score")),
    }

def espn_matches(payload, league):
    competitions = payload.get("leagues") or []
    logos = (competitions[0].get("logos") or []) if competitions else []
    league_logo = next((item["href"] for item in logos if isinstance(item, dict) and item.get("href")), "")
    matches = []
    for event in payload.get("events", []):
        comps = event.get("competitions") or []
        if not comps:
            continue
        game = comps[0]
        sides = {c.get("homeAway"): c for c in game.get("competitors", [])}
        if not sides.get("home") or not sides.get("away"):
            continue
        status = game.get("status") or event.get("status") or {}
        typ = status.get("type") or {}
        raw_state = typ.get("state", "pre")
        status_name = typ.get("name", "")
        state = {"pre": "scheduled", "in": "live", "post": "final"}.get(raw_state, "other")
        if any(x in status_name for x in ("POSTPONED", "CANCELED", "CANCELLED", "SUSPENDED", "ABANDONED")):
            state = "other"
        home, away = espn_team(sides["home"]), espn_team(sides["away"])
        if state == "scheduled":
            home["score"] = away["score"] = None
        match_id = "espn:" + league + ":" + str(event.get("id", game.get("id", "")))
        events = []
        for detail in game.get("details") or []:
            if not isinstance(detail, dict):
                continue
            kind = detail.get("type") or {}
            label = kind.get("text", "")
            lower = label.lower()
            if detail.get("redCard") or "red card" in lower:
                kind_name = "RED CARD"
            elif detail.get("scoringPlay") or "goal" in lower:
                if "miss" in lower or "disallow" in lower:
                    continue
                kind_name = "GOAL"
            elif detail.get("yellowCard") or "yellow card" in lower:
                kind_name = "YELLOW CARD"
            else:
                continue
            clock = (detail.get("clock") or {}).get("displayValue", "")
            people = detail.get("athletesInvolved") or []
            player = (people[0].get("fullName") or people[0].get("displayName") or "") if people and isinstance(people[0], dict) else ""
            team_id = str((detail.get("team") or {}).get("id", ""))
            team = next((espn_team(c)["name"] for c in sides.values() if str((c.get("team") or {}).get("id", "")) == team_id and team_id), "")
            key = ":".join(map(str, [match_id, detail.get("id") or kind.get("id") or kind_name, clock, team, player]))
            events.append({"id": key, "kind": kind_name, "clock": clock, "player": player, "team": team, "match_id": match_id})
        matches.append({
            "id": match_id, "league": league, "sport": "football",
            "league_logo": league_logo,
            "start": event.get("date") or game.get("date") or "",
            "state": state,
            "clock": status.get("displayClock", ""),
            "status": typ.get("shortDetail") or typ.get("detail") or typ.get("description") or "",
            "home": home, "away": away,
            "events": events,
        })
    return matches

def nhl_team(team):
    return {
        "name": " ".join(filter(None, [localized(team.get("placeName")), localized(team.get("commonName"))])) or localized(team.get("name")) or team.get("abbrev", "TBD"),
        "short": team.get("abbrev", "TBD"),
        "badge_id": team.get("abbrev", ""),
        "logo": team.get("logo", ""),
        "score": score(team.get("score")),
    }

def nhl_matches(payload):
    matches = []
    games = payload.get("games", [])
    if not games:
        games = [game for day in payload.get("gameWeek", []) for game in day.get("games", [])]
    for game in games:
        if not game.get("id") or not game.get("homeTeam") or not game.get("awayTeam"):
            continue
        code = game.get("gameState", "")
        state = "live" if code in ("LIVE", "CRIT") else "final" if code in ("FINAL", "OFF") else "scheduled" if code in ("FUT", "PRE") else "other"
        home, away = nhl_team(game["homeTeam"]), nhl_team(game["awayTeam"])
        if state == "scheduled":
            home["score"] = away["score"] = None
        period = game.get("periodDescriptor") or {}
        num = period.get("number")
        kind = period.get("periodType")
        clock = game.get("clock") or {}
        prefix = "OT" if kind == "OT" else "SO" if kind == "SO" else f"P{num}" if num else ""
        status = "Intermission" if clock.get("inIntermission") else f"{prefix} {clock.get('timeRemaining', '')}".strip()
        if state == "final":
            status = "Final" + (f" / {kind}" if kind in ("OT", "SO") else "")
        elif state == "scheduled":
            status = "Scheduled"
        match_id = f"nhl:{game['id']}"
        events = []
        for goal in game.get("goals") or []:
            team_code = goal.get("teamAbbrev") or ""
            if isinstance(team_code, dict):
                team_code = localized(team_code)
            team = next((t["name"] for t in (home, away) if t["short"] == team_code), team_code)
            player = localized(goal.get("name")) or " ".join(filter(None, [localized(goal.get("firstName")), localized(goal.get("lastName"))]))
            assists = ", ".join(localized(a.get("name")) for a in goal.get("assists", []) if localized(a.get("name")))
            desc = goal.get("periodDescriptor") or {}
            when = f"P{desc.get('number', goal.get('period', ''))} {goal.get('timeInPeriod', '')}".strip()
            key = f"{match_id}:{goal.get('eventId') or (str(goal.get('homeScore')) + ':' + str(goal.get('awayScore')) + ':' + when + ':' + player)}"
            events.append({"id": key, "kind": "GOAL", "clock": when, "player": player, "team": team, "detail": assists, "match_id": match_id})
        matches.append({
            "id": match_id, "league": "nhl", "sport": "nhl", "start": game.get("startTimeUTC") or "",
            "state": state, "clock": clock.get("timeRemaining", ""), "status": status or code,
            "home": home, "away": away, "events": events,
        })
    return matches
