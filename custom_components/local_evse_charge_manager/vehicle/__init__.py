"""Vehicle data sources."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant

from ..const import (
    CONF_KIA_DEVICE,
    CONF_OBD_DEVICE,
    CONF_OBD_SOC_ENTITY,
    CONF_PLUG_ENTITY,
    CONF_SOC_ENTITY,
    CONF_VEHICLE_SOURCES,
    SOURCE_ENTITY,
    SOURCE_KIA,
    SOURCE_OBD,
)
from .base import VehicleSource
from .entity import EntitySource
from .kia_uvo import KiaUvoSource
from .obd_ble import ObdBleSource


def build_sources(hass: HomeAssistant, data: Mapping[str, Any]) -> list[VehicleSource]:
    """Create the configured sources, most real-time first (OBD before cloud)."""
    chosen = data.get(CONF_VEHICLE_SOURCES, [])
    sources: list[VehicleSource] = []
    if SOURCE_OBD in chosen and data.get(CONF_OBD_DEVICE):
        sources.append(ObdBleSource(hass, data[CONF_OBD_DEVICE], data.get(CONF_OBD_SOC_ENTITY)))
    if SOURCE_ENTITY in chosen and data.get(CONF_SOC_ENTITY):
        sources.append(EntitySource(hass, data[CONF_SOC_ENTITY], data.get(CONF_PLUG_ENTITY)))
    if SOURCE_KIA in chosen and data.get(CONF_KIA_DEVICE):
        sources.append(KiaUvoSource(hass, data[CONF_KIA_DEVICE]))
    return sources


__all__ = ["EntitySource", "KiaUvoSource", "ObdBleSource", "VehicleSource", "build_sources"]
