"""Stop and start charging through the Hyundai / Kia cloud (kia_uvo).

An example of a cloud-based charger adapter, for chargers Home Assistant
can't control. It asks the *car* to stop or start charging, so it works on any
charger, but every command goes through the manufacturer's servers, can take
a minute or more to act, and counts toward the account's daily API limit.
Commands are therefore re-sent at most every 15 minutes.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from ..core import ChargerState, Decision
from ..vehicle.base import device_entities, state_bool
from .base import ChargerAdapter

PLATFORM = "kia_uvo"
KEYS = {
    "plugged": ("binary_sensor", "ev_battery_is_plugged_in"),
    "charging": ("binary_sensor", "ev_battery_is_charging"),
    "power": ("sensor", "ev_charging_power"),
}


class KiaUvoCloudCharger(ChargerAdapter):
    """Ask the car, through the cloud, to stop or start charging."""

    key = "kia_uvo_cloud"
    label = "Hyundai / Kia Connect (cloud)"
    reassert_seconds = 900

    def __init__(self, hass: HomeAssistant, device_id: str) -> None:
        super().__init__(hass)
        self.device_id = device_id

    def resolve(self) -> None:
        by_key = {(e.domain, e.translation_key): e.entity_id for e in device_entities(self.hass, self.device_id, PLATFORM)}
        self.slots = {slot: by_key[k] for slot, k in KEYS.items() if k in by_key}

    @property
    def ready(self) -> bool:
        # Control is a service on the car's device, not an entity.
        return bool(self.device_id) and ("charging" in self.slots or "plugged" in self.slots)

    def state(self) -> ChargerState:
        plugged = state_bool(self.hass, self.slots.get("plugged"))
        charging = state_bool(self.hass, self.slots.get("charging"))
        if charging:
            return ChargerState.CHARGING
        if plugged is False:
            return ChargerState.UNPLUGGED
        if plugged:
            return ChargerState.PLUGGED
        return ChargerState.UNKNOWN

    def obeys(self, decision: Decision) -> bool:
        if decision is Decision.CHARGE:
            return self.state() is not ChargerState.PLUGGED
        return super().obeys(decision)

    async def async_hold(self) -> None:
        await self._call(PLATFORM, "stop_charge", {"device_id": self.device_id})

    async def async_charge(self) -> None:
        if self.state() is ChargerState.PLUGGED:
            await self._call(PLATFORM, "start_charge", {"device_id": self.device_id})

    async def async_release(self) -> None:
        """Nothing to undo: a stop request doesn't outlive the session."""
