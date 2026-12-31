"""Sensors: status, state of charge, target, estimated completion."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import MATCH_ALL, PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ManagerConfigEntry
from .core import ChargerState, Status
from .entity import ManagerEntity
from .manager import ChargeManager


async def async_setup_entry(hass: HomeAssistant, entry: ManagerConfigEntry, add: AddEntitiesCallback) -> None:
    m = entry.runtime_data
    entities: list[ManagerEntity] = [StatusSensor(m), SocSensor(m)]
    if isinstance(m, ChargeManager):
        entities += [TargetSensor(m), CompletionSensor(m), ChargerStateSensor(m)]
    add(entities)


class StatusSensor(ManagerEntity, SensorEntity):
    """What the car (and charger) is doing. Its attributes feed the dashboard card."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [s.value for s in Status]
    # Change with every reading; keep them out of the database.
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(self, manager) -> None:
        super().__init__(manager, "status")

    @property
    def native_value(self) -> str | None:
        return self.manager.status.value if self.manager.status else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return self.manager.card_attributes()


class SocSensor(ManagerEntity, SensorEntity):
    """The best state of charge from all sources, estimated between readings."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _unrecorded_attributes = frozenset({"measured_at", "energy_since_measured_kwh"})

    def __init__(self, manager) -> None:
        super().__init__(manager, "state_of_charge")

    @property
    def native_value(self) -> float | None:
        return self.manager.soc.value if self.manager.soc else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        soc = self.manager.soc
        if soc is None:
            return {}
        return {
            "source": soc.source,
            "estimated": soc.estimated,
            "measured": soc.measured,
            "measured_at": soc.measured_at.isoformat(),
            "energy_since_measured_kwh": soc.added_kwh,
        }


class TargetSensor(ManagerEntity, SensorEntity):
    """The target in effect: the daily limit or a confirmed trip target."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:battery-charging-80"

    def __init__(self, manager) -> None:
        super().__init__(manager, "charge_target")

    @property
    def native_value(self) -> int:
        return self.manager.target


class CompletionSensor(ManagerEntity, SensorEntity):
    """When the car should reach its target, while charging."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, manager) -> None:
        super().__init__(manager, "estimated_completion")

    @property
    def native_value(self) -> datetime | None:
        return self.manager.estimated_completion


class ChargerStateSensor(ManagerEntity, SensorEntity):
    """The charger's state, normalised across charger types."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [s.value for s in ChargerState]
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, manager) -> None:
        super().__init__(manager, "charger_state")

    @property
    def native_value(self) -> str:
        return self.manager.charger_state.value
