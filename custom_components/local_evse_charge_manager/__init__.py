"""EV Charge Manager.

Shows your EV on a dashboard card and, if you choose so at setup, controls its
charging too:

* **Read-only** (:class:`~.monitor.ChargeMonitor`): the car's data from OBD-II
  over Bluetooth, the Hyundai/Kia cloud or any sensor. No commands, ever.
* **Charging control** (:class:`~.manager.ChargeManager`): also charges to a
  daily limit (say 70 %) by suspending the session at the charger, lets you
  raise it for a trip with a slider and a Confirm button, and goes back to the
  daily limit once the car has been driven.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_DEVICE_ID,
    ATTR_ENTRY_ID,
    ATTR_TARGET,
    CARD_FILENAME,
    CARD_URL_BASE,
    CONF_CAPACITY,
    CONF_CLOUD_REFRESH,
    CONF_DRIVE_DROP,
    CONF_EFFICIENCY,
    CONF_MIN_TARGET,
    CONF_MODE,
    CONF_RESUME_MARGIN,
    CONF_UNKNOWN_SOC,
    DOMAIN,
    LEGACY_MODE,
    LIMIT_OPTIONS,
    MODE_CONTROL,
    SERVICE_RESET_TARGET,
    SERVICE_SET_TARGET,
    VERSION,
)
from .manager import ChargeManager, policy_store
from .monitor import ChargeMonitor

_LOGGER = logging.getLogger(__name__)

MONITOR_PLATFORMS = [Platform.SENSOR]
CONTROL_PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Options the manager can take without reloading.
LIVE_OPTIONS = {
    *LIMIT_OPTIONS,
    CONF_MIN_TARGET,
    CONF_DRIVE_DROP,
    CONF_RESUME_MARGIN,
    CONF_UNKNOWN_SOC,
    CONF_CAPACITY,
    CONF_EFFICIENCY,
    CONF_CLOUD_REFRESH,
}

type ManagerConfigEntry = ConfigEntry[ChargeMonitor]

TARGET_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TARGET): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional(ATTR_DEVICE_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)
RESET_SCHEMA = vol.Schema({vol.Optional(ATTR_DEVICE_ID): cv.string, vol.Optional(ATTR_ENTRY_ID): cv.string})


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and register the services."""
    await _async_register_card(hass)

    async def set_target(call: ServiceCall) -> dict[str, Any]:
        manager = _manager_for_call(hass, call)
        applied = await manager.async_set_target(call.data[ATTR_TARGET])
        return {"target": applied, "trip_active": manager.policy.trip is not None}

    async def reset_target(call: ServiceCall) -> None:
        await _manager_for_call(hass, call).async_reset_target()

    hass.services.async_register(
        DOMAIN, SERVICE_SET_TARGET, set_target, schema=TARGET_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_RESET_TARGET, reset_target, schema=RESET_SCHEMA)
    return True


async def _async_register_card(hass: HomeAssistant) -> None:
    """Make the card available on every dashboard, with nothing to install separately."""
    if "frontend" not in hass.config.components or getattr(hass, "http", None) is None:
        return  # no web server or frontend (e.g. some test setups)
    from homeassistant.components.frontend import add_extra_js_url

    path = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL_BASE, str(path), cache_headers=False)])
    add_extra_js_url(hass, f"{CARD_URL_BASE}/{CARD_FILENAME}?v={VERSION}")


def _manager_for_call(hass: HomeAssistant, call: ServiceCall) -> ChargeManager:
    entries: list[ManagerConfigEntry] = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED and getattr(e, "runtime_data", None)
    ]
    if entry_id := call.data.get(ATTR_ENTRY_ID):
        entries = [e for e in entries if e.entry_id == entry_id]
    elif device_id := call.data.get(ATTR_DEVICE_ID):
        device = dr.async_get(hass).async_get(device_id)
        ids = device.config_entries if device else set()
        entries = [e for e in entries if e.entry_id in ids]
    if not entries:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_found")
    managers = [e.runtime_data for e in entries if isinstance(e.runtime_data, ChargeManager)]
    if not managers:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="read_only")
    if len(managers) > 1:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="which_car")
    return managers[0]


def _platforms(monitor: ChargeMonitor) -> list[Platform]:
    return CONTROL_PLATFORMS if isinstance(monitor, ChargeManager) else MONITOR_PLATFORMS


async def async_setup_entry(hass: HomeAssistant, entry: ManagerConfigEntry) -> bool:
    if entry.data.get(CONF_MODE, LEGACY_MODE) == MODE_CONTROL:
        monitor: ChargeMonitor = ChargeManager(hass, entry)
    else:
        monitor = ChargeMonitor(hass, entry)
        await _async_forget_control(hass, entry)
    await monitor.async_setup()
    entry.runtime_data = monitor
    entry.async_on_unload(entry.add_update_listener(_async_entry_updated))
    await hass.config_entries.async_forward_entry_setups(entry, _platforms(monitor))
    return True


async def _async_forget_control(hass: HomeAssistant, entry: ManagerConfigEntry) -> None:
    """Clear what control mode left behind, if this entry used to have it."""
    await policy_store(hass, entry).async_remove()
    registry = er.async_get(hass)
    keep = {f"{entry.entry_id}_{key}" for key in ("status", "state_of_charge")}
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.unique_id not in keep:
            registry.async_remove(entity.entity_id)


async def _async_entry_updated(hass: HomeAssistant, entry: ManagerConfigEntry) -> None:
    """Limits and behaviour apply live; a new mode or charger needs a reload."""
    monitor = entry.runtime_data
    before, after = monitor.options_snapshot, dict(entry.options)
    changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
    monitor.options_snapshot = after
    if dict(entry.data) != monitor.data_snapshot or not changed <= LIVE_OPTIONS:
        await hass.config_entries.async_reload(entry.entry_id)
    elif isinstance(monitor, ChargeManager):
        await monitor.async_apply_options(after)


async def async_unload_entry(hass: HomeAssistant, entry: ManagerConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, _platforms(entry.runtime_data))
    if ok:
        await entry.runtime_data.async_unload()
    return ok
