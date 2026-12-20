"""Hyundai / Kia connected-car cloud, via the kia_uvo integration.

https://github.com/Hyundai-Kia-Connect/kia_uvo

The cloud reports what the car last sent it, which can be some time ago. The
reading is dated with the integration's *Last updated at* sensor (when the
car reported), not with when Home Assistant last polled the cloud.

With ``cloud_refresh_minutes`` set, the manager asks for a fresh reading
(``kia_uvo.force_update``) that often while charging toward a target that
is below the car's own limit. That wakes the car's telematics unit; it's
harmless while charging (the car is awake anyway), and never done otherwise.
"""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from ..core import SocReading
from .base import VehicleSource, device_entities, state_float

_LOGGER = logging.getLogger(__name__)

PLATFORM = "kia_uvo"

# slot: (domain, translation_key)
KEYS = {
    "soc": ("sensor", "ev_battery_percentage"),
    "plugged": ("binary_sensor", "ev_battery_is_plugged_in"),
    "charging": ("binary_sensor", "ev_battery_is_charging"),
    "updated": ("sensor", "last_updated_at"),
    "limit_ac": ("number", "ev_charge_limits_ac"),
    "limit_dc": ("number", "ev_charge_limits_dc"),
    "range": ("sensor", "ev_driving_range"),
}


class KiaUvoSource(VehicleSource):
    """State of charge from the Hyundai / Kia cloud."""

    key = "kia_uvo"
    label = "Hyundai / Kia Connect"

    def __init__(self, hass: HomeAssistant, device_id: str) -> None:
        super().__init__(hass, device_id)

    def resolve(self) -> None:
        by_key = {(e.domain, e.translation_key): e.entity_id for e in device_entities(self.hass, self.device_id, PLATFORM)}
        self.slots = {slot: by_key[k] for slot, k in KEYS.items() if k in by_key}

    def car_limit(self) -> float | None:
        """The AC charge limit set in the car, if the cloud reports it."""
        return state_float(self.hass, self.slots.get("limit_ac"))

    def soc(self) -> SocReading | None:
        eid = self.slots.get("soc")
        value = state_float(self.hass, eid)
        if value is None:
            return None
        ts = None
        upd = self.hass.states.get(self.slots.get("updated", ""))
        if upd is not None:
            ts = dt_util.parse_datetime(upd.state)
            if ts is not None and ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt_util.UTC)
        if ts is None:
            # No car-side timestamp: use when the value last changed, which errs old.
            ts = self.hass.states.get(eid).last_changed
        return SocReading(value, ts, self.key)

    async def async_refresh(self) -> None:
        try:
            await self.hass.services.async_call(
                PLATFORM, "force_update", {"device_id": self.device_id}, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - a failed refresh must never stop charging control
            _LOGGER.warning("Couldn't refresh the car's status from the cloud: %s", err)
