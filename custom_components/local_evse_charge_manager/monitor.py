"""The charge monitor: the read-only half of the integration.

Reads the car through the vehicle sources, picks the best state of charge and
works out a status for the entities and the dashboard card. That is all it can
do: it has no charger, calls no services and never wakes the car.

:class:`~.manager.ChargeManager` builds on it to add charging control. Which of
the two runs is chosen at setup (``CONF_MODE``) and can be changed later with
*Reconfigure*.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import EVALUATE_INTERVAL_SECONDS, MODE_MONITOR
from .core import SocEstimate, SocTracker, Status
from .core.status import derive_monitor_status
from .vehicle import VehicleSource, build_sources

_LOGGER = logging.getLogger(__name__)

WATCHED_PLATFORMS = {"ocpp", "kia_uvo", "elm327_obdii_ble"}


class ChargeMonitor:
    """Follows one car without controlling anything."""

    mode = MODE_MONITOR

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.sources: list[VehicleSource] = build_sources(hass, entry.data)
        self.tracker = SocTracker()
        self.data_snapshot = dict(entry.data)
        self.options_snapshot = dict(entry.options)

        # Outputs of the last evaluation
        self.soc: SocEstimate | None = None
        self.plugged: bool | None = None
        self.charging: bool | None = None
        self.status: Status | None = None

        self._listeners: list[Callable[[], None]] = []
        self._unsub_state: CALLBACK_TYPE | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._lock = asyncio.Lock()
        self._debouncer = Debouncer(hass, _LOGGER, cooldown=1.0, immediate=True, function=self.async_evaluate)

    @property
    def model(self) -> str:
        """What the device page shows as the model."""
        return "Read-only · " + " + ".join(s.label for s in self.sources)

    # ----- lifecycle ---------------------------------------------------------

    async def async_setup(self) -> None:
        self._resolve()
        self._unsubs.append(self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._on_registry_updated))
        self._unsubs.append(
            async_track_time_interval(self.hass, self._on_interval, timedelta(seconds=EVALUATE_INTERVAL_SECONDS))
        )
        if self.hass.is_running:
            self.hass.async_create_task(self.async_evaluate())
        else:
            self._unsubs.append(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._on_started))

    async def async_unload(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        self._debouncer.async_cancel()

    def _resolve_adapters(self) -> None:
        """Find the entities to read."""
        for source in self.sources:
            source.resolve()

    def _tracked_entities(self) -> set[str]:
        """Entities whose changes trigger an evaluation."""
        return set().union(*(s.tracked_entities() for s in self.sources))

    def _resolve(self) -> None:
        self._resolve_adapters()
        if self._unsub_state:
            self._unsub_state()
        self._unsub_state = async_track_state_change_event(
            self.hass, sorted(self._tracked_entities()), self._on_state_change
        )

    @callback
    def _on_started(self, _event: Event) -> None:
        self._resolve()
        self.hass.async_create_task(self.async_evaluate())

    @callback
    def _on_registry_updated(self, event: Event) -> None:
        # An entity we use (or could use) was added, removed or renamed.
        entity_id = event.data.get("entity_id")
        old_id = event.data.get("old_entity_id")
        tracked = self._tracked_entities()
        entry = er.async_get(self.hass).async_get(entity_id) if entity_id else None
        if entity_id in tracked or old_id in tracked or (entry is not None and entry.platform in WATCHED_PLATFORMS):
            self._resolve()
            self.schedule_evaluate()

    @callback
    def _on_state_change(self, _event: Event) -> None:
        self.schedule_evaluate()

    @callback
    def _on_interval(self, _now: datetime) -> None:
        self.schedule_evaluate()

    @callback
    def schedule_evaluate(self) -> None:
        self.hass.async_create_task(self._debouncer.async_call())

    # ----- listeners (entities) ----------------------------------------------

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(update)

        @callback
        def remove() -> None:
            self._listeners.remove(update)

        return remove

    @callback
    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    # ----- evaluation ----------------------------------------------------------------

    @staticmethod
    def _vote(votes: list[bool | None]) -> bool | None:
        """True if any source says so, None if none can tell."""
        known = [v for v in votes if v is not None]
        return any(known) if known else None

    async def async_evaluate(self) -> None:
        async with self._lock:
            await self._evaluate(dt_util.utcnow())
        self._notify()

    async def _evaluate(self, now: datetime) -> None:
        self.soc = self.tracker.update(s.soc() for s in self.sources)
        self.charging = self._vote([s.charging() for s in self.sources])
        self.plugged = self._vote([s.plugged() for s in self.sources])
        if self.charging:
            self.plugged = True
        self.status = derive_monitor_status(
            self.soc.value if self.soc else None, self.plugged, self.charging, self._reported_car_limit()
        )

    def _reported_car_limit(self) -> float | None:
        """The charge limit set in the car, if a source reports it."""
        return next((v for s in self.sources if (v := s.car_limit()) is not None), None)

    # ----- for entities, the card and diagnostics ---------------------------------------

    def card_attributes(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "car_limit": self._reported_car_limit(),
            "soc": self.soc.value if self.soc else None,
            "soc_source": self.soc.source if self.soc else None,
            "soc_estimated": self.soc.estimated if self.soc else None,
            "soc_measured_at": self.soc.measured_at.isoformat() if self.soc else None,
            "plugged": self.plugged,
            "charging": self.charging,
            "vehicle_devices": {src.key: src.device_id for src in self.sources if src.device_id},
            "vehicle_entities": {src.key: dict(src.slots) for src in self.sources},
            "config_entry_id": self.entry.entry_id,
        }

    def diagnostics(self) -> dict[str, Any]:
        """The state behind the last evaluation."""
        return {"mode": self.mode, "status": self.status.value if self.status else None}
