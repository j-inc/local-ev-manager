"""Binary sensors: trip target active, charging held."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ManagerConfigEntry
from .entity import ManagerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ManagerConfigEntry, add: AddEntitiesCallback) -> None:
    m = entry.runtime_data
    add([TripActiveSensor(m), HoldingSensor(m)])


class TripActiveSensor(ManagerEntity, BinarySensorEntity):
    """On while a trip target replaces the daily limit."""

    _attr_icon = "mdi:map-marker-distance"

    def __init__(self, manager) -> None:
        super().__init__(manager, "trip_active")

    @property
    def is_on(self) -> bool:
        return self.manager.policy.trip is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        trip = self.manager.policy.trip
        attrs: dict[str, Any] = {"last_trip": self.manager.policy.last_trip}
        if trip:
            attrs.update(target=trip.target, set_at=trip.set_at.isoformat(), peak_soc=trip.peak_soc,
                         took_effect=trip.took_effect, unplugged_since=trip.unplugged_since)
        return attrs


class HoldingSensor(ManagerEntity, BinarySensorEntity):
    """On while the manager is holding the session at the target."""

    _attr_icon = "mdi:pause-circle-outline"

    def __init__(self, manager) -> None:
        super().__init__(manager, "holding")

    @property
    def is_on(self) -> bool:
        return self.manager.held_by_us
