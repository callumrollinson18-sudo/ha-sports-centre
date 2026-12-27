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

def espn_badges(team, soccer=True):
    """Prefer feed artwork, then try ESPN's standard soccer badge by team ID."""
    links = [team.get("logo")]
    logos = team.get("logos")
    if isinstance(logos, list):
        links.extend(item.get("href") for item in logos if isinstance(item, dict))
    ident = str(team.get("id", ""))
    if soccer and ident.isascii() and ident.isdecimal():
        links.append(f"https://a.espncdn.com/i/teamlogos/soccer/500/{ident}.png")
    return list(dict.fromkeys(url for url in links if isinstance(url, str) and url.startswith("https://")))


def espn_team(comp, namespace=""):
    t = comp.get("team") or {}
    badges = espn_badges(t, soccer=not namespace)
    # Full names distinguish teams with shared nicknames across US leagues.
    preferred = t.get("displayName") if namespace else t.get("shortDisplayName")
    return {
        "name": preferred or t.get("shortDisplayName") or t.get("displayName") or t.get("name") or "TBD",
        "short": t.get("abbreviation") or t.get("shortDisplayName") or "TBD",
        "badge_id": namespace + str(t.get("id") or "") if t.get("id") else "",
        "logo": badges[0] if badges else "",
        "alternate_logos": badges[1:],
        "color": t.get("color") or "",
        "score": score(comp.get("score")),
    }

def espn_matches(payload, league, previous=None, *, sport="football"):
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
        soccer = sport == "football"
        namespace = "" if soccer else league + ":"
        home, away = (espn_team(sides[side], namespace) for side in ("home", "away"))
        if state == "scheduled":
            home["score"] = away["score"] = None
        match_id = "espn:" + league + ":" + str(event.get("id", game.get("id", "")))
        events = []
        dismissals = {"home": set(), "away": set()}
        details = game.get("details") if soccer else None
        for detail in details or []:
            if not isinstance(detail, dict):
                continue
            kind = detail.get("type") or {}
            label = kind.get("text") or kind.get("name") or ""
            lower = (label or "").lower().replace("-", " ")
            if (detail.get("redCard") or detail.get("secondYellowCard")
                    or any(term in lower for term in ("red card", "second yellow", "2nd yellow"))):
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
            side = next((side for side in dismissals if team_id and
                         str((sides[side].get("team") or {}).get("id", "")) == team_id), None)
            team = {"home": home, "away": away}[side]["name"] if side else ""
            if kind_name == "RED CARD" and side:
                athlete = people[0] if people and isinstance(people[0], dict) else {}
                ident = str(athlete.get("id") or player or detail.get("id") or clock)
                if ident in dismissals[side]:
                    continue
                dismissals[side].add(ident)
            key = ":".join(map(str, [match_id, detail.get("id") or kind.get("id") or kind_name, clock, team, player]))
            events.append({"id": key, "kind": kind_name, "clock": clock, "player": player, "team": team, "match_id": match_id})
        if soccer and state == "live":
            for side, team in (("home", home), ("away", away)):
                counts = [len(dismissals[side])]
                for stat in sides[side].get("statistics") or []:
                    if isinstance(stat, dict) and stat.get("name") == "redCards":
                        counts.append(score(stat.get("value", stat.get("displayValue"))) or 0)
                # An omitted detail list is not a correction. Explicit snapshots can clear cards.
                if game.get("details") is None and len(counts) == 1:
                    old = (previous or {}).get(match_id, {})
                    counts.append(old.get(side, {}).get("red_cards", 0))
                team["red_cards"] = max(counts)
        matches.append({
            "id": match_id, "league": league, "sport": sport,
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

def nhl_situation(game, home, away):
    """Read explicit situation labels. Skater numbers alone cannot identify a penalty."""
    situation = game.get("situation")
    clock = game.get("clock") or {}
    if not isinstance(situation, dict) or clock.get("inIntermission"):
        return {}
    labels = {"PP": "PP", "POWERPLAY": "PP", "PK": "PK", "PENALTYKILL": "PK",
              "EN": "EN", "EMPTYNET": "EN", "DP": "DP", "DELAYEDPENALTY": "DP",
              "DELAYEDPEN": "DP"}
    strengths = []
    for side, team in (("homeTeam", home), ("awayTeam", away)):
        info = situation.get(side)
        if not isinstance(info, dict):
            info = {}
        strengths.append(score(info.get("strength")))
        descriptions = info.get("situationDescriptions") or []
        if isinstance(descriptions, str):
            descriptions = [descriptions]
        team["indicators"] = []
        for label in descriptions if isinstance(descriptions, list) else []:
            tag = labels.get("".join(c for c in str(label).upper() if c.isalpha()))
            if tag and tag not in team["indicators"]:
                team["indicators"].append(tag)
    result = {}
    if all(n in range(3, 7) for n in strengths):
        result["strength"] = f"{strengths[0]}v{strengths[1]}"
    for attacking, defending in ((home, away), (away, home)):
        if "PP" in attacking["indicators"] and "PK" not in defending["indicators"]:
            defending["indicators"].append("PK")
        if "PK" in defending["indicators"] and "PP" not in attacking["indicators"]:
            attacking["indicators"].append("PP")
    if any("PP" in team["indicators"] for team in (home, away)):
        seconds = score(situation.get("secondsRemaining"))
        if seconds is None:
            parts = str(situation.get("timeRemaining", "")).split(":")
            if len(parts) == 2 and all(p.isdecimal() and len(p) <= 2 for p in parts) and int(parts[1]) < 60:
                seconds = 60 * int(parts[0]) + int(parts[1])
        if seconds is not None and 0 < seconds <= 1200:
            result.update(pp_seconds=seconds, pp_running=clock.get("running") is True)
    return result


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
            **(nhl_situation(game, home, away) if state == "live" and kind != "SO" else {}),
            "id": match_id, "league": "nhl", "sport": "nhl", "start": game.get("startTimeUTC") or "",
            "state": state, "clock": clock.get("timeRemaining", ""), "status": status or code,
            "home": home, "away": away, "events": events,
        })
    return matches
