"""Run from the extracted bundle: python -m unittest discover -s tests."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).parents[1] / "custom_components/sports_centre/normalize.py"
spec = importlib.util.spec_from_file_location("normalize", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

def football_event(name="STATUS_IN_PROGRESS", state="in"):
    return {"id":"1","date":"2026-12-26T15:00Z","competitions":[{
        "competitors":[
            {"homeAway":"home","score":"2","team":{"id":"1","shortDisplayName":"Hull City","abbreviation":"HUL"}},
            {"homeAway":"away","score":"1","team":{"id":"2","shortDisplayName":"Derby","abbreviation":"DER"}}
        ],
        "status":{"type":{"name":name,"state":state,"shortDetail":"67'"},"displayClock":"67:00"},
        "details":[{"type":{"id":"70","text":"Goal"},"scoringPlay":True,"clock":{"displayValue":"67'"},"team":{"id":"1"},"athletesInvolved":[{"fullName":"Example Player"}]}]
    }]}

class TestNormalize(unittest.TestCase):
    def test_badge_candidates(self):
        primary = "https://example.org/crest.png"
        alternate = "https://example.org/alternate.png"
        team = {"id": "123", "logo": primary, "logos": [
            None, {"href": primary}, {"href": "http://example.org/badge"}, {"href": alternate}
        ]}
        cdn = "https://a.espncdn.com/i/teamlogos/soccer/500/123.png"
        self.assertEqual(mod.espn_badges(team), [primary, alternate, cdn])
        self.assertEqual(mod.espn_team({"team": {"id": 123}})["logo"], cdn)
        self.assertEqual(mod.espn_badges({"id": "../bad", "logos": None}), [])

    def test_football_branding(self):
        event = football_event()
        event["competitions"][0]["competitors"][0]["team"]["color"] = "ff7700"
        logo = "https://example.org/logo.png"
        payload = {"events": [event], "leagues": [{"logos": [{"href": logo}]}]}
        match = mod.espn_matches(payload, "eng.2")[0]
        self.assertEqual(match["league_logo"], logo)
        self.assertEqual(match["home"]["color"], "ff7700")
        self.assertEqual(match["away"]["color"], "")


    def test_live_football(self):
        m = mod.espn_matches({"events":[football_event()]}, "eng.2")[0]
        self.assertEqual((m["state"], m["home"]["score"], m["away"]["score"]), ("live",2,1))
        self.assertEqual(m["events"][0]["player"],"Example Player")
        self.assertEqual(m["events"][0]["team"],"Hull City")

    def test_scheduled_no_fake_zero(self):
        m = mod.espn_matches({"events":[football_event("STATUS_SCHEDULED","pre")]}, "eng.1")[0]
        self.assertEqual(m["state"],"scheduled")
        self.assertIsNone(m["home"]["score"])

    def test_postponed(self):
        m = mod.espn_matches({"events":[football_event("STATUS_POSTPONED","post")]}, "eng.1")[0]
        self.assertEqual(m["state"],"other")

    def test_nhl(self):
        g = {"id":42,"gameState":"LIVE","startTimeUTC":"2026-12-26T20:00:00Z",
             "homeTeam":{"abbrev":"TOR","score":3,"placeName":{"default":"Toronto"},"commonName":{"default":"Maple Leafs"}},
             "awayTeam":{"abbrev":"BOS","score":2,"placeName":{"default":"Boston"},"commonName":{"default":"Bruins"}},
             "clock":{"timeRemaining":"05:12"},"periodDescriptor":{"number":3,"periodType":"REG"},
             "goals":[{"teamAbbrev":"TOR","name":{"default":"Example Player"},"homeScore":3,"awayScore":2,"timeInPeriod":"14:48","periodDescriptor":{"number":3}}]}
        m = mod.nhl_matches({"games":[g]})[0]
        self.assertEqual(m["status"],"P3 05:12")
        self.assertEqual(m["home"]["name"],"Toronto Maple Leafs")
        self.assertEqual(m["events"][0]["team"],"Toronto Maple Leafs")

    def test_dismissals(self):
        event = football_event()
        game = event["competitions"][0]
        def card(side, player, label):
            return {"type": {"text": label}, "team": {"id": side},
                    "athletesInvolved": [{"id": player}]}
        game["details"] = [card("1", "a", "Red Card"), card("1", "a", "Red Card"),
                           card("1", "b", "Second Yellow Card"), card("2", "c", "Yellow Card")]
        game["competitors"][1]["statistics"] = [{"name": "redCards", "displayValue": "1"}]
        match = mod.espn_matches({"events": [event]}, "eng.1")[0]
        self.assertEqual(match["home"]["red_cards"], 2)
        self.assertEqual(match["away"]["red_cards"], 1)
        self.assertEqual([e["kind"] for e in match["events"]], ["RED CARD", "RED CARD", "YELLOW CARD"])
        previous = {match["id"]: match}
        del game["details"]
        self.assertEqual(mod.espn_matches({"events": [event]}, "eng.1", previous)[0]["home"]["red_cards"], 2)
        game["details"] = []
        self.assertEqual(mod.espn_matches({"events": [event]}, "eng.1", previous)[0]["home"]["red_cards"], 0)
        game["status"]["type"]["state"] = "post"
        self.assertNotIn("red_cards", mod.espn_matches({"events": [event]}, "eng.1")[0]["home"])

    def test_nhl_situations(self):
        game = {"id": 1, "gameState": "LIVE", "homeTeam": {"abbrev": "TOR"},
                "awayTeam": {"abbrev": "BOS"}, "clock": {"running": True},
                "situation": {"homeTeam": {"strength": 5, "situationDescriptions": ["PP"]},
                              "awayTeam": {"strength": 3}, "timeRemaining": "01:24"}}
        def current():
            return mod.nhl_matches({"games": [game]})[0]
        m = current()
        self.assertEqual((m["strength"], m["pp_seconds"], m["pp_running"]), ("5v3", 84, True))
        self.assertEqual(m["away"]["indicators"], ["PK"])
        game["clock"]["running"] = False
        self.assertFalse(current()["pp_running"])
        game["situation"] = {"homeTeam": {"strength": 6, "situationDescriptions": ["EN"]},
                             "awayTeam": {"strength": 5, "situationDescriptions": ["Delayed Penalty"]}}
        m = current()
        self.assertEqual(m["home"]["indicators"], ["EN"])
        self.assertEqual(m["away"]["indicators"], ["DP"])
        self.assertNotIn("pp_seconds", m)
        game["situation"] = {k: {"strength": 4} for k in ("homeTeam","awayTeam")}
        self.assertEqual(current()["strength"], "4v4")
        game["clock"]["inIntermission"] = True
        self.assertNotIn("strength", current())
        game["clock"] = {}
        game["gameState"] = "OFF"
        self.assertNotIn("strength", current())

    def test_extra_sports(self):
        for league, sport, status in (("nba", "basketball", "4:10 - 4th"),
                                      ("wnba", "basketball", "Halftime"),
                                      ("nfl", "american_football", "8:00 - 2nd"),
                                      ("mlb", "baseball", "Top 7th")):
            with self.subTest(league=league):
                event = football_event()
                game = event["competitions"][0]
                game["status"]["type"]["shortDetail"] = status
                game["competitors"][0]["score"] = "112"
                game["competitors"].reverse()
                m = mod.espn_matches({"events": [event]}, league, sport=sport)[0]
                self.assertEqual((m["sport"], m["status"], m["home"]["score"]), (sport, status, 112))
                self.assertEqual(m["home"]["badge_id"], league + ":1")
                self.assertFalse(m["home"]["logo"])
                self.assertNotIn("red_cards", m["home"])
                self.assertEqual(m["events"], [])

    def test_empty(self):
        self.assertEqual(mod.espn_matches({"events":[]}, "eng.1"),[])
        self.assertEqual(mod.nhl_matches({"games":[]}),[])

if __name__ == "__main__":
    unittest.main()
