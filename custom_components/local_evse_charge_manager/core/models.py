"""Plain data types shared by the core and the Home Assistant adapters."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ChargerState(StrEnum):
    """What the charger (EVSE) reports, normalised across charger types.

    These follow the OCPP 1.6 connector statuses, which most other chargers
    can be mapped onto.
    """

    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"  # charger offline or out of service
    UNPLUGGED = "unplugged"  # OCPP "Available": nothing connected
    PLUGGED = "plugged"  # OCPP "Preparing"/"Finishing": connected, no energy flowing
    CHARGING = "charging"
    SUSPENDED_EV = "suspended_ev"  # the car is declining energy (its own limit or schedule)
    SUSPENDED_EVSE = "suspended_evse"  # the charger is withholding energy
    FAULTED = "faulted"

    @property
    def plugged_in(self) -> bool | None:
        """Whether a car is connected, or None if the state can't tell."""
        if self in (ChargerState.UNKNOWN, ChargerState.UNAVAILABLE, ChargerState.FAULTED):
            return None
        return self is not ChargerState.UNPLUGGED

    @property
    def delivering(self) -> bool:
        """Whether energy is flowing."""
        return self is ChargerState.CHARGING


class Decision(StrEnum):
    """What the policy wants the charger to do."""

    CHARGE = "charge"  # let the car take energy (resume if we were holding)
    HOLD = "hold"  # suspend the session: the car is at or above its target
    RELEASE = "release"  # nothing to control (unplugged or disabled): undo any hold


class Status(StrEnum):
    """Human-facing status of the manager, shown in the UI."""

    DISABLED = "disabled"
    UNPLUGGED = "unplugged"
    CHARGING = "charging"  # charging toward the target
    HOLDING = "holding"  # suspended by us at the target
    COMPLETE = "complete"  # the car stopped by itself (its own limit)
    PLUGGED = "plugged"  # plugged in and not charging (read-only mode)
    WAITING = "waiting"  # plugged in, charging allowed, but no energy flowing yet
    NO_DATA = "no_data"  # plugged in, but no state of charge from any source
    CHARGER_OFFLINE = "charger_offline"
    FAULT = "fault"


@dataclass(frozen=True, slots=True)
class SocReading:
    """One state-of-charge reading from one vehicle data source."""

    value: float
    timestamp: datetime
    source: str


@dataclass(frozen=True, slots=True)
class SocEstimate:
    """The manager's best idea of the state of charge right now."""

    value: float
    measured: float  # the last real reading the estimate is based on
    measured_at: datetime
    source: str  # which vehicle data source the last real reading came from
    estimated: bool  # True if energy delivered since that reading was added
    added_kwh: float = 0.0  # energy counted since the last real reading
