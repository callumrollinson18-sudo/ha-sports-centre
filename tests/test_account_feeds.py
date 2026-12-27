"""Account scoreboard fixtures, with no live credentials or Home Assistant required."""
import importlib.util
from pathlib import Path
import sys
from types import ModuleType
import unittest


def load():
    package = ModuleType("sports_test")
    package.__path__ = [str(Path(__file__).parents[1] / "custom_components/sports_centre")]
    sys.modules[package.__name__] = package
    return importlib.import_module("sports_test.account_feeds")


feeds = load()


class TestAccountFeeds(unittest.TestCase):
    def test_cricket(self):
        item = {"teams": ["England", "Australia"], "id": "test", "matchStarted": True,
                "status": "Day 3", "dateTimeGMT": "2026-05-05T12:00:00",
                "score": [{"inning": "Australia Inning 1", "r": 300, "w": 10, "o": 82.3},
                          {"inning": "England Inning 1", "r": 250, "w": 10},
                          {"inning": "Australia Inning 2", "r": 61, "w": 0, "o": 11.5}]}
        payload = {"status": "success", "data": [item]}
        match = feeds.cricket_matches(payload)[0]
        self.assertEqual(match["away"]["score"], "61/0")
        self.assertEqual(match["home"]["score"], "250/10")
        self.assertEqual(len(match["innings"]), 3)
        self.assertIn("11.5 ov", match["innings"][-1])
        self.assertTrue(match["start"].endswith("+00:00"))
        item["matchEnded"] = True
        self.assertEqual(feeds.cricket_matches(payload)[0]["state"], "final")

    def test_rugby(self):
        game = {"id": 1, "league": {"name": "Six Nations"}, "status": {"short": "NS"},
                "date": "2026-01-01T14:00:00Z", "scores": {"home": 0, "away": 7},
                "teams": {"home": {"name": "England"}, "away": {"name": "France"}}}
        def match():
            return feeds.rugby_matches({"response": [game], "errors": []})[0]
        self.assertIsNone(match()["home"]["score"])
        game["status"]["short"] = "HT"
        self.assertEqual(match()["state"], "live")
        self.assertEqual(match()["away"]["score"], 7)
        self.assertEqual(match()["tournament"], "Six Nations")
        game["status"]["short"] = "FT"
        self.assertEqual(match()["state"], "final")

    def test_api_errors(self):
        with self.assertRaises(ValueError):
            feeds.cricket_matches({"status": "failure", "data": []})
        with self.assertRaises(ValueError):
            feeds.rugby_matches({"errors": {"key": "invalid"}, "response": []})


api = importlib.import_module("sports_test.api_sports")


class ApiSportsTests(unittest.TestCase):
    def test_team_scores(self):
        for service, metric in [("nba", "points"), ("nfl", "total"), ("baseball", "total"),
                                ("basketball", "total"), ("afl", "score"), ("hockey", None),
                                ("handball", None), ("volleyball", None), ("football", None)]:
            with self.subTest(service=service):
                away = "visitors" if service == "nba" else "away"
                info = {"id": 1, "status": {"short": 2 if service == "nba" else "LIVE"}}
                row = {"teams": {"home": {"name": "A"}, away: {"name": "B"}},
                       "goals" if service == "football" else "scores":
                           {"home": {metric: 0} if metric else 0, away: {metric: 2} if metric else 2},
                       "periods": {"first": {"home": 19, "away": 25}}}
                if service in ("football", "nfl"):
                    row["fixture" if service == "football" else "game"] = info
                else:
                    row.update(info)
                game, = api.games("api_" + service, [row])
                self.assertEqual((game["home"]["score"], game["away"]["score"], game["state"]), (0, 2, "live"))
                if service == "volleyball":
                    self.assertEqual(game["lines"], ["Sets · 19–25"])

    def test_mma(self):
        fight = {"id": 7, "status": "Finished", "fighters": {
            "first": {"name": "A"}, "second": {"name": "B", "winner": True}}, "result": {"method": "KO"}}
        self.assertEqual(api.games("api_mma", [fight])[0]["lines"], ["Winner · B", "KO"])

    def test_f1(self):
        race = {"competition": {"name": "British GP"}, "date": "2026-07-04T12:00:00Z",
                "type": "Qualifying", "status": "Completed", "id": 25}
        lines, results = api.weekend([race], api.datetime(2026, 7, 5, tzinfo=api.timezone.utc))
        self.assertEqual(results, [race])
        self.assertIn("Qualifying", lines[1])
        self.assertEqual(api.ranking([{"driver": {"name": "A"}, "position": 1, "points": 0}], "driver"), ["1. A · 0"])

    def test_rugby_codes(self):
        for name in ("Super League", "Championship", "League One", "Challenge Cup",
                     "NRL", "State of Origin", "Rugby League World Cup"):
            self.assertTrue(api.is_league({"country":{"name":"England"}, "league":{"name":name}}))
        for name in ("Six Nations", "EPCR Challenge Cup", "United Rugby Championship", "RFU Championship"):
            self.assertFalse(api.is_league({"country":{"name":"England"}, "league":{"name":name}}))

    def test_safe_rejections(self):
        for message, expected in [("subscription", "Plan"), ("quota", "limit"),
                                  ("season", "season"), ("api key", "key")]:
            reason = str(api.rejection({message:"example-secret"}))
            self.assertIn(expected, reason)
            self.assertNotIn("example-secret", reason)

    def test_pro_cricket_and_regions(self):
        pro = importlib.import_module("sports_test.pro")
        event = {"id": 123, "tournament": "Indian Premier League",
                 "homeTeam":{"name":"Home"}, "awayTeam":{"name":"Away"},
                 "startTimestamp":1792798200,"status":{"type":"inprogress"},
                 "awayScore":{"current":248, "innings":{"inning1":{"score":248,"wickets":2,"overs":41.3}}}}
        game, = pro.matches("pro_cricket", [event], api.datetime.now(api.timezone.utc))
        self.assertEqual(game["innings"], ["Away 248/2 (41.3 ov)"])
        self.assertEqual(game["country"], "India")
        self.assertEqual(feeds.cricket_label({}, ["India","England"])[1], "International")
        self.assertEqual(feeds.cricket_label({}, ["Home","Away"])[1], "")
        self.assertEqual(api.region("football", "Premier League", "England"), "England")
