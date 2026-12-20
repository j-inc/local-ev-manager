"""End-to-end behaviour of the manager inside Home Assistant."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

from custom_components.local_evse_charge_manager.const import DOMAIN
from custom_components.local_evse_charge_manager.manager import EVENT_TRIP_ENDED
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .conftest import Rig, setup_manager

STATUS = "sensor.ioniq_5_status"


def limits_sent(rig: Rig, entity: str = "session_limit") -> list[float]:
    return [c.data["value"] for c in rig.number_calls if c.data["entity_id"] == rig.ids[entity]]


async def step(hass: HomeAssistant) -> None:
    """Let the manager react, past its 1 s debounce."""
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2))
    await hass.async_block_till_done()


async def test_entities_created(hass: HomeAssistant, rig: Rig) -> None:
    await setup_manager(hass, rig)
    for eid in (
        STATUS,
        "sensor.ioniq_5_state_of_charge",
        "sensor.ioniq_5_charge_target",
        "number.ioniq_5_target_to_confirm",
        "number.ioniq_5_daily_charge_limit",
        "number.ioniq_5_car_s_charge_limit",
        "button.ioniq_5_confirm_target",
        "button.ioniq_5_back_to_daily_limit",
        "switch.ioniq_5_charge_management",
        "binary_sensor.ioniq_5_trip_target",
        "binary_sensor.ioniq_5_charging_held",
    ):
        assert hass.states.get(eid) is not None, eid
    assert hass.states.get(STATUS).state == "unplugged"
    assert hass.states.get("sensor.ioniq_5_charge_target").state == "70"


async def test_picks_obd_display_soc(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    obd = entry.runtime_data.sources[0]
    assert obd.slots["soc"] == rig.ids["obd_soc"]  # not the BMS or 12V value
    assert obd.slots["soh"] == rig.ids["obd_soh"]
    assert obd.slots["aux_voltage"] == rig.ids["obd_12v"]
    assert obd.slots["odometer"] == rig.ids["obd_odo"]


async def test_road_trip_story(hass: HomeAssistant, rig: Rig, freezer: FrozenDateTimeFactory) -> None:
    """Daily 70 %, raise to 90 % for a trip, back to 70 % after driving."""
    await setup_manager(hass, rig)
    ended = async_capture_events(hass, EVENT_TRIP_ENDED)

    # Plugged in at 60 %: the car charges on its own; nothing to send.
    rig.charger("Charging", 7.2)
    await step(hass)
    assert hass.states.get(STATUS).state == "charging"
    assert limits_sent(rig) == []

    # Reaches the daily limit: suspend.
    rig.soc(70)
    await step(hass)
    assert limits_sent(rig) == [0]
    rig.charger("SuspendedEVSE")
    await step(hass)
    assert hass.states.get(STATUS).state == "holding"
    assert hass.states.get("binary_sensor.ioniq_5_charging_held").state == "on"

    # Slider to 90 % + Confirm: resume at the charger's full current.
    await hass.services.async_call(DOMAIN, "set_charge_target", {"target": 90}, blocking=True)
    await step(hass)
    assert limits_sent(rig) == [0, 32]
    assert hass.states.get("binary_sensor.ioniq_5_trip_target").state == "on"
    assert hass.states.get("sensor.ioniq_5_charge_target").state == "90"

    rig.charger("Charging", 7.2)
    for soc in (75, 85, 90):
        rig.soc(soc)
        await step(hass)
    rig.charger("SuspendedEV")  # the car stops at its own 90 % limit
    await step(hass)
    assert hass.states.get(STATUS).state == "complete"
    assert limits_sent(rig) == [0, 32]  # never interfered

    # Unplug and drive.
    rig.charger("Available")
    rig.set("adapter_state", "car_on")
    for soc in (89, 87, 84):
        freezer.tick(timedelta(minutes=10))
        rig.soc(soc)
        await step(hass)
    assert hass.states.get("binary_sensor.ioniq_5_trip_target").state == "off"
    assert hass.states.get("sensor.ioniq_5_charge_target").state == "70"
    assert len(ended) == 1 and ended[0].data["reason"] == "driven"
    assert float(hass.states.get("number.ioniq_5_target_to_confirm").state) == 70

    # Home again at 50 %: charges to 70 and stops.
    rig.soc(50)
    rig.charger("Charging", 7.2)
    await step(hass)
    rig.soc(70)
    await step(hass)
    assert limits_sent(rig) == [0, 32, 0]


async def test_hold_resent_if_charger_ignores_it(hass: HomeAssistant, rig: Rig, freezer: FrozenDateTimeFactory) -> None:
    await setup_manager(hass, rig)
    rig.soc(72)
    rig.charger("Charging", 7.2)
    await step(hass)
    assert limits_sent(rig) == [0]
    # Still charging 30 s later: too soon to re-send.
    freezer.tick(timedelta(seconds=30))
    async_fire_time_changed(hass)
    await step(hass)
    assert limits_sent(rig) == [0]
    # Still charging after the re-assert interval: send again.
    freezer.tick(timedelta(seconds=90))
    async_fire_time_changed(hass)
    await step(hass)
    assert limits_sent(rig) == [0, 0]
    # Reporting Charging at 0 kW counts as held.
    rig.charger("Charging", 0.0)
    freezer.tick(timedelta(seconds=120))
    async_fire_time_changed(hass)
    await step(hass)
    assert limits_sent(rig) == [0, 0]


async def test_max_current_restored_on_unplug(hass: HomeAssistant, rig: Rig) -> None:
    await setup_manager(hass, rig, data={"control_method": "max_current"})
    rig.soc(71)
    rig.charger("Charging", 7.0)
    await step(hass)
    assert limits_sent(rig, "max_current") == [0]
    rig.charger("Available")
    await step(hass)
    assert limits_sent(rig, "max_current") == [0, 32]


async def test_charge_control_method(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig, data={"control_method": "charge_control"})
    rig.soc(70)
    rig.charger("Charging", 7.0)
    await step(hass)
    assert [c.data["entity_id"] for c in rig.switch_off] == [rig.ids["charge_control"]]
    rig.charger("Finishing")
    await step(hass)
    await entry.runtime_data.async_set_target(85)
    await step(hass)
    assert [c.data["entity_id"] for c in rig.switch_on] == [rig.ids["charge_control"]]


async def test_turning_off_lifts_hold(hass: HomeAssistant, rig: Rig) -> None:
    await setup_manager(hass, rig)
    rig.soc(75)
    rig.charger("Charging", 7.0)
    await step(hass)
    rig.charger("SuspendedEVSE")
    await step(hass)
    # switch.turn_off is mocked in this rig, so call the entity directly
    ent = hass.data["entity_components"]["switch"].get_entity("switch.ioniq_5_charge_management")
    await ent.async_turn_off()
    await step(hass)
    assert limits_sent(rig) == [0, 32]
    assert hass.states.get(STATUS).state == "disabled"


async def test_fresher_cloud_reading_wins_when_obd_asleep(hass: HomeAssistant, rig: Rig, kia_data, freezer) -> None:
    rig.set("adapter_state", "car_off")  # the car stopped being polled now…
    freezer.tick(timedelta(minutes=30))
    rig.soc(60)  # …though the retained value keeps being rewritten
    rig.set("kia_soc", 66, unit_of_measurement="%")
    rig.set("kia_updated", (dt_util.utcnow() - timedelta(minutes=5)).isoformat())
    await setup_manager(hass, rig, data=kia_data)
    soc = hass.states.get("sensor.ioniq_5_state_of_charge")
    assert float(soc.state) == 66 and soc.attributes["source"] == "kia_uvo"
    # The car wakes up: OBD is live again and wins.
    rig.set("adapter_state", "car_on")
    rig.soc(61)
    await step(hass)
    soc = hass.states.get("sensor.ioniq_5_state_of_charge")
    assert float(soc.state) == 61 and soc.attributes["source"] == "obd_ble"


async def test_estimate_between_cloud_readings_stops_on_time(hass: HomeAssistant, rig: Rig, capacity) -> None:
    rig.set("kia_soc", 60, unit_of_measurement="%")
    rig.set("kia_updated", dt_util.utcnow().isoformat())
    await setup_manager(
        hass, rig, data={"vehicle_sources": ["kia_uvo"], "kia_uvo_device": rig.kia_device}, options=capacity
    )
    rig.charger("Charging", 7.2)
    rig.set("energy", 1007.4, unit_of_measurement="kWh")  # 9 points at 90 % efficiency
    await step(hass)
    soc = hass.states.get("sensor.ioniq_5_state_of_charge")
    assert float(soc.state) == 69.0 and soc.attributes["estimated"] is True
    assert hass.states.get("sensor.ioniq_5_estimated_completion").state not in ("unknown", "unavailable")
    assert limits_sent(rig) == []
    rig.set("energy", 1008.3, unit_of_measurement="kWh")
    await step(hass)
    assert limits_sent(rig) == [0]


async def test_trip_survives_restart(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    await entry.runtime_data.async_set_target(85)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await step(hass)
    assert hass.states.get("binary_sensor.ioniq_5_trip_target").state == "on"
    assert hass.states.get("sensor.ioniq_5_charge_target").state == "85"


async def test_daily_limit_number_applies_live(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    manager = entry.runtime_data
    ent = hass.data["entity_components"]["number"].get_entity("number.ioniq_5_daily_charge_limit")
    await ent.async_set_native_value(60)
    await step(hass)
    assert entry.runtime_data is manager  # no reload
    assert entry.options["daily_limit"] == 60
    assert hass.states.get("sensor.ioniq_5_charge_target").state == "60"


async def test_slider_and_confirm_entities(hass: HomeAssistant, rig: Rig) -> None:
    entry = await setup_manager(hass, rig)
    numbers = hass.data["entity_components"]["number"]
    buttons = hass.data["entity_components"]["button"]
    await numbers.get_entity("number.ioniq_5_target_to_confirm").async_set_native_value(95)
    await step(hass)
    assert hass.states.get("number.ioniq_5_target_to_confirm").state == "90"  # clamped to the car limit
    assert entry.runtime_data.target == 70  # nothing happens before Confirm
    await buttons.get_entity("button.ioniq_5_confirm_target").async_press()
    await step(hass)
    assert entry.runtime_data.target == 90
    await buttons.get_entity("button.ioniq_5_back_to_daily_limit").async_press()
    await step(hass)
    assert entry.runtime_data.target == 70


async def test_kia_cloud_charger(hass: HomeAssistant, rig: Rig, kia_data) -> None:
    await setup_manager(hass, rig, data={**kia_data, "charger_type": "kia_uvo_cloud", "charger_device": rig.kia_device})
    rig.set("kia_plugged", "on")
    rig.set("kia_charging", "on")
    rig.soc(71)
    await step(hass)
    assert len(rig.kia_calls["stop_charge"]) == 1


async def test_card_attributes(hass: HomeAssistant, rig: Rig, kia_data) -> None:
    await setup_manager(hass, rig, data=kia_data)
    attrs = hass.states.get(STATUS).attributes
    assert attrs["vehicle_devices"] == {"obd_ble": rig.obd_device, "kia_uvo": rig.kia_device}
    assert attrs["daily_limit"] == 70 and attrs["car_limit"] == 90 and attrs["target"] == 70
    assert attrs["vehicle_entities"]["obd_ble"]["soc"] == rig.ids["obd_soc"]
    assert attrs["charger_entities"]["power"] == rig.ids["power"]


async def test_hold_waits_for_the_session_to_start(hass: HomeAssistant, rig: Rig) -> None:
    """Before the transaction starts the session limit is unavailable: don't pretend it was set."""
    entry = await setup_manager(hass, rig)
    rig.set("session_limit", "unavailable")
    rig.soc(75)
    rig.charger("Preparing")
    await step(hass)
    m = entry.runtime_data
    assert limits_sent(rig) == [] and not m.held_by_us and "unavailable" in m.last_error
    # The session starts: hold straight away, without waiting out the retry delay.
    rig.set("session_limit", 32, min=0, max=32)
    rig.charger("Charging", 7.0)
    await step(hass)
    assert limits_sent(rig) == [0] and m.held_by_us and m.last_error is None


async def test_diagnostics(hass: HomeAssistant, rig: Rig) -> None:
    from custom_components.local_evse_charge_manager.diagnostics import async_get_config_entry_diagnostics

    entry = await setup_manager(hass, rig)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["sources"]["obd_ble"]["soc"]["value"] == 60
    assert diag["charger"]["method"] == "session_limit"
    assert diag["settings"]["daily_limit"] == 70
