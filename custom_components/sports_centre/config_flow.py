"""Sports Centre configuration."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.core import callback
from .const import (DOMAIN, LEAGUES, CONF_LEAGUES, CONF_NEWS, DEFAULT_LEAGUES,
                    SPORTS, SPORT_NAMES, API_SERVICES, PROVIDER_DEFAULTS, PARTNERS, PRO_FEEDS)


def password():
    return selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))


def fields(values):
    selected = values.get(CONF_LEAGUES, DEFAULT_LEAGUES)
    def choices(keys):
        return selector.SelectSelector(selector.SelectSelectorConfig(
            options=[{"value": k, "label": LEAGUES[k] if k in API_SERVICES or k in PRO_FEEDS else
                      f"{SPORT_NAMES[SPORTS[k]]} · {LEAGUES[k]}"} for k in keys],
            multiple=True, mode=selector.SelectSelectorMode.LIST))

    free = [k for k in LEAGUES if k not in API_SERVICES and k not in PRO_FEEDS and k != "cricket"]
    return {
        vol.Optional(CONF_LEAGUES, default=[k for k in selected if k in free]): choices(free),
        vol.Required(CONF_NEWS, default=values.get(CONF_NEWS, True)): bool,
        vol.Optional("api_services", default=[k for k in selected if k in API_SERVICES]): choices(API_SERVICES),
        **{vol.Optional(k, default=values.get(k, default)): bool
           for k, default in PROVIDER_DEFAULTS.items()},
        vol.Optional("rugby_key"): password(),
        vol.Optional("pro_services", default=[k for k in selected if k in PRO_FEEDS]): choices(PRO_FEEDS),
        vol.Optional("pro_key"): password(),
        vol.Optional("cricket", default="cricket" in selected): bool,
        vol.Optional("cricapi_key"): password(),
        vol.Optional("sportsdb_key"): password(),
    }


def credentials(submission, saved):
    """Blank masked inputs retain stored keys. Deselecting a feed deletes its key."""
    selected = list(dict.fromkeys([*submission.get(CONF_LEAGUES, []),
                                   *submission.get("api_services", []),
                                   *submission.get("pro_services", []),
                                   *(["cricket"] if submission.get("cricket") else [])]))
    submission[CONF_LEAGUES] = selected
    errors = {} if selected else {CONF_LEAGUES: "empty"}
    options = dict(saved)
    for key, default in PROVIDER_DEFAULTS.items():
        if submission.get(key, default) == default:
            options.pop(key, None)
        else:
            options[key] = submission[key]
    auto = options.get("auto_sources") and any(k in PARTNERS for k in selected)
    for feed, field, enabled in (
        ("pro", "pro_key", any(k in PRO_FEEDS for k in selected)),
        ("cricket", "cricapi_key", "cricket" in selected),
        ("rugby", "rugby_key", auto or any(k in API_SERVICES for k in selected)),
    ):
        if not enabled:
            options.pop(field, None)
            continue
        value = (submission.get(field) or "").strip() or saved.get(field)
        if field == "rugby_key" and not auto and not value and not any(k in API_SERVICES and k != "api_f1" for k in selected):
            continue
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
