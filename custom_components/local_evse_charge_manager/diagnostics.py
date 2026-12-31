"""Diagnostics download: everything needed to see why the integration shows or did what it did."""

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
    return {"data": dict(entry.data), "options": dict(entry.options), "sources": readings, **m.diagnostics()}
