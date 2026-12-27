"""Competition geography, independent of team nationality and venue."""
import re

REGIONS = {
    "rugby_league": {"nrl":"Australia & New Zealand", "super league":"England & France",
                     "state of origin":"Australia", "betfred super league":"England & France"},
    "rugby_union": {"six nations":"Europe", "rugby world cup":"International",
                    "united rugby championship":"Europe & South Africa",
                    "super rugby pacific":"Oceania", "the rugby championship":"International", "rugby championship":"International"},
}
CRICKET = {
    "Indian Premier League":"India", "Big Bash League":"Australia", "The Hundred":"England & Wales",
    "County Championship":"England & Wales", "T20 Blast":"England & Wales", "Sheffield Shield":"Australia",
    "Caribbean Premier League":"Caribbean", "Pakistan Super League":"Pakistan", "SA20":"South Africa",
    "Bangladesh Premier League":"Bangladesh", "Ranji Trophy":"India", "Major League Cricket":"USA",
    "IPL":"India", "BBL":"Australia", "PSL":"Pakistan", "World Cup":"International",
}
NATIONS = {"england","india","australia","new zealand","west indies","south africa","sri lanka",
           "pakistan","bangladesh","ireland","scotland","afghanistan","zimbabwe","netherlands","nepal"}


def region(sport, name, country):
    if isinstance(country, dict):
        country = country.get("name")
    country = country.strip() if isinstance(country, str) else ""
    if country.lower() in ("world", "international", "worldwide"):
        country = "International"
    if sport == "rugby_league" and country not in ("", "International", "England", "France", "Australia", "New Zealand"):
        return country
    return REGIONS.get(sport, {}).get(str(name).casefold(), country)


def cricket_label(item, teams):
    title = item.get("seriesName") or item.get("series") or ""
    if isinstance(title, dict):
        title = title.get("name") or ""
    text = str(title or item.get("name") or "")
    for name, location in CRICKET.items():
        if re.search(r"\b" + re.escape(name) + r"\b", text, re.I):
            return title or name, location
    if "one day cup" in text.casefold() and all(team.casefold() in {
            "new south wales","queensland","south australia","tasmania","victoria","western australia"
    } for team in teams):
        return title or "One Day Cup", "Australia"
    if all(team.casefold() in NATIONS for team in teams):
        return title or "Cricket", "International"
    return title or "Cricket", region("cricket", title, item.get("country"))
