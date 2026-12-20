"""Buttons: confirm the slider's target, or go back to the daily limit."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ManagerConfigEntry
from .entity import ManagerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ManagerConfigEntry, add: AddEntitiesCallback) -> None:
    m = entry.runtime_data
    add([ConfirmButton(m), ResetButton(m)])


class ConfirmButton(ManagerEntity, ButtonEntity):
    """Apply the slider's value as the new charge target."""

    _attr_icon = "mdi:check-circle-outline"

    def __init__(self, manager) -> None:
        super().__init__(manager, "confirm_target")

    async def async_press(self) -> None:
        requested = self.manager.requested_target
        if requested is not None:
            await self.manager.async_set_target(requested)


class ResetButton(ManagerEntity, ButtonEntity):
    """Drop a trip target and go back to the daily limit now."""

    _attr_icon = "mdi:restore"

    def __init__(self, manager) -> None:
        super().__init__(manager, "reset_target")

    async def async_press(self) -> None:
        await self.manager.async_reset_target()
