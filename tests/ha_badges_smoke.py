"""Run with PYTHONPATH=. under Home Assistant Core 2025.1.4."""
import asyncio
from tempfile import TemporaryDirectory
from types import MappingProxyType
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from custom_components import sports_centre as sc
from custom_components.sports_centre.badges import PREFIX
from custom_components.sports_centre.badge_view import BadgeView
from custom_components.sports_centre.sensor import SportsSensor
from custom_components.sports_centre.config_flow import SportsOptionsFlow, SportsCentreConfigFlow


async def main():
    with TemporaryDirectory() as directory:
        hass = HomeAssistant(directory)
        hass.http = Mock()
        hass.http.async_register_static_paths = AsyncMock()
        entry = ConfigEntry(domain=sc.DOMAIN, title="Sports Centre", data={"leagues": ["eng.5"], "news": False},
                            options={}, unique_id=sc.DOMAIN, source="user", version=1, minor_version=1,
                            discovery_keys=MappingProxyType({}))
        with patch.object(sc, "async_get_clientsession"), patch.object(sc.coordinator, "async_get_clientsession"):
            await sc.async_setup(hass, {})
            coordinator = sc.SportsCoordinator(hass, entry)
        hass.data[sc.DOMAIN]["coordinator"] = coordinator
        cache = coordinator.badges
        # An existing installation keeps its choices until Configure is saved.
        flow = SportsOptionsFlow()
        flow.hass = hass
        flow.handler = entry.entry_id
        hass.config_entries = Mock()
        hass.config_entries.async_get_known_entry.return_value = entry
        form = await flow.async_step_init()
        assert form["data_schema"]({})["leagues"] == ["eng.5"]
        invalid = await flow.async_step_init({"leagues": [], "news": False})
        assert invalid["errors"] == {"leagues": "empty"}
        selected = ["nba", "wnba", "nfl", "mlb"]
        submission = form["data_schema"]({"leagues": selected, "news": True})
        options = (await flow.async_step_init(submission))["data"]
        assert options["leagues"] == selected
        schema = SportsCentreConfigFlow._schema({})
        assert not set(selected).intersection(schema({})["leagues"])
        assert schema({"leagues": selected})["leagues"] == selected
        requested = {"leagues": [], "api_services": ["rugby"], "cricket": True, "news": True}
        errors = (await flow.async_step_init(dict(requested)))["errors"]
        assert errors == {"cricapi_key": "need_cricket", "rugby_key": "need_rugby"}
        keys = {"cricapi_key": "example-cricket", "rugby_key": "example-rugby"}
        submitted = schema({**requested, **keys})
        setup = SportsCentreConfigFlow()
        setup.async_set_unique_id = AsyncMock()
        setup._abort_if_unique_id_configured = Mock()
        setup.hass = hass
        setup.context = {"source": "user"}
        created = await setup.async_step_user(submitted)
        assert created["options"] == keys and created["data"] == {"leagues":["rugby","cricket"], "news":True}
        saved = (await flow.async_step_init(submitted))["data"]
        hass.config_entries.async_get_known_entry.return_value = Mock(data=entry.data, options=saved)
        assert (await flow.async_step_init(dict(requested)))["data"] == saved
        switched = (await flow.async_step_init(schema({"leagues":[], "api_services":["api_hockey"]})))["data"]
        assert switched["rugby_key"] == keys["rugby_key"] and "cricapi_key" not in switched
        removed = (await flow.async_step_init({"leagues":["nhl"], "news":False}))["data"]
        assert not keys.keys() & removed.keys()
        session = Mock()
        response = AsyncMock(status=200, headers={"x-ratelimit-requests-remaining":"9"})
        session.get.return_value.__aenter__ = AsyncMock(return_value=response)
        session.get.return_value.__aexit__ = AsyncMock(return_value=False)
        with patch.object(sc.coordinator, "async_get_clientsession", return_value=session):
            account = sc.SportsCoordinator(hass, Mock(data=entry.data, options=saved))
        assert account.keys == ["rugby", "cricket"]
        for sport, body in [("rugby", {"response":[]}), ("cricket", {"data":[], "status":"success"})]:
            response.json.return_value = body
            await account._refresh_key(sport)
            assert not account.cache[sport]["stale"]
            assert account.next_due[sport] - sc.coordinator.monotonic() > 1790
            kwargs = session.get.call_args.kwargs
            assert kwargs["allow_redirects"] is False
            if sport == "rugby":
                assert kwargs["headers"]["x-apisports-key"] == keys["rugby_key"]
            else:
                assert kwargs["params"]["apikey"] == keys["cricapi_key"]
        assert account.cache["rugby"]["quota"]["remaining"] == 9
        response.headers["x-ratelimit-requests-remaining"] = "0"
        response.json.return_value = {"response":[]}
        await account._refresh_key("rugby")
        calls = session.get.call_count
        await account._refresh_key("rugby")
        assert session.get.call_count == calls
        response.json.side_effect = ValueError("example-cricket")
        with patch.object(sc.coordinator._LOGGER, "warning") as warning:
            await account._refresh_key("cricket")
            assert "example-cricket" not in str(warning.call_args)
        assert "example-cricket" not in str(account.cache)
        assert account.cache["cricket"]["stale"]
        assert account.next_due["cricket"] - sc.coordinator.monotonic() > 3590
        configured = Mock(data=entry.data, options=options)
        with patch.object(sc.coordinator, "async_get_clientsession"):
            multi = sc.SportsCoordinator(hass, configured)
        assert multi.keys == selected + ["news"]
        multi.data = {}
        for key in multi.keys:
            attrs = SportsSensor(multi, entry.entry_id, key).extra_state_attributes
            assert list(attrs["selected_competitions"]) == selected
            assert attrs["selected_competitions"]["wnba"]["sport"] == "basketball"
        multi._get = AsyncMock(return_value={"events": []})
        for key in selected:
            await multi._refresh_key(key)
            assert multi.cache[key]["matches"] == [] and not multi.cache[key]["stale"]
        paths = ["basketball/nba", "basketball/wnba", "football/nfl", "baseball/mlb"]
        assert [c.args[0] for c in multi._get.await_args_list] == [
            f"{sc.coordinator.ESPN}/{path}/scoreboard" for path in paths]
        multi._get = AsyncMock(return_value={"articles": [{"headline": "Example"}]})
        news, errors = await multi._news()
        assert not errors and len(news) == 4
        assert {n["sport"] for n in news} == {"basketball", "american_football", "baseball"}
        hass.config_entries.async_reload = AsyncMock()
        await sc._reload(hass, entry)
        hass.config_entries.async_reload.assert_awaited_once_with(entry.entry_id)
        raw = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="10"/></svg>'
        cache._get = AsyncMock(return_value=raw)
        team = {"name": "Tamworth", "logo": "https://a.espncdn.com/example.png", "score": 1}
        coordinator._football = AsyncMock(return_value=[{
            "sport": "football", "league": "eng.5", "id": "1", "state": "live",
            "home": team, "away": dict(team, name="Kidderminster"), "events": []}])
        await coordinator.async_refresh()
        await coordinator.badge_task
        logo = coordinator.data["eng.5"]["matches"][0]["home"]["logo"]
        assert logo.startswith(PREFIX)
        response = await BadgeView(cache).get(None, logo.removeprefix(PREFIX))
        assert response.body == raw and "immutable" in response.headers["Cache-Control"]
        assert cache._get.await_count == 2
        await hass.services.async_call(sc.DOMAIN, "refresh_badges", {}, blocking=True)
        await coordinator.badge_task
        assert cache._get.await_count == 4
        print("HA coordinator, badge view, options form and admin action passed")


asyncio.run(main())
