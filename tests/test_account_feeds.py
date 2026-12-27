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
