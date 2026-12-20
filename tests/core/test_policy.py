"""Tests for the charge policy (trip targets, holding, reverting after a drive)."""

from datetime import UTC, datetime, timedelta

from core import ChargePolicy, ChargerState, Decision, PolicySettings, Status
from core.status import derive_status
import pytest

T0 = datetime(2026, 12, 1, 18, 0, tzinfo=UTC)


def policy(**kw) -> ChargePolicy:
    return ChargePolicy(PolicySettings(**{"car_limit": 90, "daily_limit": 70, **kw}))


# ----- daily behaviour ------------------------------------------------------


def test_charges_below_daily_limit_and_holds_at_it():
    p = policy()
    assert p.evaluate(60, True).decision is Decision.CHARGE
    assert p.evaluate(69.9, True).decision is Decision.CHARGE
    ev = p.evaluate(70, True)
    assert ev.decision is Decision.HOLD
    assert ev.reason == "at_target"


def test_resume_needs_margin_to_avoid_flapping():
    p = policy(resume_margin=2)
    assert p.evaluate(70, True).decision is Decision.HOLD
    assert p.evaluate(69, True).decision is Decision.HOLD  # within margin: stay suspended
    assert p.evaluate(68.5, True).decision is Decision.HOLD
    assert p.evaluate(68, True).decision is Decision.CHARGE  # 2 points below: resume
    assert p.evaluate(69, True).decision is Decision.CHARGE  # charging up again
    assert p.evaluate(70, True).decision is Decision.HOLD


def test_unplugged_releases_and_clears_hold():
    p = policy()
    assert p.evaluate(75, True).decision is Decision.HOLD
    ev = p.evaluate(75, False)
    assert ev.decision is Decision.RELEASE
    assert not p.holding


def test_disabled_releases():
    p = policy()
    p.evaluate(80, True)
    ev = p.evaluate(80, True, enabled=False)
    assert ev.decision is Decision.RELEASE and ev.reason == "disabled"


def test_target_at_car_limit_leaves_it_to_the_car():
    p = policy()
    p.set_target(90, 60, T0)
    ev = p.evaluate(95, True)
    assert ev.decision is Decision.CHARGE and ev.reason == "car_limit"


def test_unknown_soc_follows_setting():
    assert policy().evaluate(None, True).decision is Decision.CHARGE
    assert policy(unknown_soc="hold").evaluate(None, True).decision is Decision.HOLD


def test_unknown_plug_state_still_controls():
    p = policy()
    assert p.evaluate(72, None).decision is Decision.HOLD
    assert p.evaluate(50, None).decision is Decision.CHARGE


# ----- settings -------------------------------------------------------------


def test_settings_are_clamped():
    s = PolicySettings(car_limit=120, daily_limit=110, min_target=-5)
    assert s.car_limit == 100 and s.daily_limit == 100 and s.min_target == 0
    s = PolicySettings(car_limit=80, daily_limit=90)
    assert s.daily_limit == 80
    assert PolicySettings(unknown_soc="nonsense").unknown_soc == "charge"


def test_target_is_clamped_to_car_limit_and_minimum():
    p = policy(min_target=30)
    assert p.set_target(100, 50, T0) == 90
    assert p.set_target(10, 50, T0) == 30


# ----- trip targets -----------------------------------------------------------


def road_trip(p: ChargePolicy) -> None:
    """Set 90 % at 70 %, charge overnight to 90, unplug and leave."""
    assert p.set_target(90, 70, T0) == 90
    assert p.active_target == 90
    assert p.evaluate(70, True, charging=False).decision is Decision.CHARGE  # suspended at 70 → resume
    p.evaluate(75, True, charging=True)
    p.evaluate(89, True, charging=True)
    p.evaluate(90, True, charging=False)


def test_road_trip_reverts_to_daily_after_driving():
    p = policy(car_limit=95)
    road_trip(p)
    assert p.evaluate(90, True).decision is Decision.HOLD
    ev = p.evaluate(90, False)  # unplugged, leaving
    assert not ev.trip_ended and p.trip is not None
    assert not p.evaluate(87, False).trip_ended  # 3 points: not yet
    ev = p.evaluate(84, False)  # 6 points below the peak
    assert ev.trip_ended
    assert p.trip is None and p.active_target == 70
    assert p.last_trip["reason"] == "driven"
    # Home again at 50 %: charges to the daily limit only.
    assert p.evaluate(50, True).decision is Decision.CHARGE
    assert p.evaluate(70, True).decision is Decision.HOLD


def test_errand_before_trip_charge_keeps_target():
    """Set 90 % while out, drive on, come home: the trip target must survive."""
    p = policy()
    p.set_target(90, 55, T0)
    p.evaluate(55, False)
    assert not p.evaluate(48, False).trip_ended  # dropped 7, but never charged for it
    assert p.active_target == 90
    assert p.evaluate(48, True).decision is Decision.CHARGE
    p.evaluate(60, True, charging=True)
    p.evaluate(80, False)  # left before reaching 90
    assert p.evaluate(74, False).trip_ended  # driven: back to daily


def test_standby_drain_while_plugged_keeps_target():
    p = policy()
    road_trip(p)
    for soc in (89, 88, 86, 84, 80):  # a week of drain, still plugged in
        assert not p.evaluate(soc, True).trip_ended
    assert p.trip is not None


def test_unknown_plug_state_counts_as_maybe_driven():
    p = policy()
    road_trip(p)
    assert p.evaluate(84, None).trip_ended


def test_lower_than_daily_target_also_reverts_after_drive():
    p = policy()
    p.set_target(50, 60, T0)  # keep the pack low for a while
    assert p.trip.took_effect
    assert p.evaluate(60, True).decision is Decision.HOLD
    p.evaluate(60, False)
    assert p.evaluate(54, False).trip_ended
    assert p.active_target == 70


def test_setting_daily_limit_clears_trip():
    p = policy()
    p.set_target(85, 60, T0)
    p.set_target(70, 60, T0)
    assert p.trip is None
    assert p.last_trip["reason"] == "set_to_daily_limit"


def test_reset():
    p = policy()
    p.set_target(85, 60, T0)
    p.reset(T0)
    assert p.trip is None and p.last_trip["reason"] == "reset"


def test_daily_limit_change_to_trip_value_ends_trip():
    p = policy()
    p.set_target(80, 60, T0)
    p.update_settings(p.with_settings(daily_limit=80))
    assert p.trip is None


def test_trip_without_soc_at_set_picks_it_up_later():
    p = policy()
    p.set_target(85, None, T0)
    assert not p.trip.took_effect
    p.evaluate(60, True)
    assert p.trip.soc_at_set == 60
    p.evaluate(61, True)
    assert p.trip.took_effect


def test_persistence_round_trip():
    p = policy(car_limit=100)
    road_trip(p)
    p.evaluate(90, True)
    data = p.to_dict()
    q = policy()
    q.restore(data)
    assert q.trip.target == 90 and q.trip.set_at == T0 and q.trip.took_effect
    assert q.holding
    q.restore({"trip": {"bad": 1}})  # corrupt data is ignored, not fatal
    assert q.trip is None


# ----- status -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("soc", "plugged", "charger", "enabled", "expected"),
    [
        (60, True, ChargerState.CHARGING, True, Status.CHARGING),
        (75, True, ChargerState.SUSPENDED_EVSE, True, Status.HOLDING),
        (75, False, ChargerState.UNPLUGGED, True, Status.UNPLUGGED),
        (75, True, ChargerState.CHARGING, False, Status.DISABLED),
        (None, True, ChargerState.PLUGGED, True, Status.NO_DATA),
        (60, True, ChargerState.PLUGGED, True, Status.WAITING),
        (60, True, ChargerState.UNAVAILABLE, True, Status.CHARGER_OFFLINE),
        (60, True, ChargerState.FAULTED, True, Status.FAULT),
    ],
)
def test_status(soc, plugged, charger, enabled, expected):
    ev = policy().evaluate(soc, plugged, enabled=enabled)
    assert derive_status(ev, charger) is expected


def test_complete_when_car_stops_itself():
    p = policy()
    p.set_target(90, 80, T0)
    ev = p.evaluate(90, True)
    assert derive_status(ev, ChargerState.SUSPENDED_EV) is Status.COMPLETE


def test_timestamps_are_kept():
    p = policy()
    p.set_target(80, 60, T0)
    p.reset(T0 + timedelta(hours=1))
    assert p.last_trip["ended_at"] == (T0 + timedelta(hours=1)).isoformat()
