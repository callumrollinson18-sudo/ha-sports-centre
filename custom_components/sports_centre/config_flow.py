"""Sports Centre configuration."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.core import callback
from .const import (DOMAIN, LEAGUES, CONF_LEAGUES, CONF_NEWS, DEFAULT_LEAGUES,
                    SPORTS, SPORT_NAMES, ACCOUNT_FEEDS)


def password():
    return selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))


def fields(values):
    choices = []
    for key, label in LEAGUES.items():
        suffix = " (API key required)" if key in ACCOUNT_FEEDS else ""
        choices.append({"value": key, "label": f"{SPORT_NAMES[SPORTS[key]]} · {label}{suffix}"})
    return {
        vol.Required(CONF_LEAGUES, default=list(values.get(CONF_LEAGUES, DEFAULT_LEAGUES))):
            selector.SelectSelector(selector.SelectSelectorConfig(
                options=choices, multiple=True, mode=selector.SelectSelectorMode.LIST)),
        vol.Required(CONF_NEWS, default=values.get(CONF_NEWS, True)): bool,
        vol.Optional("cricapi_key"): password(),
        vol.Optional("rugby_key"): password(),
        vol.Optional("sportsdb_key"): password(),
    }


def credentials(submission, saved):
    """Blank masked inputs retain stored keys. Deselecting a feed deletes its key."""
    selected = submission[CONF_LEAGUES]
    errors = {} if selected else {CONF_LEAGUES: "empty"}
    options = dict(saved)
    for feed, field in ACCOUNT_FEEDS.items():
        if feed not in selected:
            options.pop(field, None)
            continue
        value = (submission.get(field) or "").strip() or saved.get(field)
        if not value or not value.isascii() or not value.isprintable():
            errors[field] = "need_" + feed
        else:
            options[field] = value
    key = (submission.get("sportsdb_key") or "").strip()
    if submission.get("remove_key"):
        options.pop("sportsdb_key", None)
    elif key:
        options["sportsdb_key"] = key
    return errors, options


class SportsCentreConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SportsOptionsFlow()

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input is not None:
            errors, options = credentials(user_input, {})
            if not errors:
                data = {key: user_input[key] for key in (CONF_LEAGUES, CONF_NEWS)}
                return self.async_create_entry(title="Sports Centre", data=data, options=options)
        return self.async_show_form(step_id="user", errors=errors, data_schema=self._schema(user_input or {}))

    @staticmethod
    def _schema(values):
        return vol.Schema(fields(values))


class SportsOptionsFlow(config_entries.OptionsFlow):
    """Update subscriptions without removing the integration."""

    async def async_step_init(self, user_input=None):
        values = {**self.config_entry.data, **self.config_entry.options}
        errors = {}
        if user_input is not None:
            errors, options = credentials(user_input, self.config_entry.options)
            if not errors:
                options[CONF_LEAGUES] = user_input[CONF_LEAGUES]
                options[CONF_NEWS] = user_input[CONF_NEWS]
                return self.async_create_entry(title="", data=options)
            values = user_input
        return self.async_show_form(step_id="init", errors=errors, data_schema=vol.Schema({
            **fields(values),
            vol.Optional("remove_key", default=False): bool,
        }))
