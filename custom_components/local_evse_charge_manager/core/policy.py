"""The charge policy: how far to charge, and when to go back to the daily limit.

Two limits matter:

* **Car limit** – the charge limit set inside the car (often 90 or 100 %).
  The car stops by itself there, so the manager never needs to.
* **Daily limit** – how far you want to charge on an ordinary day (say 70 %).
  The manager suspends the charging session when the car reaches it.

**Trip targets.** Moving the slider to anything other than the daily limit
and confirming sets a *trip target*, for example 90 % before a road trip. The
manager charges to it, and goes back to the daily limit on its own once the
car has been used:

1. the trip target has *taken effect* – the car charged while it was set, or
   was already at or past it when it was set; then
2. the car was unplugged; then
3. the state of charge dropped by at least ``drive_drop`` points below the
   highest value seen since the target was set.

Step 1 stops a quick errand *before* the trip charge from cancelling the
target. Step 2 stops slow standby drain while plugged in from cancelling it.

**Holding.** When the car reaches the active target, the policy returns
``HOLD`` and the charger suspends the session. It returns ``CHARGE`` again
only once the car has dropped ``resume_margin`` points below the target, so
small changes in the reading don't switch charging on and off.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from typing import Any

from .models import Decision

UNKNOWN_SOC_CHARGE = "charge"
UNKNOWN_SOC_HOLD = "hold"


@dataclass(slots=True)
class PolicySettings:
    """User settings for the policy."""

    car_limit: int = 100
    daily_limit: int = 70
    min_target: int = 20
    drive_drop: float = 5.0
    resume_margin: float = 2.0
    unknown_soc: str = UNKNOWN_SOC_CHARGE  # what to do when plugged in but no SoC is known

    def __post_init__(self) -> None:
        self.car_limit = int(max(1, min(100, self.car_limit)))
        self.min_target = int(max(0, min(self.car_limit, self.min_target)))
        self.daily_limit = int(max(self.min_target, min(self.car_limit, self.daily_limit)))
        self.drive_drop = max(0.5, float(self.drive_drop))
        self.resume_margin = max(0.0, float(self.resume_margin))
        if self.unknown_soc not in (UNKNOWN_SOC_CHARGE, UNKNOWN_SOC_HOLD):
            self.unknown_soc = UNKNOWN_SOC_CHARGE

    def clamp(self, target: float) -> int:
        """Round a requested target and keep it between the minimum and the car limit."""
        return int(max(self.min_target, min(self.car_limit, round(target))))


@dataclass(slots=True)
class TripState:
    """A one-off target that replaces the daily limit until the car is used."""

    target: int
    set_at: datetime
    soc_at_set: float | None = None
    peak_soc: float | None = None
    took_effect: bool = False  # charged toward it, or already past it when set
    unplugged_since: bool = False  # unplugged after it took effect

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["set_at"] = self.set_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TripState:
        return cls(
            target=int(data["target"]),
            set_at=datetime.fromisoformat(data["set_at"]),
            soc_at_set=data.get("soc_at_set"),
            peak_soc=data.get("peak_soc"),
            took_effect=bool(data.get("took_effect")),
            unplugged_since=bool(data.get("unplugged_since")),
        )


@dataclass(frozen=True, slots=True)
class Evaluation:
    """The outcome of one policy evaluation."""

    decision: Decision
    target: int
    reason: str
    trip_ended: bool = False


@dataclass(slots=True)
class _State:
    trip: TripState | None = None
    holding: bool = False
    last_trip: dict[str, Any] | None = field(default=None)


class ChargePolicy:
    """Decides, from the state of charge and plug state, whether to charge."""

    def __init__(self, settings: PolicySettings | None = None) -> None:
        self.settings = settings or PolicySettings()
        self._s = _State()

    # ----- persistence -------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "trip": self._s.trip.to_dict() if self._s.trip else None,
            "holding": self._s.holding,
            "last_trip": self._s.last_trip,
        }

    def restore(self, data: dict[str, Any] | None) -> None:
        if not data:
            return
        try:
            trip = TripState.from_dict(data["trip"]) if data.get("trip") else None
        except (KeyError, TypeError, ValueError):
            trip = None
        self._s = _State(trip=trip, holding=bool(data.get("holding")), last_trip=data.get("last_trip"))

    # ----- read-only view ----------------------------------------------

    @property
    def trip(self) -> TripState | None:
        return self._s.trip

    @property
    def holding(self) -> bool:
        return self._s.holding

    @property
    def last_trip(self) -> dict[str, Any] | None:
        """The most recent trip target that ended, and why."""
        return self._s.last_trip

    @property
    def active_target(self) -> int:
        trip = self._s.trip
        if trip is None:
            return self.settings.daily_limit
        return self.settings.clamp(trip.target)

    # ----- commands ----------------------------------------------------

    def update_settings(self, settings: PolicySettings) -> None:
        self.settings = settings
        trip = self._s.trip
        if trip is not None and self.settings.clamp(trip.target) == settings.daily_limit:
            self._end_trip(trip, "matches_daily_limit", None)

    def set_target(self, target: float, soc: float | None, now: datetime) -> int:
        """Confirm a new target. Returns the target actually applied."""
        value = self.settings.clamp(target)
        if value == self.settings.daily_limit:
            if self._s.trip is not None:
                self._end_trip(self._s.trip, "set_to_daily_limit", now)
            return value
        self._s.trip = TripState(
            target=value,
            set_at=now,
            soc_at_set=soc,
            peak_soc=soc,
            took_effect=soc is not None and soc >= value,
        )
        return value

    def reset(self, now: datetime | None = None) -> None:
        """Go back to the daily limit now."""
        if self._s.trip is not None:
            self._end_trip(self._s.trip, "reset", now)

    def _end_trip(self, trip: TripState, reason: str, now: datetime | None) -> None:
        self._s.last_trip = {
            "target": trip.target,
            "set_at": trip.set_at.isoformat(),
            "ended_at": now.isoformat() if now else None,
            "reason": reason,
            "peak_soc": trip.peak_soc,
        }
        self._s.trip = None

    # ----- evaluation --------------------------------------------------

    def evaluate(
        self,
        soc: float | None,
        plugged: bool | None,
        *,
        charging: bool = False,
        enabled: bool = True,
        now: datetime | None = None,
    ) -> Evaluation:
        """Decide what the charger should do.

        ``plugged`` is None when no source can tell whether the car is
        connected; the policy then assumes it might be.
        """
        trip_ended = self._track_trip(soc, plugged, charging, now)
        target = self.active_target
        s = self.settings

        if not enabled:
            self._s.holding = False
            return Evaluation(Decision.RELEASE, target, "disabled", trip_ended)
        if plugged is False:
            self._s.holding = False
            return Evaluation(Decision.RELEASE, target, "unplugged", trip_ended)
        if target >= s.car_limit:
            # The car stops at its own limit; nothing for us to do.
            self._s.holding = False
            return Evaluation(Decision.CHARGE, target, "car_limit", trip_ended)
        if soc is None:
            hold = s.unknown_soc == UNKNOWN_SOC_HOLD
            self._s.holding = hold
            return Evaluation(Decision.HOLD if hold else Decision.CHARGE, target, "no_soc", trip_ended)

        if self._s.holding:
            hold = soc > target - s.resume_margin
        else:
            hold = soc >= target
        self._s.holding = hold
        if hold:
            return Evaluation(Decision.HOLD, target, "at_target", trip_ended)
        return Evaluation(Decision.CHARGE, target, "below_target", trip_ended)

    def _track_trip(
        self, soc: float | None, plugged: bool | None, charging: bool, now: datetime | None
    ) -> bool:
        trip = self._s.trip
        if trip is None:
            return False
        target = self.settings.clamp(trip.target)

        if soc is not None:
            if trip.peak_soc is None or soc > trip.peak_soc:
                trip.peak_soc = soc
            if trip.soc_at_set is None:
                trip.soc_at_set = soc
            if soc >= target or soc >= trip.soc_at_set + 1:
                trip.took_effect = True
        if charging:
            trip.took_effect = True

        if trip.took_effect and plugged is not True:
            # Unplugged (or no way to know): the car may be out driving.
            trip.unplugged_since = True

        if (
            trip.took_effect
            and trip.unplugged_since
            and soc is not None
            and trip.peak_soc is not None
            and trip.peak_soc - soc >= self.settings.drive_drop
        ):
            self._end_trip(trip, "driven", now)
            return True
        return False

    def with_settings(self, **changes: Any) -> PolicySettings:
        """A copy of the settings with some values changed (validated)."""
        merged = replace(self.settings, **changes)
        merged.__post_init__()
        return merged
