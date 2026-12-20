"""Switch: turn charge management on or off."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ManagerConfigEntry
from .entity import ManagerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ManagerConfigEntry, add: AddEntitiesCallback) -> None:
    add([ManagedSwitch(entry.runtime_data)])


class ManagedSwitch(ManagerEntity, SwitchEntity):
    """Off: lift any hold and leave charging to the car and charger."""

    _attr_icon = "mdi:ev-station"

    def __init__(self, manager) -> None:
        super().__init__(manager, "managed")

    @property
    def is_on(self) -> bool:
        return self.manager.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.manager.async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.manager.async_set_enabled(False)
