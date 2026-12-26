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
from custom_components.sports_centre.config_flow import BadgeOptionsFlow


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
        form = await BadgeOptionsFlow().async_step_init()
        assert form["step_id"] == "init"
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
