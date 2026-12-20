"""Charger adapters."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant

from ..const import (
    CHARGER_KIA_CLOUD,
    CHARGER_OCPP,
    CHARGER_SWITCH,
    CONF_CHARGER_DEVICE,
    CONF_CHARGER_TYPE,
    CONF_CONNECTOR,
    CONF_CONTROL_METHOD,
    CONF_ENERGY_ENTITY,
    CONF_KIA_DEVICE,
    CONF_POWER_ENTITY,
    CONF_RESUME_CURRENT,
    CONF_STATUS_ENTITY,
    CONF_SWITCH_ENTITY,
    METHOD_SESSION_LIMIT,
)
from .base import ChargerAdapter
from .kia_uvo_cloud import KiaUvoCloudCharger
from .ocpp import OcppCharger
from .switch import SwitchCharger


def build_charger(hass: HomeAssistant, data: Mapping[str, Any], options: Mapping[str, Any]) -> ChargerAdapter:
    """Create the configured charger adapter."""
    kind = data.get(CONF_CHARGER_TYPE, CHARGER_OCPP)
    if kind == CHARGER_KIA_CLOUD:
        return KiaUvoCloudCharger(hass, data.get(CONF_CHARGER_DEVICE) or data.get(CONF_KIA_DEVICE))
    if kind == CHARGER_SWITCH:
        return SwitchCharger(
            hass,
            data[CONF_SWITCH_ENTITY],
            options.get(CONF_STATUS_ENTITY) or data.get(CONF_STATUS_ENTITY),
            options.get(CONF_POWER_ENTITY) or data.get(CONF_POWER_ENTITY),
            options.get(CONF_ENERGY_ENTITY) or data.get(CONF_ENERGY_ENTITY),
        )
    connector = data.get(CONF_CONNECTOR)
    return OcppCharger(
        hass,
        data[CONF_CHARGER_DEVICE],
        method=options.get(CONF_CONTROL_METHOD) or data.get(CONF_CONTROL_METHOD, METHOD_SESSION_LIMIT),
        connector=int(connector) if connector else None,
        resume_current=options.get(CONF_RESUME_CURRENT),
        overrides={
            "status": options.get(CONF_STATUS_ENTITY),
            "power": options.get(CONF_POWER_ENTITY),
            "energy": options.get(CONF_ENERGY_ENTITY),
        },
    )


__all__ = ["ChargerAdapter", "KiaUvoCloudCharger", "OcppCharger", "SwitchCharger", "build_charger"]
