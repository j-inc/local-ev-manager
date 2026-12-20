"""Numbers: the target slider, and the daily and car limits."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ManagerConfigEntry
from .const import CONF_CAR_LIMIT, CONF_DAILY_LIMIT
from .entity import ManagerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ManagerConfigEntry, add: AddEntitiesCallback) -> None:
    m = entry.runtime_data
    add([RequestedTargetNumber(m), LimitNumber(m, CONF_DAILY_LIMIT), LimitNumber(m, CONF_CAR_LIMIT)])


class RequestedTargetNumber(ManagerEntity, NumberEntity):
    """The slider. Moving it does nothing until *Confirm target* is pressed."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:tune-vertical"

    def __init__(self, manager) -> None:
        super().__init__(manager, "requested_target")

    @property
    def native_min_value(self) -> float:
        return self.manager.policy.settings.min_target

    @property
    def native_max_value(self) -> float:
        return self.manager.policy.settings.car_limit

    @property
    def native_value(self) -> float | None:
        return self.manager.requested_target

    async def async_set_native_value(self, value: float) -> None:
        self.manager.set_requested(value)


class LimitNumber(ManagerEntity, NumberEntity):
    """The daily limit or the car's own limit, stored in the integration's options."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager, option: str) -> None:
        super().__init__(manager, option)
        self._option = option
        self._attr_icon = "mdi:calendar-today" if option == CONF_DAILY_LIMIT else "mdi:car-cog"

    @property
    def native_min_value(self) -> float:
        s = self.manager.policy.settings
        return s.min_target if self._option == CONF_DAILY_LIMIT else 50

    @property
    def native_max_value(self) -> float:
        return self.manager.policy.settings.car_limit if self._option == CONF_DAILY_LIMIT else 100

    @property
    def native_value(self) -> float:
        s = self.manager.policy.settings
        return s.daily_limit if self._option == CONF_DAILY_LIMIT else s.car_limit

    async def async_set_native_value(self, value: float) -> None:
        entry = self.manager.entry
        # The options update listener passes the new value to the manager.
        self.hass.config_entries.async_update_entry(entry, options={**entry.options, self._option: int(value)})
