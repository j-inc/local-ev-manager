"""Any sensor you choose, for cars or integrations without a dedicated source."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from ..core import SocReading
from .base import VehicleSource, reported_at, state_float


class EntitySource(VehicleSource):
    """State of charge from a chosen sensor (and, optionally, a plug sensor)."""

    key = "entity"
    label = "Sensor"

    def __init__(self, hass: HomeAssistant, soc_entity: str, plug_entity: str | None = None) -> None:
        super().__init__(hass, None)
        self._soc = soc_entity
        self._plug = plug_entity

    def resolve(self) -> None:
        self.slots = {"soc": self._soc}
        if self._plug:
            self.slots["plugged"] = self._plug

    def soc(self) -> SocReading | None:
        value = state_float(self.hass, self._soc)
        if value is None:
            return None
        return SocReading(value, reported_at(self.hass.states.get(self._soc)), self.key)
