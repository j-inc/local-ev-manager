"""OBD-II over Bluetooth Low Energy, via the ELM327 OBD-II BLE integration.

The ``elm327_obdii_ble`` integration (https://github.com/tronikos/elm327_obdii_ble)
connects to the dongle through a local adapter or an ESPHome Bluetooth proxy,
imports the car's signal set from OBDb and creates a device with one sensor
per signal. This source reads that device.

Finding the right sensors
-------------------------
OBDb signal IDs end up in each sensor's unique_id
(``<entry>-custom-IONIQ5_HVBAT_SOC_DISP``), and OBDb's ``suggestedMetric``
becomes its device class. A car often has several state-of-charge signals:
the BMS value (the true cell level) and the *display* value (what the
dashboard and the car's own charge limit use). The display value is
preferred, because that's the number your limits are about.

Freshness
---------
The ELM327 integration keeps showing the last value while the car sleeps, and
rewrites it on every poll. Its ``adapter_state`` sensor tells whether the car
is actually being read (``car_on`` / ``grace_period``). Otherwise the reading
is dated to the moment polling stopped, so a fresher cloud value can win.
"""

from __future__ import annotations

import re

from homeassistant.core import HomeAssistant

from ..core import SocReading
from .base import VehicleSource, device_entities, reported_at, state_float

PLATFORM = "elm327_obdii_ble"
LIVE_STATES = {"car_on", "grace_period"}

_AUX = re.compile(r"AUX|12V|STARTER|AUXILIARY|LV_BAT", re.I)


def _signal_id(unique_id: str) -> str:
    for marker in ("-custom-", "-std-"):
        if marker in unique_id:
            return unique_id.split(marker, 1)[1].upper()
    return unique_id.upper()


def _text(entry) -> tuple[str, str, str | None]:
    name = (entry.original_name or entry.name or "").lower()
    return _signal_id(entry.unique_id), name, entry.original_device_class


def _soc_score(entry) -> int | None:
    """How likely a sensor is the traction battery's displayed state of charge."""
    sid, name, dc = _text(entry)
    is_soc = "SOC" in sid or "state of charge" in name or (dc == "battery" and "charge" in name)
    if not is_soc or _AUX.search(sid) or _AUX.search(name) or "SOC_MAX" in sid or "SOC_MIN" in sid:
        return None
    if "SOH" in sid:
        return None
    score = 1
    if dc == "battery":
        score += 2
    if "DISP" in sid or "DISPLAY" in sid:
        score += 4
    if "dashboard" in name or "display" in name:
        score += 3
    if "BMS" in sid or "bms" in name:
        score -= 2
    return score


def _first(entries, test) -> str | None:
    for e in entries:
        if test(*_text(e)):
            return e.entity_id
    return None


class ObdBleSource(VehicleSource):
    """State of charge and extras from an ELM327 OBD-II BLE device."""

    key = "obd_ble"
    label = "OBD-II (Bluetooth)"

    def __init__(self, hass: HomeAssistant, device_id: str, soc_entity: str | None = None) -> None:
        super().__init__(hass, device_id)
        self._soc_override = soc_entity

    def resolve(self) -> None:
        entries = [e for e in device_entities(self.hass, self.device_id, PLATFORM) if e.domain == "sensor"]
        slots: dict[str, str] = {}

        if self._soc_override:
            slots["soc"] = self._soc_override
        else:
            scored = [(s, e.entity_id) for e in entries if (s := _soc_score(e)) is not None]
            if scored:
                slots["soc"] = max(scored, key=lambda t: t[0])[1]

        for e in entries:
            if e.unique_id.endswith("-adapter-state"):
                slots["adapter_state"] = e.entity_id
            elif e.unique_id.endswith("-battery-voltage"):
                slots.setdefault("aux_voltage", e.entity_id)

        def put(slot: str, entity_id: str | None) -> None:
            if entity_id and slot not in slots:
                slots[slot] = entity_id

        put("soh", _first(entries, lambda sid, name, dc: "SOH" in sid or "state of health" in name))
        put("aux_voltage", _first(entries, lambda sid, name, dc: dc == "voltage" and bool(_AUX.search(sid + name))))
        put("hv_voltage", _first(entries, lambda sid, name, dc: dc == "voltage" and not _AUX.search(sid + name)
                                 and ("HV" in sid or "high voltage" in name or "BATTERY" in sid)))
        put("hv_current", _first(entries, lambda sid, name, dc: dc == "current" and not _AUX.search(sid + name)
                                 and ("HV" in sid or "high voltage" in name or "BATTERY" in sid)))
        put("odometer", _first(entries, lambda sid, name, dc: dc == "distance" and "ODO" in sid))
        put("battery_temp", _first(entries, lambda sid, name, dc: dc == "temperature"
                                   and ("BAT" in sid or "battery" in name) and not _AUX.search(sid + name)))
        put("plugged", _first(entries, lambda sid, name, dc: "SOCKET" in sid or "PLUG" in sid))
        put("charging", _first(entries, lambda sid, name, dc: sid.endswith("_CHARGING") or name.startswith("charging")))
        self.slots = slots

    def _live(self) -> bool:
        st = self.hass.states.get(self.slots.get("adapter_state", ""))
        # No state sensor (older integration version): trust the timestamps.
        return st is None or st.state in LIVE_STATES

    def soc(self) -> SocReading | None:
        eid = self.slots.get("soc")
        value = state_float(self.hass, eid)
        if value is None:
            return None
        st = self.hass.states.get(eid)
        ts = reported_at(st)
        if not self._live():
            adapter = self.hass.states.get(self.slots["adapter_state"])
            # The value is real as of the moment the car stopped being polled.
            ts = min(ts, adapter.last_changed)
        return SocReading(value, ts, self.key)
