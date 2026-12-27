"""Sports Centre sensors."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import EntityCategory
from .const import PRO_FEEDS, API_SERVICES, LEAGUES, SPORTS, SPORT_NAMES

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(SportsSensor(coordinator, entry.entry_id, key) for key in coordinator.keys)
    async_add_entities(QuotaSensor(coordinator, entry.entry_id, key) for key in coordinator.keys if key in API_SERVICES)

    pro = next((key for key in coordinator.keys if key in PRO_FEEDS), None)
    if pro:
        async_add_entities([QuotaSensor(coordinator, entry.entry_id, pro)])

class SportsSensor(CoordinatorEntity, SensorEntity):
    _attr_icon = "mdi:scoreboard"

    def __init__(self, coordinator, entry_id, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_name = f"Sports Centre {LEAGUES.get(key, 'Headlines')}"

    @property
    def native_value(self):
        data = self.coordinator.data.get(self.key, {})
        if self.key == "news":
            return len(data.get("headlines", []))
        return data.get("live", 0)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data.get(self.key, {})
        return {
            "sports_centre": True,
            "provider_preferences": self.coordinator.preferences,
            # Every active sensor can restore the selection during a partial HA reload.
            "selected_competitions": {
                key: {"sport": SPORTS[key], "sport_name": SPORT_NAMES[SPORTS[key]],
                      "competition_name": LEAGUES[key]}
                for key in self.coordinator.keys if key in SPORTS
            },
            "sport": SPORTS.get(self.key),
            "sport_name": SPORT_NAMES.get(SPORTS.get(self.key)),
            "competition": self.key,
            "competition_name": LEAGUES.get(self.key, "Headlines"),
            **data,
        }


class QuotaSensor(CoordinatorEntity, SensorEntity):
    """Daily request allowance as reported by each service."""
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:counter"

    def __init__(self, coordinator, entry_id, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{entry_id}_{key}_quota"
        self._attr_name = f"Sports Centre {LEAGUES[key]} requests remaining"
        if key in PRO_FEEDS:
            self._attr_unique_id = f"{entry_id}_pro_quota"
            self._attr_name = "Sports Centre Pro requests remaining"

    @property
    def native_value(self):
        return self.extra_state_attributes.get("remaining")

    @property
    def extra_state_attributes(self):
        return self.coordinator.data.get(self.key, {}).get("quota", {})
