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

    def test_empty(self):
        self.assertEqual(mod.espn_matches({"events":[]}, "eng.1"),[])
        self.assertEqual(mod.nhl_matches({"games":[]}),[])

if __name__ == "__main__":
    unittest.main()
