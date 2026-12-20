"""Tests for combining and estimating the state of charge."""

from datetime import UTC, datetime, timedelta

from core import SocReading, SocTracker

T0 = datetime(2026, 12, 1, 18, 0, tzinfo=UTC)


def r(value, minutes, source="obd"):
    return SocReading(value, T0 + timedelta(minutes=minutes), source)


def test_freshest_wins():
    t = SocTracker()
    est = t.update([r(60, 0, "obd"), r(58, 5, "kia_uvo")])
    assert est.value == 58 and est.source == "kia_uvo"


def test_tie_goes_to_first_source():
    assert SocTracker.freshest([r(60, 0, "obd"), r(61, 0, "kia_uvo")]).source == "obd"


def test_no_readings():
    assert SocTracker().update([None, None]) is None


def test_no_estimate_without_capacity():
    t = SocTracker()
    t.update([r(60, 0)], energy_kwh=100.0)
    est = t.update([r(60, 0)], energy_kwh=110.0)
    assert est.value == 60 and not est.estimated


def test_estimate_adds_energy_since_last_reading():
    t = SocTracker(capacity_kwh=74, efficiency=0.9)
    t.update([r(60, 0, "kia_uvo")], energy_kwh=1000.0)
    est = t.update([r(60, 0, "kia_uvo")], energy_kwh=1007.4)
    # 7.4 kWh × 0.9 / 74 kWh = 9 points
    assert est.estimated and est.value == 69.0 and est.measured == 60
    assert est.added_kwh == 7.4


def test_new_reading_restarts_the_estimate():
    t = SocTracker(capacity_kwh=74, efficiency=0.9)
    t.update([r(60, 0)], energy_kwh=1000.0)
    t.update([r(60, 0)], energy_kwh=1007.4)
    est = t.update([r(68, 30)], energy_kwh=1007.4)
    assert est.value == 68 and not est.estimated
    est = t.update([r(68, 30)], energy_kwh=1008.22)
    assert est.value == 69.0


def test_older_reading_from_other_source_does_not_reset():
    t = SocTracker(capacity_kwh=74, efficiency=1.0)
    t.update([r(60, 10, "obd")], energy_kwh=10.0)
    # OBD drops out; only an older cloud reading is left.
    est = t.update([None, r(55, 0, "kia_uvo")], energy_kwh=17.4)
    assert est.source == "obd" and est.value == 70.0


def test_meter_reset_rebases():
    t = SocTracker(capacity_kwh=50, efficiency=1.0)
    t.update([r(50, 0)], energy_kwh=200.0)
    est = t.update([r(50, 0)], energy_kwh=0.5)  # meter went backwards
    assert est.value == 50 and not est.estimated
    est = t.update([r(50, 0)], energy_kwh=5.5)
    assert est.value == 60.0


def test_meter_appearing_later_starts_counting():
    t = SocTracker(capacity_kwh=50, efficiency=1.0)
    t.update([r(50, 0)], energy_kwh=None)
    t.update([r(50, 0)], energy_kwh=3.0)
    assert t.update([r(50, 0)], energy_kwh=8.0).value == 60.0


def test_estimate_caps_at_100():
    t = SocTracker(capacity_kwh=10, efficiency=1.0)
    t.update([r(95, 0)], energy_kwh=0.0)
    assert t.update([r(95, 0)], energy_kwh=5.0).value == 100.0


def test_same_time_new_value_is_a_new_reading():
    t = SocTracker(capacity_kwh=50, efficiency=1.0)
    t.update([r(50, 0)], energy_kwh=0.0)
    est = t.update([r(52, 0)], energy_kwh=5.0)
    assert est.value == 52 and not est.estimated
