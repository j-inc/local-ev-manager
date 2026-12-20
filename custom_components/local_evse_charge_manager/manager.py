"""The charge manager: wires vehicle sources and a charger to the core policy.

Flow, every time a relevant entity changes (and once a minute regardless):

1. read the state of charge from every vehicle source and the charger's energy
   meter → :class:`~.core.SocTracker` → one best estimate;
2. read the charger's state and work out whether the car is plugged in;
3. ask :class:`~.core.ChargePolicy` what to do;
4. carry it out through the charger adapter, once. A command is sent again
   only if the charger visibly hasn't acted on it, at most every
   ``reassert_seconds`` and :data:`~.const.MAX_REASSERTS` times.

The manager only ever lifts a hold it placed itself, so it doesn't fight
other automations (solar charging, tariffs) that pause the charger.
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
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .charger import ChargerAdapter, build_charger
from .const import (
    CONF_CAPACITY,
    CONF_CAR_LIMIT,
    CONF_CLOUD_REFRESH,
    CONF_DAILY_LIMIT,
    CONF_DRIVE_DROP,
    CONF_EFFICIENCY,
    CONF_MIN_TARGET,
    CONF_RESUME_MARGIN,
    CONF_UNKNOWN_SOC,
    DEFAULT_CAR_LIMIT,
    DEFAULT_CLOUD_REFRESH,
    DEFAULT_DAILY_LIMIT,
    DEFAULT_DRIVE_DROP,
    DEFAULT_EFFICIENCY,
    DEFAULT_MIN_TARGET,
    DEFAULT_RESUME_MARGIN,
    DEFAULT_UNKNOWN_SOC,
    DOMAIN,
    EVALUATE_INTERVAL_SECONDS,
    MAX_REASSERTS,
    STORAGE_VERSION,
)
from .core import (
    ChargePolicy,
    ChargerState,
    Decision,
    Evaluation,
    PolicySettings,
    SocEstimate,
    SocTracker,
    Status,
)
from .core.status import derive_status
from .vehicle import VehicleSource, build_sources

_LOGGER = logging.getLogger(__name__)

EVENT_TRIP_ENDED = f"{DOMAIN}_trip_ended"
EVENT_COMMAND = f"{DOMAIN}_command"
RETRY_AFTER_ERROR = timedelta(seconds=30)
WATCHED_PLATFORMS = {"ocpp", "kia_uvo", "elm327_obdii_ble"}


def settings_from_options(options: dict[str, Any]) -> PolicySettings:
    return PolicySettings(
        car_limit=int(options.get(CONF_CAR_LIMIT, DEFAULT_CAR_LIMIT)),
        daily_limit=int(options.get(CONF_DAILY_LIMIT, DEFAULT_DAILY_LIMIT)),
        min_target=int(options.get(CONF_MIN_TARGET, DEFAULT_MIN_TARGET)),
        drive_drop=float(options.get(CONF_DRIVE_DROP, DEFAULT_DRIVE_DROP)),
        resume_margin=float(options.get(CONF_RESUME_MARGIN, DEFAULT_RESUME_MARGIN)),
        unknown_soc=options.get(CONF_UNKNOWN_SOC, DEFAULT_UNKNOWN_SOC),
    )


class ChargeManager:
    """Runs one car + charger pair."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.sources: list[VehicleSource] = build_sources(hass, entry.data)
        self.charger: ChargerAdapter = build_charger(hass, entry.data, entry.options)
        self.policy = ChargePolicy(settings_from_options(entry.options))
        self.tracker = SocTracker(entry.options.get(CONF_CAPACITY), entry.options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY))
        self.options_snapshot = dict(entry.options)
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")

        # User-facing state
        self.enabled = True
        self.requested_target: int | None = None  # the slider position before Confirm

        # Outputs of the last evaluation
        self.soc: SocEstimate | None = None
        self.charger_state = ChargerState.UNKNOWN
        self.plugged: bool | None = None
        self.evaluation: Evaluation | None = None
        self.status = Status.WAITING
        self.estimated_completion: datetime | None = None

        # Command bookkeeping
        self.held_by_us = False  # a hold we placed is in effect
        self._resume_pending = False  # we lifted a hold; still waiting to see charging resume
        self._last_command_at: datetime | None = None
        self._reasserts = 0
        self._retry_at: datetime | None = None
        self._retry_state: ChargerState | None = None
        self.last_error: str | None = None
        self.last_command: dict[str, Any] | None = None
        self._last_cloud_refresh: datetime | None = None

        self._listeners: list[Callable[[], None]] = []
        self._unsub_state: CALLBACK_TYPE | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._lock = asyncio.Lock()
        self._debouncer = Debouncer(hass, _LOGGER, cooldown=1.0, immediate=True, function=self.async_evaluate)

    # ----- lifecycle ---------------------------------------------------------

    async def async_setup(self) -> None:
        data = await self._store.async_load() or {}
        self.policy.restore(data.get("policy"))
        self.enabled = data.get("enabled", True)
        self.requested_target = data.get("requested_target")
        self.held_by_us = bool(data.get("held_by_us"))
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
        await self._store.async_save(self._stored())

    def _resolve(self) -> None:
        for source in self.sources:
            source.resolve()
        self.charger.resolve()
        if self._unsub_state:
            self._unsub_state()
        ids = set(self.charger.tracked_entities())
        for source in self.sources:
            ids |= source.tracked_entities()
        self._unsub_state = async_track_state_change_event(self.hass, sorted(ids), self._on_state_change)

    @callback
    def _on_started(self, _event: Event) -> None:
        self._resolve()
        self.hass.async_create_task(self.async_evaluate())

    @callback
    def _on_registry_updated(self, event: Event) -> None:
        # An entity we use (or could use) was added, removed or renamed.
        entity_id = event.data.get("entity_id")
        old_id = event.data.get("old_entity_id")
        tracked = self.charger.tracked_entities().union(*(s.tracked_entities() for s in self.sources))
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

    # ----- persistence -----------------------------------------------------------

    def _stored(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "enabled": self.enabled,
            "requested_target": self.requested_target,
            "held_by_us": self.held_by_us,
        }

    def _save(self) -> None:
        self._store.async_delay_save(self._stored, 5)

    # ----- commands from the UI ------------------------------------------------------

    @property
    def target(self) -> int:
        return self.policy.active_target

    async def async_set_target(self, value: float) -> int:
        """Confirm a new charge target (the slider's Confirm button)."""
        soc = self.soc.value if self.soc else None
        applied = self.policy.set_target(value, soc, dt_util.utcnow())
        self.requested_target = applied
        _LOGGER.info("Charge target set to %s%% (daily limit %s%%)", applied, self.policy.settings.daily_limit)
        self._save()
        await self.async_evaluate()
        return applied

    async def async_reset_target(self) -> None:
        """Go back to the daily limit."""
        self.policy.reset(dt_util.utcnow())
        self.requested_target = self.policy.active_target
        self._save()
        await self.async_evaluate()

    @callback
    def set_requested(self, value: float) -> None:
        """Move the slider without confirming."""
        self.requested_target = self.policy.settings.clamp(value)
        self._save()
        self._notify()

    async def async_set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self._save()
        await self.async_evaluate()

    async def async_apply_options(self, options: dict[str, Any]) -> None:
        """New limits or behaviour from the options flow or a number entity."""
        self.policy.update_settings(settings_from_options(options))
        self.tracker.capacity_kwh = options.get(CONF_CAPACITY) or None
        self.tracker.efficiency = float(options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY))
        if self.requested_target is not None:
            self.requested_target = self.policy.settings.clamp(self.requested_target)
        self._save()
        await self.async_evaluate()

    # ----- evaluation ----------------------------------------------------------------

    def _plugged(self) -> bool | None:
        from_charger = self.charger_state.plugged_in
        if from_charger is not None:
            return from_charger
        votes = [p for s in self.sources if (p := s.plugged()) is not None]
        if any(votes):
            return True
        return False if votes else None

    async def async_evaluate(self) -> None:
        async with self._lock:
            now = dt_util.utcnow()
            self.soc = self.tracker.update((s.soc() for s in self.sources), self.charger.energy_kwh())
            self.charger_state = self.charger.state()
            self.plugged = self._plugged()
            charging = self.charger_state.delivering or any(s.charging() for s in self.sources)
            ev = self.policy.evaluate(
                self.soc.value if self.soc else None,
                self.plugged,
                charging=charging,
                enabled=self.enabled,
                now=now,
            )
            if ev.trip_ended:
                _LOGGER.info("Back to the daily limit of %s%%: the car was driven", ev.target)
                self.requested_target = ev.target
                self.hass.bus.async_fire(EVENT_TRIP_ENDED, {"entry_id": self.entry.entry_id, **(self.policy.last_trip or {})})
            if self.requested_target is None:
                self.requested_target = ev.target
            self.evaluation = ev
            self.status = derive_status(ev, self.charger_state)
            self.estimated_completion = self._eta(now)
            await self._apply(ev.decision, now)
            await self._maybe_refresh_cloud(now)
            self._save()
        self._notify()

    def _eta(self, now: datetime) -> datetime | None:
        """When the car should reach the target, from power and battery size."""
        cap = self.tracker.capacity_kwh
        power = self.charger.power_kw()
        if not (self.soc and cap and power and power > 0.3 and self.charger_state.delivering):
            return None
        goal = min(self.target, self.policy.settings.car_limit)
        if self.soc.value >= goal:
            return None
        kwh = (goal - self.soc.value) / 100 * cap / self.tracker.efficiency
        return now + timedelta(hours=kwh / power)

    async def _apply(self, decision: Decision, now: datetime) -> None:
        if not self.charger.ready:
            self.last_error = "The charger's control entity wasn't found"
            return
        if self._retry_at and now < self._retry_at and self.charger_state is self._retry_state:
            return

        send: Decision | None = None
        if decision is Decision.HOLD:
            if not self.held_by_us:
                send = Decision.HOLD
            elif self._due_reassert(decision, now):
                send = Decision.HOLD
        elif decision is Decision.CHARGE:
            self._resume_pending = self._resume_pending and not self.charger.obeys(decision)
            if self.held_by_us:
                send = Decision.CHARGE
            elif self._resume_pending and self._due_reassert(decision, now):
                send = Decision.CHARGE
        elif decision is Decision.RELEASE and self.held_by_us:
            send = Decision.RELEASE

        if send is None:
            return
        repeat = self._last_command_at is not None and self.last_command and self.last_command.get("command") == send
        try:
            if send is Decision.HOLD:
                await self.charger.async_hold()
            elif send is Decision.CHARGE:
                await self.charger.async_charge()
            else:
                await self.charger.async_release()
        except Exception as err:  # noqa: BLE001 - keep running; report and retry later
            self.last_error = f"{send.value} failed: {err}"
            self._retry_at = now + RETRY_AFTER_ERROR
            self._retry_state = self.charger_state
            _LOGGER.warning("Couldn't %s charging: %s", send.value, err)
            return

        self.last_error = None
        self._retry_at = None
        self._reasserts = self._reasserts + 1 if repeat else 0
        self._last_command_at = now
        self.held_by_us = send is Decision.HOLD
        self._resume_pending = send is Decision.CHARGE
        self.last_command = {"command": send, "at": now.isoformat(), "soc": self.soc.value if self.soc else None}
        _LOGGER.info("Sent %s to the charger (target %s%%, SoC %s)", send.value, self.target, self.last_command["soc"])
        self.hass.bus.async_fire(EVENT_COMMAND, {"entry_id": self.entry.entry_id, **self.last_command})

    def _due_reassert(self, decision: Decision, now: datetime) -> bool:
        if self.charger.obeys(decision):
            self._reasserts = 0
            return False
        if self._reasserts >= MAX_REASSERTS:
            self.last_error = f"The charger hasn't acted on '{decision.value}' after {MAX_REASSERTS} retries"
            return False
        last = self._last_command_at
        return last is None or now - last >= timedelta(seconds=self.charger.reassert_seconds)

    async def _maybe_refresh_cloud(self, now: datetime) -> None:
        minutes = int(self.entry.options.get(CONF_CLOUD_REFRESH, DEFAULT_CLOUD_REFRESH) or 0)
        if minutes <= 0 or not self.charger_state.delivering or self.target >= self.policy.settings.car_limit:
            return
        if self._last_cloud_refresh and now - self._last_cloud_refresh < timedelta(minutes=minutes):
            return
        # Only worth it when no source is reading the car live.
        if self.soc and now - self.soc.measured_at < timedelta(minutes=minutes):
            return
        self._last_cloud_refresh = now
        for source in self.sources:
            self.hass.async_create_task(source.async_refresh())

    # ----- for entities, the card and diagnostics ---------------------------------------

    def card_attributes(self) -> dict[str, Any]:
        s = self.policy.settings
        trip = self.policy.trip
        devices = {src.key: src.device_id for src in self.sources if src.device_id}
        return {
            "target": self.target,
            "requested_target": self.requested_target,
            "daily_limit": s.daily_limit,
            "car_limit": s.car_limit,
            "min_target": s.min_target,
            "trip_active": trip is not None,
            "trip_target": trip.target if trip else None,
            "trip_set_at": trip.set_at.isoformat() if trip else None,
            "soc": self.soc.value if self.soc else None,
            "soc_source": self.soc.source if self.soc else None,
            "soc_estimated": self.soc.estimated if self.soc else None,
            "soc_measured_at": self.soc.measured_at.isoformat() if self.soc else None,
            "charger_state": self.charger_state.value,
            "plugged": self.plugged,
            "power_kw": self.charger.power_kw(),
            "held_by_us": self.held_by_us,
            "estimated_completion": self.estimated_completion.isoformat() if self.estimated_completion else None,
            "last_error": self.last_error,
            "vehicle_devices": devices,
            "vehicle_entities": {src.key: dict(src.slots) for src in self.sources},
            "charger_entities": dict(self.charger.slots),
            "config_entry_id": self.entry.entry_id,
        }
