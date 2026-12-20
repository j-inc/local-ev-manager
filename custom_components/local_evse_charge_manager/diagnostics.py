"""Diagnostics download: everything needed to see why the manager did what it did."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import ManagerConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ManagerConfigEntry) -> dict[str, Any]:
    m = entry.runtime_data
    readings = {}
    for source in m.sources:
        r = source.soc()
        readings[source.key] = {
            **source.describe(),
            "plugged": source.plugged(),
            "charging": source.charging(),
            "soc": {"value": r.value, "timestamp": r.timestamp.isoformat()} if r else None,
        }
    ev = m.evaluation
    return {
        "data": dict(entry.data),
        "options": dict(entry.options),
        "status": m.status.value,
        "evaluation": {"decision": ev.decision.value, "target": ev.target, "reason": ev.reason} if ev else None,
        "policy": m.policy.to_dict(),
        "settings": {k: getattr(m.policy.settings, k) for k in m.policy.settings.__slots__},
        "sources": readings,
        "charger": {**m.charger.describe(), "state": m.charger_state.value, "power_kw": m.charger.power_kw(),
                    "energy_kwh": m.charger.energy_kwh()},
        "held_by_us": m.held_by_us,
        "last_command": m.last_command,
        "last_error": m.last_error,
    }
