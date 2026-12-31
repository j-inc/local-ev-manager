"""Read-only mode, and switching between it and charging control."""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.local_evse_charge_manager.config_flow import ChargeManagerConfigFlow
from custom_components.local_evse_charge_manager.const import DOMAIN
from custom_components.local_evse_charge_manager.diagnostics import async_get_config_entry_diagnostics
from custom_components.local_evse_charge_manager.manager import ChargeManager
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .conftest import Rig, setup_manager
from .test_config_flow import _start
from .test_manager import STATUS, limits_sent, step

LIMITS = {"car_limit": 90, "daily_limit": 70, "min_target": 20, "drive_drop": 5, "resume_margin": 2,
          "unknown_soc": "charge", "charge_efficiency": 0.9, "cloud_refresh_minutes": 0}


def commands(rig: Rig) -> int:
    """Every command sent to any charger or car."""
    return len(rig.number_calls) + len(rig.switch_on) + len(rig.switch_off) + sum(map(len, rig.kia_calls.values()))


async def add_read_only(hass: HomeAssistant, rig: Rig, sources: list[str]):
    result = await _start(hass, sources, mode="monitor")
    if "obd_ble" in sources:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"obd_device": rig.obd_device})
    if "kia_uvo" in sources:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"kia_uvo_device": rig.kia_device})
    await hass.async_block_till_done()
    return result


async def reconfigure(hass: HomeAssistant, entry, mode: str) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"mode": mode})
    await hass.async_block_till_done()
    return result


async def choose_ocpp(hass: HomeAssistant, rig: Rig, result, **limits: Any) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"charger_type": "ocpp"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "session_limit"}
    )
    assert result["step_id"] == "limits"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {**LIMITS, **limits})
    await hass.async_block_till_done()
    return result


async def test_read_only_setup_skips_the_charger(hass: HomeAssistant, rig: Rig) -> None:
    result = await add_read_only(hass, rig, ["obd_ble", "kia_uvo"])
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["mode"] == "monitor" and result["options"] == {}
    assert not [k for k in result["data"] if "charger" in k or "control" in k]
    entities = er.async_entries_for_config_entry(er.async_get(hass), result["result"].entry_id)
    assert {e.entity_id for e in entities} == {STATUS, "sensor.ioniq_5_state_of_charge"}
    assert not ChargeManagerConfigFlow.async_supports_options_flow(result["result"])


async def test_read_only_is_the_default(hass: HomeAssistant, rig: Rig) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    defaults = {str(k): k.default() for k in result["data_schema"].schema}
    assert defaults["mode"] == "monitor"
    assert defaults["vehicle_sources"] == ["obd_ble", "kia_uvo"]  # both are installed in the rig


async def test_read_only_follows_the_car_and_sends_nothing(hass: HomeAssistant, rig: Rig) -> None:
    await add_read_only(hass, rig, ["kia_uvo"])
    rig.set("kia_plugged", "on")
    rig.set("kia_charging", "on")
    for soc in (69, 71, 89, 90):  # past what would be the daily limit, up to the car's own
        rig.set("kia_soc", soc)
        rig.charger("Charging", 7.2)
        await step(hass)
        assert hass.states.get(STATUS).state == "charging"
    rig.set("kia_charging", "off")
    await step(hass)
    assert hass.states.get(STATUS).state == "complete"
    rig.set("kia_plugged", "off")
    await step(hass)
    assert hass.states.get(STATUS).state == "unplugged"
    attrs = hass.states.get(STATUS).attributes
    assert attrs["mode"] == "monitor" and attrs["car_limit"] == 90 and attrs["soc"] == 90
    assert "target" not in attrs and "charger_state" not in attrs
    assert commands(rig) == 0


async def test_target_services_refuse_a_read_only_car(hass: HomeAssistant, rig: Rig) -> None:
    await add_read_only(hass, rig, ["kia_uvo"])
    for service, data in (("set_charge_target", {"target": 80}), ("reset_charge_target", {})):
        with pytest.raises(ServiceValidationError) as err:
            await hass.services.async_call(DOMAIN, service, data, blocking=True)
        assert err.value.translation_key == "read_only"
    # A second, controlled car is then the only candidate: no need to say which.
    entry = await setup_manager(hass, rig)
    await hass.services.async_call(DOMAIN, "set_charge_target", {"target": 80}, blocking=True)
    assert entry.runtime_data.target == 80


async def test_same_car_read_only_twice_aborts(hass: HomeAssistant, rig: Rig) -> None:
    await add_read_only(hass, rig, ["kia_uvo"])
    result = await add_read_only(hass, rig, ["kia_uvo"])
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_entry_without_a_mode_keeps_control(hass: HomeAssistant, rig: Rig) -> None:
    """Entries made by 0.1.0 must not silently turn read-only."""
    entry = await setup_manager(hass, rig)
    assert "mode" not in entry.data
    assert isinstance(entry.runtime_data, ChargeManager)
    assert ChargeManagerConfigFlow.async_supports_options_flow(entry)


async def test_going_read_only_lifts_the_hold(hass: HomeAssistant, rig: Rig, hass_storage) -> None:
    entry = await setup_manager(hass, rig)
    await entry.runtime_data.async_set_target(65)
    rig.soc(75)
    rig.charger("Charging", 7.2)
    await step(hass)
    rig.charger("SuspendedEVSE")
    await step(hass)
    assert limits_sent(rig) == [0]

    result = await reconfigure(hass, entry, "monitor")
    assert result["reason"] == "reconfigure_successful"
    assert limits_sent(rig) == [0, 32]  # not left suspended
    assert not isinstance(entry.runtime_data, ChargeManager)
    assert not [k for k in entry.data if "charger" in k or "control" in k]
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {e.entity_id for e in entities} == {STATUS, "sensor.ioniq_5_state_of_charge"}
    assert f"{DOMAIN}.{entry.entry_id}" not in hass_storage

    rig.charger("Charging", 7.2)
    rig.soc(80)
    await step(hass)
    assert limits_sent(rig) == [0, 32]

    # And back: the limits from before are suggested, the old trip target is gone.
    result = await reconfigure(hass, entry, "control")
    assert result["step_id"] == "charger"
    result = await choose_ocpp(hass, rig, result)
    assert result["reason"] == "reconfigure_successful"
    await step(hass)
    assert entry.runtime_data.target == 70 and entry.unique_id == "charger:1"
    assert limits_sent(rig) == [0, 32, 0]


async def test_stays_in_control_if_the_hold_cannot_be_lifted(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    rig.soc(75)
    rig.charger("Charging", 7.2)
    await step(hass)
    rig.charger("Unavailable")
    await step(hass)
    result = await reconfigure(hass, entry, "monitor")
    assert result["reason"] == "release_failed"
    assert isinstance(entry.runtime_data, ChargeManager) and entry.runtime_data.held_by_us
    # Control still works once the charger is back.
    rig.charger("SuspendedEVSE")
    await entry.runtime_data.async_set_target(90)
    await step(hass)
    assert limits_sent(rig) == [0, 32]


async def test_reconfigure_with_the_same_charger_keeps_working(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig, data={"mode": "control"})
    old = entry.runtime_data
    for daily in (70, 60):  # nothing changed, then only a limit
        result = await choose_ocpp(hass, rig, await reconfigure(hass, entry, "control"), daily_limit=daily)
        assert result["reason"] == "reconfigure_successful"
        assert entry.runtime_data is not old
        old = entry.runtime_data
    rig.soc(65)
    rig.charger("Charging", 7.2)
    await step(hass)
    assert limits_sent(rig) == [0]


async def test_control_refuses_a_charger_in_use(hass: HomeAssistant, rig: Rig) -> None:
    first = await setup_manager(hass, rig)
    hass.config_entries.async_update_entry(first, unique_id="charger:1")
    second = (await add_read_only(hass, rig, ["kia_uvo"]))["result"]
    result = await reconfigure(hass, second, "control")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"charger_type": "ocpp"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charger_device": rig.ocpp_device, "control_method": "session_limit"}
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"
    assert second.data["mode"] == "monitor"


async def test_read_only_diagnostics(hass: HomeAssistant, rig: Rig) -> None:
    entry = (await add_read_only(hass, rig, ["obd_ble"]))["result"]
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["mode"] == "monitor" and diag["sources"]["obd_ble"]["soc"]["value"] == 60
    assert "charger" not in diag
