"""Turn what is known about the car and charger into one status."""

from __future__ import annotations

from .models import ChargerState, Decision, Status
from .policy import Evaluation


def derive_status(evaluation: Evaluation, charger: ChargerState) -> Status:
    """The single status shown to the user."""
    if evaluation.reason == "disabled":
        return Status.DISABLED
    if charger is ChargerState.UNAVAILABLE:
        return Status.CHARGER_OFFLINE
    if charger is ChargerState.FAULTED:
        return Status.FAULT
    if evaluation.reason == "unplugged":
        return Status.UNPLUGGED
    if evaluation.decision is Decision.HOLD:
        return Status.HOLDING
    if charger is ChargerState.CHARGING:
        return Status.CHARGING
    if evaluation.reason == "no_soc":
        return Status.NO_DATA
    if charger is ChargerState.SUSPENDED_EV:
        return Status.COMPLETE
    return Status.WAITING


def derive_monitor_status(
    soc: float | None, plugged: bool | None, charging: bool | None, car_limit: float | None = None
) -> Status | None:
    """The status in read-only mode, from the car alone. None if it can't be told."""
    if charging:
        return Status.CHARGING
    if soc is None:
        return Status.NO_DATA
    if plugged is None:
        return None
    if not plugged:
        return Status.UNPLUGGED
    if car_limit is not None and soc >= car_limit:
        return Status.COMPLETE
    return Status.PLUGGED
