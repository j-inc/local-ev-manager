"""Chargers connected to Home Assistant's OCPP central system.

Uses the OCPP integration (https://github.com/lbbrhzn/ocpp), so everything
stays on your network. Three ways to suspend a session, in order of
preference:

``session_limit`` (recommended)
    Sets the connector's *Session Current Limit* to 0 A. The charger keeps the
    transaction open and reports ``SuspendedEVSE``; raising the limit resumes
    it. Needs the charger's SmartCharging profile. The limit belongs to the
    transaction, so nothing is left behind when the car is unplugged.

``max_current``
    Sets the charger-wide *Maximum Current* to 0 A and back. For chargers
    that refuse per-transaction limits. The manager restores the maximum when
    the car is unplugged, so the next session isn't stuck at 0 A.

``charge_control``
    Turns the *Charge Control* switch off and on, which ends the transaction
    (RemoteStopTransaction) and starts a new one (RemoteStartTransaction).
    Works without SmartCharging, but some cars don't accept a new session
    without being unplugged.

Entities are found through the OCPP integration's unique IDs, which have the
form ``ocpp.<charger id>[.conn<n>].<metric>.sensor`` for sensors and
``<platform>.ocpp.<charger id>[.conn<n>].<key>`` for numbers and switches.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er

from ..const import METHOD_CHARGE_CONTROL, METHOD_MAX_CURRENT, METHOD_SESSION_LIMIT
from ..core import ChargerState, Decision
from ..vehicle.base import BAD_STATES
from .base import ChargerAdapter

_LOGGER = logging.getLogger(__name__)

PLATFORM = "ocpp"

STATUS_MAP = {
    "available": ChargerState.UNPLUGGED,
    "reserved": ChargerState.UNPLUGGED,
    "preparing": ChargerState.PLUGGED,
    "finishing": ChargerState.PLUGGED,
    "occupied": ChargerState.PLUGGED,  # OCPP 2.0.1
    "charging": ChargerState.CHARGING,
    "suspendedev": ChargerState.SUSPENDED_EV,
    "suspendedevse": ChargerState.SUSPENDED_EVSE,
    "faulted": ChargerState.FAULTED,
    "unavailable": ChargerState.UNAVAILABLE,
}

# slot: (registry domain, unique-id key)
SENSOR_KEYS = {
    "status": "status_connector",
    "status_charger": "status",
    "power": "power_active_import",
    "energy": "energy_active_import_register",
    "energy_session": "energy_session",
    "current": "current_import",
    "current_offered": "current_offered",
}
CONTROL_KEYS = {
    METHOD_SESSION_LIMIT: ("number", "session_current_limit"),
    METHOD_MAX_CURRENT: ("number", "maximum_current"),
    METHOD_CHARGE_CONTROL: ("switch", "charge_control"),
}


def charger_id_from_device(hass: HomeAssistant, device_id: str) -> tuple[str, int | None] | None:
    """The OCPP charger id (and connector, for a connector device) of a device."""
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return None
    for domain, ident in device.identifiers:
        if domain != PLATFORM:
            continue
        if m := re.fullmatch(r"(.+)-conn(\d+)", ident):
            return m.group(1), int(m.group(2))
        return ident, None
    return None


class OcppCharger(ChargerAdapter):
    """Suspend and resume through the OCPP integration."""

    key = "ocpp"
    label = "OCPP"

    def __init__(
        self,
        hass: HomeAssistant,
        device_id: str,
        method: str = METHOD_SESSION_LIMIT,
        connector: int | None = None,
        resume_current: float | None = None,
        overrides: dict[str, str | None] | None = None,
    ) -> None:
        super().__init__(hass)
        self.device_id = device_id
        self.method = method if method in CONTROL_KEYS else METHOD_SESSION_LIMIT
        self.connector = connector
        self.resume_current = resume_current if resume_current and resume_current > 0 else None
        self.overrides = {k: v for k, v in (overrides or {}).items() if v}
        self.cpid: str | None = None

    def resolve(self) -> None:
        found = charger_id_from_device(self.hass, self.device_id)
        slots: dict[str, str] = {}
        if found is not None:
            self.cpid, conn_from_device = found
            want_conn = self.connector or conn_from_device or 1
            cp = re.escape(self.cpid)
            sensor_re = re.compile(rf"ocpp\.{cp}(?:\.conn(\d+))?\.([a-z0-9_]+)\.sensor")
            other_re = re.compile(rf"(number|switch)\.ocpp\.{cp}(?:\.conn(\d+))?\.([a-z0-9_]+)")
            # candidates[(domain, key)] = [(connector or None, entity_id)]
            candidates: dict[tuple[str, str], list[tuple[int | None, str]]] = {}
            for e in er.async_get(self.hass).entities.values():
                if e.platform != PLATFORM or e.disabled_by is not None:
                    continue
                if m := sensor_re.fullmatch(e.unique_id):
                    key = ("sensor", m.group(2))
                    conn = int(m.group(1)) if m.group(1) else None
                elif m := other_re.fullmatch(e.unique_id):
                    key = (m.group(1), m.group(3))
                    conn = int(m.group(2)) if m.group(2) else None
                else:
                    continue
                candidates.setdefault(key, []).append((conn, e.entity_id))

            def pick(domain: str, key: str) -> str | None:
                options = candidates.get((domain, key), [])
                for conn, eid in options:  # the chosen connector first
                    if conn == want_conn:
                        return eid
                for conn, eid in options:  # then a flattened single-connector entity
                    if conn is None:
                        return eid
                return options[0][1] if options else None

            for slot, key in SENSOR_KEYS.items():
                if eid := pick("sensor", key):
                    slots[slot] = eid
            domain, key = CONTROL_KEYS[self.method]
            if eid := pick(domain, key):
                slots["control"] = eid
            if self.method != METHOD_MAX_CURRENT and (eid := pick("number", "maximum_current")):
                slots["max_current"] = eid
        slots.update(self.overrides)
        self.slots = slots

    def state(self) -> ChargerState:
        for slot in ("status", "status_charger"):
            st = self.hass.states.get(self.slots.get(slot, ""))
            if st is None:
                continue
            if st.state in BAD_STATES:
                return ChargerState.UNAVAILABLE
            mapped = STATUS_MAP.get(st.state.replace(" ", "").replace("_", "").lower())
            if mapped is not None:
                return mapped
        return ChargerState.UNKNOWN

    def _full_current(self) -> float:
        if self.resume_current:
            return self.resume_current
        st = self.hass.states.get(self.slots.get("control", ""))
        try:
            return float(st.attributes.get("max")) if st else 32.0
        except (TypeError, ValueError):
            return 32.0

    def _require_control(self) -> str:
        """The control entity, if it can take a command now.

        Home Assistant silently skips service calls to unavailable entities, so
        without this a hold sent before the session starts would look sent.
        """
        eid = self.slots["control"]
        st = self.hass.states.get(eid)
        if st is None or st.state in BAD_STATES:
            raise HomeAssistantError(f"{eid} is unavailable (no charging session yet?)")
        return eid

    async def _set_current(self, amps: float) -> None:
        await self._call("number", "set_value", {"entity_id": self._require_control(), "value": amps})

    async def async_hold(self) -> None:
        if self.method == METHOD_CHARGE_CONTROL:
            await self._call("switch", "turn_off", {"entity_id": self._require_control()})
        else:
            await self._set_current(0)

    async def async_charge(self) -> None:
        if self.method == METHOD_CHARGE_CONTROL:
            if self.state() in (ChargerState.CHARGING, ChargerState.UNPLUGGED):
                return
            await self._call("switch", "turn_on", {"entity_id": self._require_control()})
        else:
            await self._set_current(self._full_current())

    async def async_release(self) -> None:
        if self.method == METHOD_MAX_CURRENT:
            # Charger-wide: must be restored or the next session starts at 0 A.
            await self._set_current(self._full_current())
        elif self.method == METHOD_SESSION_LIMIT:
            # The profile ends with the transaction; only lift it if one is still running.
            st = self.hass.states.get(self.slots.get("control", ""))
            if st is not None and st.state not in BAD_STATES and self.state().plugged_in:
                await self._set_current(self._full_current())
        # charge_control: never start a session on release.

    def obeys(self, decision: Decision) -> bool:
        if decision is Decision.CHARGE and self.method == METHOD_CHARGE_CONTROL:
            return self.state() not in (ChargerState.PLUGGED, ChargerState.SUSPENDED_EVSE)
        return super().obeys(decision)

    def describe(self) -> dict[str, Any]:
        return {**super().describe(), "charger_id": self.cpid, "method": self.method, "device_id": self.device_id}
