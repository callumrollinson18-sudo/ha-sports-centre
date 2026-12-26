"""Sports Centre configuration."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import config_validation as cv, selector
from homeassistant.core import callback
from .const import DOMAIN, LEAGUES, CONF_LEAGUES, CONF_NEWS

class SportsCentreConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BadgeOptionsFlow()

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            if not user_input[CONF_LEAGUES]:
                return self.async_show_form(
                    step_id="user", data_schema=self._schema(user_input), errors={CONF_LEAGUES: "empty"}
                )
            return self.async_create_entry(title="Sports Centre", data=user_input)
        return self.async_show_form(step_id="user", data_schema=self._schema({}))

    @staticmethod
    def _schema(values):
        return vol.Schema({
            vol.Required(CONF_LEAGUES, default=values.get(CONF_LEAGUES, list(LEAGUES))): cv.multi_select(LEAGUES),
            vol.Required(CONF_NEWS, default=values.get(CONF_NEWS, True)): bool,
        })


class BadgeOptionsFlow(config_entries.OptionsFlow):
    """Optional fallback provider for missing team artwork."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            key = user_input.get("sportsdb_key", "").strip()
            options = dict(self.config_entry.options)
            if user_input.get("remove_key"):
                options.pop("sportsdb_key", None)
            elif key:
                options["sportsdb_key"] = key
            return self.async_create_entry(title="", data=options)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional("sportsdb_key"): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Optional("remove_key", default=False): bool,
        }))
