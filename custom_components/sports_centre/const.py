DOMAIN = "sports_centre"
VERSION = "1.2.0"
FOOTBALL = {
    "eng.1": "Premier League",
    "eng.2": "Championship",
    "eng.3": "League One",
    "eng.4": "League Two",
    "eng.5": "National League",
    "eng.fa": "FA Cup",
    "eng.league_cup": "Carabao Cup",
    "uefa.champions": "Champions League",
    "uefa.europa": "Europa League",
}
DEFAULT_LEAGUES = (*FOOTBALL, "nhl")
# The API uses "football" for gridiron and "soccer" for association football.
EXTRA_LEAGUES = {
    "nba": ("basketball", "basketball", "NBA"),
    "wnba": ("basketball", "basketball", "WNBA"),
    "nfl": ("american_football", "football", "NFL"),
    "mlb": ("baseball", "baseball", "MLB"),
}
SPORT_NAMES = {"football": "Football", "nhl": "Ice hockey", "basketball": "Basketball",
               "american_football": "American football", "baseball": "Baseball",
               "cricket": "Cricket", "rugby_union": "Rugby union"}
LEAGUES = {**FOOTBALL, "nhl": "NHL", **{k: v[2] for k, v in EXTRA_LEAGUES.items()},
           "cricket": "Current matches", "rugby": "Today's matches"}
SPORTS = {**dict.fromkeys(FOOTBALL, "football"), "nhl": "nhl",
          **{k: v[0] for k, v in EXTRA_LEAGUES.items()},
          "cricket": "cricket", "rugby": "rugby_union"}
CONF_LEAGUES = "leagues"
CONF_NEWS = "news"

# Display name, dashboard sport, API host prefix and schedule resource.
API_SERVICES = {
    "api_football": ("Football", "football", "v3.football", "fixtures"),
    "api_afl": ("AFL", "afl", "v1.afl", "games"),
    "api_baseball": ("Baseball", "baseball", "v1.baseball", "games"),
    "api_basketball": ("Basketball", "basketball", "v1.basketball", "games"),
    "api_f1": ("Formula 1", "f1", "v1.formula-1", "races"),
    "api_handball": ("Handball", "handball", "v1.handball", "games"),
    "api_hockey": ("Ice hockey", "nhl", "v1.hockey", "games"),
    "api_mma": ("MMA", "mma", "v1.mma", "fights"),
    "api_nba": ("NBA", "basketball", "v2.nba", "games"),
    "api_nfl": ("NFL", "american_football", "v1.american-football", "games"),
    "rugby": ("Rugby", "rugby_union", "v1.rugby", "games"),
    "api_volleyball": ("Volleyball", "volleyball", "v1.volleyball", "games"),
}
for key, (label, sport, _, _) in API_SERVICES.items():
    SPORTS[key] = sport
    SPORT_NAMES.setdefault(sport, label)
    LEAGUES[key] = f"{label} · API-Sports"

# Retain the original storage field so existing installations keep their key.
ACCOUNT_FEEDS = {"cricket": "cricapi_key", **dict.fromkeys(API_SERVICES, "rugby_key")}
