"""Setting up through the UI."""

from __future__ import annotations

from custom_components.local_evse_charge_manager.const import DOMAIN
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from .conftest import Rig, setup_manager


async def _start(hass: HomeAssistant, sources: list[str], mode: str = "control"):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Ioniq 5", "mode": mode, "vehicle_sources": sources}
    )


async def test_full_flow_obd_kia_ocpp(hass: HomeAssistant, rig: Rig) -> None:
    result = await _start(hass, ["kia_uvo", "obd_ble"])
    assert result["step_id"] == "obd_ble"  # OBD first, whatever order they were ticked in
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"obd_device": rig.obd_device})
    assert result["step_id"] == "kia_uvo"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"kia_uvo_device": rig.kia_device})
    assert result["step_id"] == "charger"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"charger_type": "ocpp"})
    assert result["step_id"] == "charger_ocpp"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "session_limit"}
    )
    assert result["step_id"] == "limits"
    # The car limit is suggested from the car's own AC limit (90 in the rig).
    defaults = {str(k): k.default() for k in result["data_schema"].schema if hasattr(k, "default") and callable(k.default)}
    assert defaults["car_limit"] == 90
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"car_limit": 90, "daily_limit": 70, "min_target": 20, "drive_drop": 5, "resume_margin": 2,
         "unknown_soc": "charge", "charge_efficiency": 0.9, "cloud_refresh_minutes": 0, "battery_capacity": 74},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["vehicle_sources"] == ["obd_ble", "kia_uvo"]
    assert result["options"]["daily_limit"] == 70 and result["options"]["battery_capacity"] == 74
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ioniq_5_status") is not None


async def test_obd_device_without_soc(hass: HomeAssistant, rig: Rig) -> None:
    reg = er.async_get(hass)
    for slot in ("obd_soc", "obd_soc_bms"):
        reg.async_remove(rig.ids[slot])
    result = await _start(hass, ["obd_ble"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"obd_device": rig.obd_device})
    assert result["errors"] == {"base": "obd_no_soc"}
    # Choosing the sensor by hand gets past it.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"obd_device": rig.obd_device, "obd_soc_entity": rig.ids["obd_soh"]}
    )
    assert result["step_id"] == "charger"


async def test_ocpp_without_session_limit(hass: HomeAssistant, rig: Rig) -> None:
    er.async_get(hass).async_remove(rig.ids["session_limit"])
    result = await _start(hass, ["obd_ble"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"obd_device": rig.obd_device})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"charger_type": "ocpp"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "session_limit"}
    )
    assert result["errors"] == {"base": "ocpp_no_session_limit"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "max_current"}
    )
    assert result["step_id"] == "limits"


async def test_limits_validated(hass: HomeAssistant, rig: Rig) -> None:
    result = await _start(hass, ["obd_ble"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"obd_device": rig.obd_device})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"charger_type": "ocpp"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "session_limit"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"car_limit": 80, "daily_limit": 85, "min_target": 20, "drive_drop": 5, "resume_margin": 2,
         "unknown_soc": "charge", "charge_efficiency": 0.9, "cloud_refresh_minutes": 0},
    )
    assert result["errors"] == {"daily_limit": "daily_above_car"}


async def test_missing_integration_aborts(hass: HomeAssistant) -> None:
    result = await _start(hass, ["obd_ble"])
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "obd_missing"


async def test_same_charger_twice_aborts(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    hass.config_entries.async_update_entry(entry, unique_id="charger:1")
    result = await _start(hass, ["obd_ble"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"obd_device": rig.obd_device})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"charger_type": "ocpp"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "session_limit"}
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_options_flow_live_and_reload(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    manager = entry.runtime_data
    base = {"car_limit": 95, "daily_limit": 65, "min_target": 20, "drive_drop": 4, "resume_margin": 2,
            "unknown_soc": "charge", "charge_efficiency": 0.9, "cloud_refresh_minutes": 0}
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(result["flow_id"], base)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.runtime_data is manager  # limits apply without a reload
    assert manager.policy.settings.daily_limit == 65 and manager.policy.settings.drive_drop == 4

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {**base, "control_method": "max_current"})
    await hass.async_block_till_done()
    assert entry.runtime_data is not manager  # charger settings reload the entry
    assert entry.runtime_data.charger.method == "max_current"
