"""Private schedule feeds using the V2 events schema."""
from datetime import datetime, timezone

from .api_sports import is_league
from .const import SPORTS
from .normalize import score
from .regions import region, cricket_label


def matches(key, events, now):
    games = []
    for event in events:
        if not isinstance(event, dict) or not event.get("id"):
            continue
        tournament = event.get("tournament") or {}
        if isinstance(tournament, str):
            tournament = {"name": tournament}
        unique = tournament.get("uniqueTournament") or {}
        name = unique.get("name") or tournament.get("name") or ""
        category = tournament.get("category") or unique.get("category") or {}
        sport = category.get("sport") or {}
        if key in ("pro_league", "pro_union"):
            league = unique.get("id") == 294 or is_league({
                "league": {"name": name, "sport": str(sport.get("slug") or "").replace("-", " ")},
                "country": category,
            })
            if league != (key == "pro_league"):
                continue
        try:
            start = datetime.fromtimestamp(int(event["startTimestamp"]), timezone.utc)
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
        status = event.get("status") or {}
        state = {"inprogress": "live", "finished": "final", "notstarted": "scheduled"}.get(status.get("type"), "other")
        game = dict(id=f"pro:{SPORTS[key]}:{event['id']}", league=key, sport=SPORTS[key],
                    country=region(SPORTS[key], name, category), tournament=name, start=start.isoformat(), state=state, clock="",
                    status=status.get("description") or state.title(), events=[])
        for side in ("home", "away"):
            team = event.get(side + "Team") or {}
            if not team.get("name"):
                break
            points = event.get(side + "Score") or {}
            game[side] = dict(name=team["name"], short=team.get("nameCode") or team["name"][:3].upper(),
                              badge_id=f"pro:{team.get('id') or team['name']}", logo="",
                              score=None if state == "scheduled" else score(points.get("current", points.get("display"))))
        else:
            if key == "pro_cricket":
                teams = [game[side]["name"] for side in ("home","away")]
                game["tournament"], game["country"] = cricket_label(
                    {"seriesName": name, "country": category}, teams)
                game["innings"] = []
                for side in ("home","away"):
                    innings = (event.get(side+"Score") or {}).get("innings") or {}
                    if not isinstance(innings, dict):
                        continue
                    for part in innings.values():
                        if not isinstance(part, dict) or part.get("score") is None:
                            continue
                        total = str(part["score"])
                        if part.get("wickets") is not None:
                            total += f"/{part['wickets']}"
                        overs = f" ({part['overs']} ov)" if part.get("overs") is not None else ""
                        game[side]["score"] = total
                        game["innings"].append(f"{game[side]['name']} {total}{overs}")
            games.append((state != "live", abs((start - now).total_seconds()), game))
    games.sort(key=lambda row: row[:2])
    return [row[2] for row in games]
