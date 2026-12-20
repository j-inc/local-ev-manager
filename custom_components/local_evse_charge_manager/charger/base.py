"""Charger (EVSE) control: how the manager suspends and resumes charging.

An adapter wraps entities and services that another integration provides,
and offers three commands:

* :meth:`ChargerAdapter.async_hold` – suspend the session (the car is at its target);
* :meth:`ChargerAdapter.async_charge` – let the car charge again;
* :meth:`ChargerAdapter.async_release` – undo any hold *without* starting a
  session (the car was unplugged, or the manager was switched off).

To add a charger (a cloud-connected wallbox, say), subclass
:class:`ChargerAdapter` and register it in :mod:`.__init__`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from homeassistant.core import HomeAssistant

from ..core import ChargerState, Decision
from ..vehicle.base import state_float


class ChargerAdapter(ABC):
    """One way of controlling a charger."""

    key: str = ""
    label: str = ""
    # How long to wait before re-sending a command the charger hasn't acted on.
    reassert_seconds: int = 90

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.slots: dict[str, str] = {}

    @abstractmethod
    def resolve(self) -> None:
        """Find the entities to use."""

    @property
    def ready(self) -> bool:
        """Whether the entity needed for control was found."""
        return "control" in self.slots

    def tracked_entities(self) -> set[str]:
        return set(self.slots.values())

    @abstractmethod
    def state(self) -> ChargerState:
        """The charger's current state."""

    def power_kw(self) -> float | None:
        """Power delivered to the car, in kW."""
        eid = self.slots.get("power")
        value = state_float(self.hass, eid)
        if value is None:
            return None
        unit = (self.hass.states.get(eid).attributes.get("unit_of_measurement") or "").strip()
        return value / 1000 if unit == "W" else value

    def energy_kwh(self) -> float | None:
        """A cumulative energy meter reading in kWh, used to estimate SoC between readings."""
        eid = self.slots.get("energy")
        value = state_float(self.hass, eid)
        if value is None:
            return None
        unit = (self.hass.states.get(eid).attributes.get("unit_of_measurement") or "").strip()
        return value / 1000 if unit == "Wh" else value

    def obeys(self, decision: Decision) -> bool:
        """Whether the charger's state agrees with the last command."""
        state = self.state()
        if decision is Decision.HOLD:
            if state is not ChargerState.CHARGING:
                return True
            power = self.power_kw()
            # Some chargers keep reporting "Charging" at 0 A.
            return power is not None and power < 0.3
        if decision is Decision.CHARGE:
            return state is not ChargerState.SUSPENDED_EVSE
        return True

    @abstractmethod
    async def async_hold(self) -> None:
        """Suspend charging."""

    @abstractmethod
    async def async_charge(self) -> None:
        """Allow charging (resume a suspended session)."""

    async def async_release(self) -> None:
        """Undo a hold without starting a session. Default: same as charge."""
        await self.async_charge()

    def describe(self) -> dict[str, Any]:
        return {"key": self.key, "entities": dict(self.slots)}

    async def _call(self, domain: str, service: str, data: dict[str, Any]) -> None:
        await self.hass.services.async_call(domain, service, data, blocking=True)
