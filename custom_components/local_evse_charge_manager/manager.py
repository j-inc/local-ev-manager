"""The charge manager: the monitor, plus a charger and the core policy.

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

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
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
    MAX_REASSERTS,
    MODE_CONTROL,
    STORAGE_VERSION,
)
from .core import (
    ChargePolicy,
    ChargerState,
    Decision,
    Evaluation,
    PolicySettings,
    SocTracker,
    Status,
)
from .core.status import derive_status
from .monitor import ChargeMonitor

_LOGGER = logging.getLogger(__name__)

EVENT_TRIP_ENDED = f"{DOMAIN}_trip_ended"
EVENT_COMMAND = f"{DOMAIN}_command"
RETRY_AFTER_ERROR = timedelta(seconds=30)


def settings_from_options(options: dict[str, Any]) -> PolicySettings:
    return PolicySettings(
        car_limit=int(options.get(CONF_CAR_LIMIT, DEFAULT_CAR_LIMIT)),
        daily_limit=int(options.get(CONF_DAILY_LIMIT, DEFAULT_DAILY_LIMIT)),
        min_target=int(options.get(CONF_MIN_TARGET, DEFAULT_MIN_TARGET)),
        drive_drop=float(options.get(CONF_DRIVE_DROP, DEFAULT_DRIVE_DROP)),
        resume_margin=float(options.get(CONF_RESUME_MARGIN, DEFAULT_RESUME_MARGIN)),
        unknown_soc=options.get(CONF_UNKNOWN_SOC, DEFAULT_UNKNOWN_SOC),
    )


def policy_store(hass: HomeAssistant, entry: ConfigEntry) -> Store[dict[str, Any]]:
    """Where the trip target and any hold are kept across restarts."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")


class ChargeManager(ChargeMonitor):
    """Runs one car + charger pair."""

    mode = MODE_CONTROL

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, entry)
        self.charger: ChargerAdapter = build_charger(hass, entry.data, entry.options)
        self.policy = ChargePolicy(settings_from_options(entry.options))
        self.tracker = SocTracker(entry.options.get(CONF_CAPACITY), entry.options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY))
        self._store = policy_store(hass, entry)

        # User-facing state
        self.enabled = True
        self.requested_target: int | None = None  # the slider position before Confirm

        # Outputs of the last evaluation
        self.charger_state = ChargerState.UNKNOWN
        self.evaluation: Evaluation | None = None
        self.status: Status = Status.WAITING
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

        self._released = False  # control is ending: send nothing more

    @property
    def model(self) -> str:
        return f"{self.charger.label} · " + " + ".join(s.label for s in self.sources)

    # ----- lifecycle ---------------------------------------------------------

    async def async_setup(self) -> None:
        data = await self._store.async_load() or {}
        self.policy.restore(data.get("policy"))
        self.enabled = data.get("enabled", True)
        self.requested_target = data.get("requested_target")
        self.held_by_us = bool(data.get("held_by_us"))
        await super().async_setup()

    async def async_unload(self) -> None:
        await super().async_unload()
        await self._store.async_save(self._stored())

    async def async_release_control(self) -> None:
        """Lift any hold before control ends, so the charger isn't left suspended.

        Raises if the charger can't take the command; control then carries on.
        """
        async with self._lock:
            if self.held_by_us:
                if self.charger.state() is ChargerState.UNAVAILABLE:
                    # Commands to an offline charger can be skipped silently.
                    raise HomeAssistantError("The charger is offline")
                await self.charger.async_release()
                self.held_by_us = False
                self._resume_pending = False
            self._released = True

    def _resolve_adapters(self) -> None:
        super()._resolve_adapters()
        self.charger.resolve()

    def _tracked_entities(self) -> set[str]:
        return super()._tracked_entities() | self.charger.tracked_entities()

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

    async def _evaluate(self, now: datetime) -> None:
        self.soc = self.tracker.update((s.soc() for s in self.sources), self.charger.energy_kwh())
        self.charger_state = self.charger.state()
        self.plugged = self.charger_state.plugged_in
        if self.plugged is None:
            self.plugged = self._vote([s.plugged() for s in self.sources])
        self.charging = self.charger_state.delivering or any(s.charging() for s in self.sources)
        ev = self.policy.evaluate(
            self.soc.value if self.soc else None,
            self.plugged,
            charging=self.charging,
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
        if self._released:
            return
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
        return {
            **super().card_attributes(),
            "target": self.target,
            "requested_target": self.requested_target,
            "daily_limit": s.daily_limit,
            "car_limit": s.car_limit,
            "min_target": s.min_target,
            "trip_active": trip is not None,
            "trip_target": trip.target if trip else None,
            "trip_set_at": trip.set_at.isoformat() if trip else None,
            "charger_state": self.charger_state.value,
            "power_kw": self.charger.power_kw(),
            "held_by_us": self.held_by_us,
            "estimated_completion": self.estimated_completion.isoformat() if self.estimated_completion else None,
            "last_error": self.last_error,
            "charger_entities": dict(self.charger.slots),
        }

    def diagnostics(self) -> dict[str, Any]:
        ev = self.evaluation
        settings = self.policy.settings
        return {
            **super().diagnostics(),
            "evaluation": {"decision": ev.decision.value, "target": ev.target, "reason": ev.reason} if ev else None,
            "policy": self.policy.to_dict(),
            "settings": {k: getattr(settings, k) for k in settings.__slots__},
            "charger": {
                **self.charger.describe(),
                "state": self.charger_state.value,
                "power_kw": self.charger.power_kw(),
                "energy_kwh": self.charger.energy_kwh(),
            },
            "held_by_us": self.held_by_us,
            "last_command": self.last_command,
            "last_error": self.last_error,
        }
