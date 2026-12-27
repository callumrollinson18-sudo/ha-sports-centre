"""Sports Centre."""
from pathlib import Path
from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service import async_register_admin_service
from .badges import BadgeCache
from .badge_view import BadgeView
from .const import DOMAIN, VERSION
from .coordinator import SportsCoordinator

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
STATIC_URL = f"/{DOMAIN}"
STATIC_DIR = Path(__file__).parent / "www"
SCRIPT_URL = f"{STATIC_URL}/sports-centre-card.js?v={VERSION}"

async def async_setup(hass, config):
    """Serve the bundled card once per Home Assistant run."""
    await hass.http.async_register_static_paths([
        StaticPathConfig(STATIC_URL, str(STATIC_DIR), False)
    ])
    cache = BadgeCache(hass.config.path("sports_centre_badges.sqlite3"),
                       async_get_clientsession(hass))
    hass.data[DOMAIN] = {"badges": cache}
    hass.http.register_view(BadgeView(cache))

    async def refresh_badges(call):
        coordinator = hass.data[DOMAIN].get("coordinator")
        if coordinator:
            coordinator.schedule_badges(force=True)

    async_register_admin_service(hass, DOMAIN, "refresh_badges", refresh_badges)
    return True

async def async_setup_entry(hass, entry):
    """Set up the coordinator and load the card automatically."""
    coordinator = SportsCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    hass.data[DOMAIN]['coordinator'] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    add_extra_js_url(hass, SCRIPT_URL)
    return True

async def async_unload_entry(hass, entry):
    """Unload the integration and its frontend resource."""
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop('coordinator', None)
        remove_extra_js_url(hass, SCRIPT_URL)
        return True
    return False


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
