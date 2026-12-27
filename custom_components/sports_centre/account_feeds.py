"""Normalise account-based feeds without passing provider credentials to entities."""
from datetime import datetime, timezone
import re

from .normalize import score
from .regions import cricket_label


def timestamp(value):
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(str(value))
    except ValueError:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def cricket_matches(payload):
    if payload.get("status") != "success" or not isinstance(payload.get("data"), list):
        raise ValueError("CricketData rejected request")
    matches = []
    for item in payload["data"]:
        names = item.get("teams") or []
        if len(names) != 2 or not all(isinstance(n, str) and n for n in names) or not item.get("id"):
            continue
        state = "final" if item.get("matchEnded") else "live" if item.get("matchStarted") else "scheduled"
        info = {t.get("name"): t for t in item.get("teamInfo") or [] if isinstance(t, dict)}
        teams = {}
        for name in names:
            meta = info.get(name, {})
            teams[name.casefold()] = {"name": name, "short": meta.get("shortname") or name[:3].upper(),
                                      "logo": meta.get("img") or "", "score": None}
        if len(teams) != 2:
            continue
        innings = []
        for part in item.get("score") or []:
            label = str(part.get("inning") or "")
            batting = re.split(r"\s+innings?\b", label, flags=re.I)[0].strip()
            runs = score(part.get("r"))
            wickets = score(part.get("w"))
            if runs is None or state == "scheduled":
                continue
            total = str(runs) if wickets is None else f"{runs}/{wickets}"
            overs = f" ({part['o']} ov)" if part.get("o") is not None else ""
            innings.append(f"{batting or label} {total}{overs}")
            # Never assign by array position. The away team can bat first.
            if batting.casefold() in teams:
                teams[batting.casefold()]["score"] = total
        home, away = teams.values()
        tournament, country = cricket_label(item, names)
        matches.append({"id": "cricket:"+str(item["id"]), "sport":"cricket", "league":"cricket",
                        "tournament":tournament, "country":country,
                        "start":timestamp(item.get("dateTimeGMT")), "state":state,
                        "status":item.get("status") or state.title(), "clock":"",
                        "home":home, "away":away, "innings":innings, "events":[]})
    return matches


def rugby_matches(payload):
    if payload.get("errors") or not isinstance(payload.get("response"), list):
        raise ValueError("API-Sports rejected request")
    matches = []
    for game in payload["response"]:
        teams = game.get("teams") or {}
        if not game.get("id") or not all((teams.get(side) or {}).get("name") for side in ("home","away")):
            continue
        status = game.get("status") or {}
        code = status.get("short")
        state = "other"
        if code in ("NS", "TBD"):
            state = "scheduled"
        elif code in ("1H","2H","HT","ET","BT","P","LIVE"):
            state = "live"
        elif code in ("FT","AET","PEN","AWD","WO"):
            state = "final"
        league = game.get("league") or {}
        match = {"id": "rugby:"+str(game["id"]), "sport":"rugby_union", "league":"rugby",
                 "start":timestamp(game.get("date")), "state":state, "clock":"",
                 "status":code or status.get("long") or state.title(),
                 "country":game.get("country") or league.get("country"),
                 "tournament":league.get("name") or "", "events":[]}
        for side in ("home","away"):
            team = teams[side]
            points = score((game.get("scores") or {}).get(side))
            match[side] = {"name":team["name"], "short":team["name"][:3].upper(),
                           "badge_id":str(team.get("id") or ""), "logo":team.get("logo") or "",
                           "score":None if state == "scheduled" else points}
        matches.append(match)
    return matches
