"""Fixtures: fake OCPP, OBD-II BLE and kia_uvo devices, built the way those
integrations register them (same platforms, unique IDs and translation keys)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.local_evse_charge_manager.const import (
    CONF_CAPACITY,
    CONF_CAR_LIMIT,
    CONF_CHARGER_DEVICE,
    CONF_CHARGER_TYPE,
    CONF_CONTROL_METHOD,
    CONF_DAILY_LIMIT,
    CONF_KIA_DEVICE,
    CONF_OBD_DEVICE,
    CONF_VEHICLE_SOURCES,
    DOMAIN,
)
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

CPID = "charger"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@dataclass
class Rig:
    hass: HomeAssistant
    ocpp_device: str = ""
    obd_device: str = ""
    kia_device: str = ""
    ids: dict[str, str] = field(default_factory=dict)
    number_calls: list[ServiceCall] = field(default_factory=list)
    switch_off: list[ServiceCall] = field(default_factory=list)
    switch_on: list[ServiceCall] = field(default_factory=list)
    kia_calls: dict[str, list[ServiceCall]] = field(default_factory=dict)

    def set(self, slot: str, state: Any, **attrs: Any) -> None:
        self.hass.states.async_set(self.ids[slot], str(state), attrs)

    def charger(self, status: str, power: float = 0.0) -> None:
        self.set("status", status)
        self.set("power", power, unit_of_measurement="kW")

    def soc(self, value: float) -> None:
        self.set("obd_soc", value, unit_of_measurement="%", device_class="battery")


def _entity(hass, reg, platform, domain, unique_id, device_id, entry, object_id, device_class=None, tk=None):
    e = reg.async_get_or_create(
        domain,
        platform,
        unique_id,
        device_id=device_id,
        config_entry=entry,
        suggested_object_id=object_id,
        original_device_class=device_class,
        translation_key=tk,
    )
    return e.entity_id


@pytest.fixture
async def rig(hass: HomeAssistant) -> Rig:
    r = Rig(hass)
    dev_reg = dr.async_get(hass)
    reg = er.async_get(hass)

    # --- OCPP charger, single connector (entities flattened, as the integration does)
    ocpp = MockConfigEntry(domain="ocpp", title="OCPP")
    ocpp.add_to_hass(hass)
    r.ocpp_device = dev_reg.async_get_or_create(config_entry_id=ocpp.entry_id, identifiers={("ocpp", CPID)}, name=CPID).id
    r.ids["status"] = _entity(hass, reg, "ocpp", "sensor", f"ocpp.{CPID}.status_connector.sensor", r.ocpp_device, ocpp, f"{CPID}_status_connector")
    r.ids["power"] = _entity(hass, reg, "ocpp", "sensor", f"ocpp.{CPID}.power_active_import.sensor", r.ocpp_device, ocpp, f"{CPID}_power_active_import")
    r.ids["energy"] = _entity(hass, reg, "ocpp", "sensor", f"ocpp.{CPID}.energy_active_import_register.sensor", r.ocpp_device, ocpp, f"{CPID}_energy")
    r.ids["session_limit"] = _entity(hass, reg, "ocpp", "number", f"number.ocpp.{CPID}.session_current_limit", r.ocpp_device, ocpp, f"{CPID}_session_current_limit")
    r.ids["max_current"] = _entity(hass, reg, "ocpp", "number", f"number.ocpp.{CPID}.maximum_current", r.ocpp_device, ocpp, f"{CPID}_maximum_current")
    r.ids["charge_control"] = _entity(hass, reg, "ocpp", "switch", f"switch.ocpp.{CPID}.charge_control", r.ocpp_device, ocpp, f"{CPID}_charge_control")
    r.set("session_limit", 32, min=0, max=32)
    r.set("max_current", 32, min=0, max=32)
    r.set("charge_control", "on")
    r.set("energy", 1000.0, unit_of_measurement="kWh")
    r.charger("Available")

    # --- OBD-II BLE device with an imported Ioniq 5 OBDb profile
    obd = MockConfigEntry(domain="elm327_obdii_ble", title="OBD", unique_id="AA:BB")
    obd.add_to_hass(hass)
    r.obd_device = dev_reg.async_get_or_create(config_entry_id=obd.entry_id, identifiers={("elm327_obdii_ble", "AA:BB")}, name="Ioniq 5 OBD").id
    sensors = {
        "obd_soc_bms": ("IONIQ5_HVBAT_SOC_VCMS", "battery", "High voltage battery, state of charge"),
        "obd_soc": ("IONIQ5_HVBAT_SOC_DISP", "battery", "HV battery charge"),
        "obd_aux_soc": ("IONIQ5_AUX_BATTERY_STATE_OF_CHARGE", "battery", "Auxiliary battery state of charge"),
        "obd_soh": ("IONIQ5_HVBAT_SOH", None, "HV battery state of health"),
        "obd_12v": ("IONIQ5_12V_V", "voltage", "Auxiliary battery voltage"),
        "obd_odo": ("IONIQ5_ODO_KM", "distance", "Odometer, metric"),
    }
    for slot, (sid, dc, name) in sensors.items():
        e = reg.async_get_or_create("sensor", "elm327_obdii_ble", f"AA:BB-custom-{sid}", device_id=r.obd_device,
                                    config_entry=obd, suggested_object_id=sid.lower(), original_device_class=dc,
                                    original_name=name)
        r.ids[slot] = e.entity_id
    r.ids["adapter_state"] = _entity(hass, reg, "elm327_obdii_ble", "sensor", "AA:BB-adapter-state", r.obd_device, obd, "obd_adapter_state", "enum")
    r.set("adapter_state", "car_on")
    r.soc(60)

    # --- kia_uvo car
    kia = MockConfigEntry(domain="kia_uvo", title="Kia")
    kia.add_to_hass(hass)
    r.kia_device = dev_reg.async_get_or_create(config_entry_id=kia.entry_id, identifiers={("kia_uvo", "VIN")}, name="IONIQ 5").id
    for slot, dom, tk in [
        ("kia_soc", "sensor", "ev_battery_percentage"),
        ("kia_plugged", "binary_sensor", "ev_battery_is_plugged_in"),
        ("kia_charging", "binary_sensor", "ev_battery_is_charging"),
        ("kia_updated", "sensor", "last_updated_at"),
        ("kia_limit_ac", "number", "ev_charge_limits_ac"),
    ]:
        r.ids[slot] = _entity(hass, reg, "kia_uvo", dom, f"VIN_{tk}", r.kia_device, kia, f"ioniq_5_{tk}", tk=tk)
    r.set("kia_limit_ac", 90)

    # Load the real platforms first, so their services don't replace the mocks later.
    for component in ("number", "switch"):
        assert await async_setup_component(hass, component, {})
    r.number_calls = async_mock_service(hass, "number", "set_value")
    r.switch_off = async_mock_service(hass, "switch", "turn_off")
    r.switch_on = async_mock_service(hass, "switch", "turn_on")
    r.kia_calls = {s: async_mock_service(hass, "kia_uvo", s) for s in ("stop_charge", "start_charge", "force_update")}
    return r


def manager_entry(rig: Rig, **overrides: Any) -> MockConfigEntry:
    data = {
        "name": "Ioniq 5",
        CONF_VEHICLE_SOURCES: ["obd_ble"],
        CONF_OBD_DEVICE: rig.obd_device,
        CONF_CHARGER_TYPE: "ocpp",
        CONF_CHARGER_DEVICE: rig.ocpp_device,
        CONF_CONTROL_METHOD: "session_limit",
    }
    options = {CONF_CAR_LIMIT: 90, CONF_DAILY_LIMIT: 70}
    data.update(overrides.pop("data", {}))
    options.update(overrides.pop("options", {}))
    return MockConfigEntry(domain=DOMAIN, title="Ioniq 5", data=data, options=options)


async def setup_manager(hass: HomeAssistant, rig: Rig, **overrides: Any) -> MockConfigEntry:
    entry = manager_entry(rig, **overrides)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
def kia_data(rig: Rig) -> dict[str, Any]:
    return {CONF_VEHICLE_SOURCES: ["obd_ble", "kia_uvo"], CONF_KIA_DEVICE: rig.kia_device}


@pytest.fixture
def capacity() -> dict[str, Any]:
    return {CONF_CAPACITY: 74.0}
