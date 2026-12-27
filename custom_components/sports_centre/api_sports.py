"""Convert API-Sports responses to small, credential-free dashboard records."""
from datetime import datetime, timezone

from .account_feeds import timestamp, rugby_matches
from .const import SPORTS
from .normalize import score
from .regions import region


def state_for(code):
    if code in "NS TBD SCHEDULED NOT_STARTED".split():
        return "scheduled"
    if code in "FT AET AP AOT AO PEN POST_OT AWD WO FINAL FINISHED COMPLETED FT_PEN".split():
        return "final"
    if code in "LIVE IN_PLAY IN_PROGRESS 1H 2H HT ET BT P OT PT QT Q1 Q2 Q3 Q4 P1 P2 P3 P4 P5 1P 2P 3P 1Q 2Q 3Q 4Q 1S 2S 3S 4S 5S S1 S2 S3 S4 S5 SO INT INTR R1 R2 R3 R4 R5".split() or (code.startswith("IN") and code[2:].isdigit()):
        return "live"
    return "other"


def games(key, rows):
    if key in ("rugby", "rugby_league"):
        matches = rugby_matches({"response": [r for r in rows if is_league(r) == (key == "rugby_league")]})
        for match in matches:
            match.update(sport=SPORTS[key], league=key, country=region(SPORTS[key], match["tournament"], match["country"]))
        return matches
    matches = []
    for row in rows:
        game = row.get("fixture") or row.get("game") or row
        teams = row.get("teams") or row.get("fighters") or {}
        home = teams.get("home") or teams.get("first")
        away = teams.get("away") or teams.get("visitors") or teams.get("second")
        if not game.get("id") or not all(t and t.get("name") for t in (home, away)):
            continue
        date = game.get("date")
        if isinstance(date, dict):
            date = date.get("start") or f"{date.get('date')}T{date.get('time') or '00:00'}"
        start = timestamp(date)
        if game.get("timestamp"):
            start = datetime.fromtimestamp(int(game["timestamp"]), timezone.utc).isoformat()
        status = game.get("status") or {}
        if isinstance(status, str):
            status = {"long": status}
        code = str(status.get("short") or status.get("long") or "").upper().replace(" ", "_")
        if key == "api_nba":
            code = {"1": "NS", "2": "LIVE", "3": "FT"}.get(code, code)
        state = state_for(code)
        if key == "api_nba" and state == "live":
            period = (row.get("periods") or {}).get("current")
            if period:
                code = f"Q{period}"
        league = row.get("league")
        title = league.get("name") if isinstance(league, dict) else league
        clock = status.get("clock") or status.get("timer") or ""
        if status.get("elapsed") is not None:
            clock = f"{status['elapsed']}'"
        if key == "api_nba" and clock:
            clock = f"{code} {clock}"
        match = dict(id=f"{key}:{game['id']}", sport=SPORTS[key], league=key,
                     start=start, state=state, status=code, clock=str(clock),
                     country=region(SPORTS[key], title, row.get("country") or (league.get("country") if isinstance(league, dict) else "")),
                     tournament=str(title or row.get("category") or ""), events=[], lines=[])
        scores = row.get("goals") or row.get("scores") or {}
        for side, team in (("home", home), ("away", away)):
            value = scores.get("visitors" if side == "away" and "visitors" in scores else side)
            if isinstance(value, dict):
                value = next((value[k] for k in ("total", "points", "score", "runs") if value.get(k) is not None), None)
            match[side] = dict(name=team["name"], short=team.get("code") or team["name"][:3].upper(),
                               logo=team.get("logo") or "", badge_id=f"{key}:{team.get('id') or team['name']}",
                               score=None if state == "scheduled" else score(value))
            if key == "api_mma" and team.get("winner") is True:
                match["lines"].append(f"Winner · {team['name']}")
        if key == "api_mma" and row.get("result"):
            result = row["result"]
            method = result.get("method") if isinstance(result, dict) else result
            if method:
                match["lines"].append(str(method))
        if key == "api_volleyball":
            periods = row.get("periods") or row.get("sets") or {}
            sets = [f"{v['home']}–{v['away']}" for v in periods.values()
                    if isinstance(v, dict) and v.get("home") is not None and v.get("away") is not None]
            if sets:
                match["lines"].append("Sets · " + " / ".join(sets))
        matches.append(match)
    return matches


def statistics(rows):
    stats = {r["team"]["name"]: {v["type"]: v.get("value") for v in r["statistics"]} for r in rows}
    return stats


def weekend(rows, now):
    """Choose the next race weekend or the most recently completed one."""
    races = sorted((r for r in rows if timestamp(r.get("date"))), key=lambda r: timestamp(r["date"]))
    if not races:
        return [], []
    anchor = next((r for r in races if timestamp(r["date"]) >= now.isoformat()), races[-1])
    name = anchor["competition"]["name"]
    lines = [name]
    results = []
    for r in races:
        kind = r["type"]
        status = r.get("status", "")
        if r["competition"]["name"] == name:
            lines.append(f"{timestamp(r['date'])[:16].replace('T', ' ')} UTC · {kind} · {status}")
        if kind.lower() in ("race", "qualifying", "qualification") and status.lower() in ("completed", "finished"):
            results.append(r)
    return lines, results[-2:]


def ranking(rows, field):
    lines = []
    for row in rows[:10]:
        name = (row.get(field) or {}).get("name")
        if name:
            value = row.get("time") or row.get("points")
            suffix = f" · {value}" if value is not None else ""
            lines.append(f"{row.get('position') or '–'}. {name}{suffix}")
    return lines


class FeedError(ValueError):
    """Only fixed, non-sensitive messages may be shown to users."""


def rejection(errors):
    message = str(errors).lower()
    for tokens, reason in (
        (("quota", "request limit", "rate limit", "too many", "requests per"), "Request limit reached"),
        (("subscription", "plan", "access to", "not subscribed"), "Plan restricts access"),
        (("api key", "token", "api-key", "apisports-key"), "API key rejected"),
        (("season", "parameter", "date", "league"), "Date, season or league rejected"),
    ):
        if any(t in message for t in tokens):
            return FeedError(reason)
    return FeedError("Provider rejected request")


def is_league(row):
    """Prefer explicit code hints over ambiguous competition names."""
    import re
    league = row.get("league") or {}
    code = str(league.get("code") or league.get("sport") or row.get("sport") or "").lower()
    name = str(league.get("name") or "").lower()
    if "union" in code or "union" in name or "epcr" in name or "european rugby" in name:
        return False
    if "rugby league" in code or "rugby_league" in code:
        return True
    if re.search(r"\b(nrlw?|rfl|nsw cup|queensland cup|state of origin|rugby league|super league|four nations)\b", name):
        return True
    country = (row.get("country") or {}).get("name", "")
    return country in ("England", "United Kingdom", "Great Britain") and name in (
        "championship", "league one", "league 1", "challenge cup")


def jolpica_weekend(payload, now):
    races = payload["MRData"]["RaceTable"]["Races"]
    if not races:
        raise FeedError("No races published")
    race = next((r for r in races if r["date"] >= now.date().isoformat()), races[-1])
    lines = [race["raceName"]]
    sessions = []
    for key, label in (("FirstPractice", "Practice 1"), ("SecondPractice", "Practice 2"),
                       ("ThirdPractice", "Practice 3"), ("SprintQualifying", "Sprint qualifying"),
                       ("Sprint", "Sprint"), ("Qualifying", "Qualifying"), ("Race", "Race")):
        item = race if key == "Race" else race.get(key)
        if item and item.get("date"):
            time = " " + item["time"][:5] + " UTC" if item.get("time") else ""
            sessions.append(f"{item['date']}{time} · {label}")
    return lines + sorted(sessions)


def jolpica_table(payload, kind):
    tables = payload["MRData"]["StandingsTable"]["StandingsLists"]
    if not tables:
        return []
    lines = []
    for row in tables[0][kind + "Standings"][:10]:
        team = row[kind]
        name = team["familyName"] if kind == "Driver" else team["name"]
        lines.append(f"{row['position']}. {name} · {row['points']} pts")
    return lines
