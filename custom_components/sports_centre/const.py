DOMAIN = "sports_centre"
VERSION = "1.1.0"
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

ACCOUNT_FEEDS = {"cricket": "cricapi_key", "rugby": "rugby_key"}
