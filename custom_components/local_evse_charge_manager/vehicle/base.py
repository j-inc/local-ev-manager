"""Vehicle data sources: where the car's state of charge comes from.

A source wraps entities that another integration already provides (the
OBD-II BLE adapter, the Hyundai/Kia cloud, or any sensor you choose) and
turns them into :class:`~..core.SocReading` values with honest timestamps.

To add a new source (another automaker's cloud integration, say), subclass
:class:`VehicleSource`, implement :meth:`resolve` and :meth:`soc`, and
register it in :mod:`.__init__`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er

from ..core import SocReading

BAD_STATES = {STATE_UNAVAILABLE, STATE_UNKNOWN, "", "none"}
TRUE_STATES = {"on", "true", "yes", "1", "connected", "plugged", "plugged_in", "charging"}
FALSE_STATES = {"off", "false", "no", "0", "disconnected", "unplugged", "not_charging"}


def state_float(hass: HomeAssistant, entity_id: str | None) -> float | None:
    """The entity's state as a number, or None."""
    st = hass.states.get(entity_id) if entity_id else None
    if st is None or st.state in BAD_STATES:
        return None
    try:
        return float(st.state)
    except (TypeError, ValueError):
        return None


def state_bool(hass: HomeAssistant, entity_id: str | None) -> bool | None:
    """The entity's state as True/False (on/off, yes/no, …), or None."""
    st = hass.states.get(entity_id) if entity_id else None
    if st is None:
        return None
    s = str(st.state).strip().lower()
    if s in TRUE_STATES:
        return True
    if s in FALSE_STATES:
        return False
    return None


def reported_at(state: State) -> datetime:
    """When the entity last reported, even if its value didn't change."""
    return getattr(state, "last_reported", None) or state.last_updated


def device_entities(hass: HomeAssistant, device_id: str, platform: str | None = None) -> list[er.RegistryEntry]:
    """Enabled registry entries of a device, optionally only from one integration."""
    reg = er.async_get(hass)
    return [
        e
        for e in er.async_entries_for_device(reg, device_id, include_disabled_entities=False)
        if platform is None or e.platform == platform
    ]


class VehicleSource(ABC):
    """One source of vehicle data."""

    key: str = ""
    label: str = ""

    def __init__(self, hass: HomeAssistant, device_id: str | None = None) -> None:
        self.hass = hass
        self.device_id = device_id
        self.slots: dict[str, str] = {}  # slot name → entity_id

    @abstractmethod
    def resolve(self) -> None:
        """Find the entities to read. Called at setup and when the registry changes."""

    @property
    def ready(self) -> bool:
        """Whether the state-of-charge entity was found."""
        return "soc" in self.slots

    def tracked_entities(self) -> set[str]:
        """Entities whose changes should trigger a re-evaluation."""
        return set(self.slots.values())

    @abstractmethod
    def soc(self) -> SocReading | None:
        """The latest state-of-charge reading, or None."""

    def plugged(self) -> bool | None:
        """Whether the car reports a charging cable, or None if unknown."""
        return state_bool(self.hass, self.slots.get("plugged"))

    def charging(self) -> bool | None:
        """Whether the car reports that it is charging, or None if unknown."""
        return state_bool(self.hass, self.slots.get("charging"))

    def car_limit(self) -> float | None:
        """The charge limit set in the car, if the source reports it. Default: unknown."""
        return None

    async def async_refresh(self) -> None:
        """Ask for fresh data, if the source supports it. Default: nothing."""
        return

    def describe(self) -> dict[str, Any]:
        """Summary for diagnostics and the card."""
        return {"key": self.key, "device_id": self.device_id, "entities": dict(self.slots)}
