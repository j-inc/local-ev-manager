"""Combine state-of-charge readings from several sources into one value.

Two jobs:

1. **Pick the freshest reading.** OBD-II over Bluetooth is near-real-time
   while the car is awake; the Hyundai/Kia cloud reports a cached value that
   can be half an hour old. Whichever source reported most recently wins; on a
   tie the source listed first wins.

2. **Fill the gaps while charging.** If a slow source is all there is, the
   car could overshoot its target by several percent before the next reading.
   When the battery's usable capacity is known and the charger reports a
   cumulative energy meter, the energy delivered since the last real reading
   is added on top of it:

       estimate = last reading + kWh since then × efficiency ÷ capacity × 100

   The estimate starts again from every new real reading, so it can never
   drift far.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .models import SocEstimate, SocReading


@dataclass(slots=True)
class _Baseline:
    reading: SocReading
    energy_kwh: float | None


class SocTracker:
    """Fuse readings and, optionally, estimate from charger energy."""

    def __init__(self, capacity_kwh: float | None = None, efficiency: float = 0.9) -> None:
        self.capacity_kwh = capacity_kwh if capacity_kwh and capacity_kwh > 0 else None
        self.efficiency = min(1.0, max(0.1, efficiency))
        self._base: _Baseline | None = None

    @staticmethod
    def freshest(readings: Iterable[SocReading | None]) -> SocReading | None:
        """Return the most recent reading; earlier sources win ties."""
        best: SocReading | None = None
        for r in readings:
            if r is None:
                continue
            if best is None or r.timestamp > best.timestamp:
                best = r
        return best

    def update(
        self, readings: Iterable[SocReading | None], energy_kwh: float | None = None
    ) -> SocEstimate | None:
        """Take the latest readings and meter value; return the best estimate."""
        latest = self.freshest(readings)
        if latest is None:
            return None

        base = self._base
        if (
            base is None
            or latest.timestamp > base.reading.timestamp
            or (latest.timestamp == base.reading.timestamp and latest != base.reading)
        ):
            # A new real reading: start counting energy from here.
            self._base = base = _Baseline(latest, energy_kwh)
        elif energy_kwh is not None and (base.energy_kwh is None or energy_kwh < base.energy_kwh):
            # The meter appeared, or went backwards (charger reset / new meter):
            # count from its current value.
            base.energy_kwh = energy_kwh

        added = 0.0
        if (
            self.capacity_kwh is not None
            and energy_kwh is not None
            and base.energy_kwh is not None
            and energy_kwh > base.energy_kwh
        ):
            added = energy_kwh - base.energy_kwh

        value = base.reading.value
        if added > 0 and self.capacity_kwh is not None:
            value = min(100.0, value + added * self.efficiency / self.capacity_kwh * 100.0)

        return SocEstimate(
            value=round(value, 1),
            measured=base.reading.value,
            measured_at=base.reading.timestamp,
            source=base.reading.source,
            estimated=added > 0,
            added_kwh=round(added, 3),
        )
