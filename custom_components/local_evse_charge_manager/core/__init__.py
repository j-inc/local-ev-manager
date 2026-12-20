"""Home Assistant–free core of the charge manager.

Everything in this package is plain Python: no ``homeassistant`` imports, no
I/O, no clocks it doesn't get told about. The Home Assistant side feeds it
readings and carries out its decisions. That keeps the logic that decides
whether your car charges easy to read and fully unit-testable.
"""

from .models import ChargerState, Decision, SocEstimate, SocReading, Status
from .policy import ChargePolicy, Evaluation, PolicySettings, TripState
from .soc import SocTracker

__all__ = [
    "ChargePolicy",
    "ChargerState",
    "Decision",
    "Evaluation",
    "PolicySettings",
    "SocEstimate",
    "SocReading",
    "SocTracker",
    "Status",
    "TripState",
]
