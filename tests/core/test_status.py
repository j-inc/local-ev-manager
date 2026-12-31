"""The read-only status, worked out from the car alone."""

from core.models import Status
from core.status import derive_monitor_status
import pytest


@pytest.mark.parametrize(
    ("soc", "plugged", "charging", "limit", "expected"),
    [
        (60, True, True, 90, Status.CHARGING),
        (None, None, True, None, Status.CHARGING),
        (None, True, False, 90, Status.NO_DATA),
        (60, None, None, 90, None),  # nothing says whether it's plugged in
        (60, False, False, 90, Status.UNPLUGGED),
        (90, True, False, 90, Status.COMPLETE),
        (89, True, False, 90, Status.PLUGGED),
        (100, True, False, None, Status.PLUGGED),
    ],
)
def test_monitor_status(soc, plugged, charging, limit, expected) -> None:
    assert derive_monitor_status(soc, plugged, charging, limit) == expected
