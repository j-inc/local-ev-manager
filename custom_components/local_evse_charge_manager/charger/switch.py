"""Any switch that allows or blocks charging.

For chargers whose own integration offers a "charging enabled" or "pause"
switch, or a contactor or smart relay in front of a basic charger. Without a
status sensor the charger's state is worked out from the switch and an
optional power sensor; the plug state then comes from the car, if it reports
one.

Cutting power to a charger mid-session with a relay is hard on the
equipment and some cars react badly to it. Prefer a switch the charger
itself provides.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from ..core import ChargerState
from ..vehicle.base import BAD_STATES, state_bool
from .base import ChargerAdapter
from .ocpp import STATUS_MAP


class SwitchCharger(ChargerAdapter):
    """Turn a switch off to suspend charging and on to resume it."""

    key = "switch"
    label = "Switch"

    def __init__(
        self,
        hass: HomeAssistant,
        switch_entity: str,
        status_entity: str | None = None,
        power_entity: str | None = None,
        energy_entity: str | None = None,
    ) -> None:
        super().__init__(hass)
        self._ids = {"control": switch_entity, "status": status_entity, "power": power_entity, "energy": energy_entity}

    def resolve(self) -> None:
        self.slots = {k: v for k, v in self._ids.items() if v}

    def state(self) -> ChargerState:
        st = self.hass.states.get(self.slots.get("status", ""))
        if st is not None:
            if st.state in BAD_STATES:
                return ChargerState.UNAVAILABLE
            key = st.state.replace(" ", "").replace("_", "").lower()
            if key in STATUS_MAP:
                return STATUS_MAP[key]
            if (b := state_bool(self.hass, self.slots["status"])) is not None:
                return ChargerState.PLUGGED if b else ChargerState.UNPLUGGED
        sw = self.hass.states.get(self.slots.get("control", ""))
        if sw is None or sw.state in BAD_STATES:
            return ChargerState.UNAVAILABLE
        power = self.power_kw()
        if power is not None and power > 0.3:
            return ChargerState.CHARGING
        if sw.state == "off":
            return ChargerState.SUSPENDED_EVSE
        return ChargerState.UNKNOWN

    async def async_hold(self) -> None:
        await self._call("switch", "turn_off", {"entity_id": self.slots["control"]})

    async def async_charge(self) -> None:
        await self._call("switch", "turn_on", {"entity_id": self.slots["control"]})
