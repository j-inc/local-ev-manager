"""Set up a car, read-only or with charging control, and change that later."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.helpers import device_registry as dr, selector as sel

from .charger import KiaUvoCloudCharger, OcppCharger
from .const import (
    CHARGER_KIA_CLOUD,
    CHARGER_OCPP,
    CHARGER_SWITCH,
    CHARGER_TYPES,
    CONF_CAPACITY,
    CONF_CAR_LIMIT,
    CONF_CHARGER_DEVICE,
    CONF_CHARGER_TYPE,
    CONF_CLOUD_REFRESH,
    CONF_CONNECTOR,
    CONF_CONTROL_METHOD,
    CONF_DAILY_LIMIT,
    CONF_DRIVE_DROP,
    CONF_EFFICIENCY,
    CONF_ENERGY_ENTITY,
    CONF_KIA_DEVICE,
    CONF_MIN_TARGET,
    CONF_MODE,
    CONF_OBD_DEVICE,
    CONF_OBD_SOC_ENTITY,
    CONF_PLUG_ENTITY,
    CONF_POWER_ENTITY,
    CONF_RESUME_CURRENT,
    CONF_RESUME_MARGIN,
    CONF_SOC_ENTITY,
    CONF_STATUS_ENTITY,
    CONF_SWITCH_ENTITY,
    CONF_UNKNOWN_SOC,
    CONF_VEHICLE_SOURCES,
    DEFAULT_CAR_LIMIT,
    DEFAULT_CLOUD_REFRESH,
    DEFAULT_DAILY_LIMIT,
    DEFAULT_DRIVE_DROP,
    DEFAULT_EFFICIENCY,
    DEFAULT_MIN_TARGET,
    DEFAULT_RESUME_MARGIN,
    DEFAULT_UNKNOWN_SOC,
    DOMAIN,
    LEGACY_MODE,
    METHOD_SESSION_LIMIT,
    MODE_CONTROL,
    MODE_MONITOR,
    MODES,
    OCPP_METHODS,
    SOURCE_KIA,
    SOURCE_OBD,
    VEHICLE_SOURCES,
)
from .manager import ChargeManager
from .vehicle import KiaUvoSource, ObdBleSource

_LOGGER = logging.getLogger(__name__)

# Where each vehicle source keeps what identifies the car.
SOURCE_ID_KEYS = {SOURCE_KIA: CONF_KIA_DEVICE, SOURCE_OBD: CONF_OBD_DEVICE}
VEHICLE_KEYS = {CONF_NAME, CONF_VEHICLE_SOURCES, CONF_OBD_DEVICE, CONF_OBD_SOC_ENTITY, CONF_KIA_DEVICE, CONF_SOC_ENTITY, CONF_PLUG_ENTITY}

PERCENT = sel.NumberSelector(sel.NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%", mode=sel.NumberSelectorMode.SLIDER))


def _select(options: list[str], key: str, multiple: bool = False) -> sel.SelectSelector:
    return sel.SelectSelector(
        sel.SelectSelectorConfig(options=options, translation_key=key, multiple=multiple, mode=sel.SelectSelectorMode.LIST)
    )


def _device(integration: str) -> sel.DeviceSelector:
    return sel.DeviceSelector(sel.DeviceSelectorConfig(integration=integration))


def _entity(domain: str | list[str], device_class: str | None = None) -> sel.EntitySelector:
    cfg: dict[str, Any] = {"domain": domain}
    if device_class:
        cfg["device_class"] = device_class
    return sel.EntitySelector(sel.EntitySelectorConfig(**cfg))


def _number(min_: float, max_: float, step: float, unit: str | None = None) -> sel.NumberSelector:
    cfg: dict[str, Any] = {"min": min_, "max": max_, "step": step, "mode": sel.NumberSelectorMode.BOX}
    if unit:
        cfg["unit_of_measurement"] = unit
    return sel.NumberSelector(sel.NumberSelectorConfig(**cfg))


def _has_devices(hass, integration: str) -> bool:
    entries = {e.entry_id for e in hass.config_entries.async_entries(integration)}
    return any(d.config_entries & entries for d in dr.async_get(hass).devices.values())


def behaviour_schema(options: dict[str, Any], *, charger_type: str | None) -> vol.Schema:
    """Options that can be changed any time."""
    o = options
    fields: dict[Any, Any] = {
        vol.Required(CONF_CAR_LIMIT, default=o.get(CONF_CAR_LIMIT, DEFAULT_CAR_LIMIT)): PERCENT,
        vol.Required(CONF_DAILY_LIMIT, default=o.get(CONF_DAILY_LIMIT, DEFAULT_DAILY_LIMIT)): PERCENT,
        vol.Required(CONF_MIN_TARGET, default=o.get(CONF_MIN_TARGET, DEFAULT_MIN_TARGET)): _number(0, 100, 1, "%"),
        vol.Required(CONF_DRIVE_DROP, default=o.get(CONF_DRIVE_DROP, DEFAULT_DRIVE_DROP)): _number(1, 50, 0.5, "%"),
        vol.Required(CONF_RESUME_MARGIN, default=o.get(CONF_RESUME_MARGIN, DEFAULT_RESUME_MARGIN)): _number(0, 20, 0.5, "%"),
        vol.Required(CONF_UNKNOWN_SOC, default=o.get(CONF_UNKNOWN_SOC, DEFAULT_UNKNOWN_SOC)): _select(["charge", "hold"], CONF_UNKNOWN_SOC),
        vol.Optional(CONF_CAPACITY, description={"suggested_value": o.get(CONF_CAPACITY)}): _number(1, 300, 0.1, "kWh"),
        vol.Required(CONF_EFFICIENCY, default=o.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY)): _number(0.5, 1, 0.01),
        vol.Required(CONF_CLOUD_REFRESH, default=o.get(CONF_CLOUD_REFRESH, DEFAULT_CLOUD_REFRESH)): _number(0, 240, 5, "min"),
    }
    if charger_type == CHARGER_OCPP:
        fields.update(
            {
                vol.Optional(CONF_CONTROL_METHOD, description={"suggested_value": o.get(CONF_CONTROL_METHOD)}): _select(
                    OCPP_METHODS, CONF_CONTROL_METHOD
                ),
                vol.Optional(CONF_RESUME_CURRENT, description={"suggested_value": o.get(CONF_RESUME_CURRENT)}): _number(6, 80, 1, "A"),
                vol.Optional(CONF_STATUS_ENTITY, description={"suggested_value": o.get(CONF_STATUS_ENTITY)}): _entity("sensor"),
                vol.Optional(CONF_POWER_ENTITY, description={"suggested_value": o.get(CONF_POWER_ENTITY)}): _entity("sensor", "power"),
                vol.Optional(CONF_ENERGY_ENTITY, description={"suggested_value": o.get(CONF_ENERGY_ENTITY)}): _entity("sensor", "energy"),
            }
        )
    return vol.Schema(fields)


def check_behaviour(data: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    if data[CONF_DAILY_LIMIT] > data[CONF_CAR_LIMIT]:
        errors[CONF_DAILY_LIMIT] = "daily_above_car"
    if data.get(CONF_MIN_TARGET, 0) > data[CONF_DAILY_LIMIT]:
        errors[CONF_MIN_TARGET] = "min_above_daily"
    return errors


class ChargeManagerConfigFlow(ConfigFlow, domain=DOMAIN):
    """One entry per car: read-only, or paired with a charger."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._pending: list[str] = []
        self._unique_id: str | None = None

    @classmethod
    @callback
    def async_supports_options_flow(cls, config_entry: ConfigEntry) -> bool:
        """Every option is about charging control; read-only has none."""
        return config_entry.data.get(CONF_MODE, LEGACY_MODE) == MODE_CONTROL

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ChargeManagerOptionsFlow()

    # ----- car ---------------------------------------------------------------

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            chosen = [s for s in VEHICLE_SOURCES if s in user_input[CONF_VEHICLE_SOURCES]]
            if not chosen:
                errors[CONF_VEHICLE_SOURCES] = "no_source"
            else:
                self._data = {CONF_NAME: user_input[CONF_NAME], CONF_MODE: user_input[CONF_MODE], CONF_VEHICLE_SOURCES: chosen}
                self._pending = list(chosen)
                return await self._next_source()
        available = [s for s, domain in ((SOURCE_OBD, "elm327_obdii_ble"), (SOURCE_KIA, "kia_uvo")) if _has_devices(self.hass, domain)]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default="EV"): str,
                    vol.Required(CONF_MODE, default=MODE_MONITOR): _select(MODES, CONF_MODE),
                    vol.Required(CONF_VEHICLE_SOURCES, default=available or [SOURCE_OBD]): _select(VEHICLE_SOURCES, CONF_VEHICLE_SOURCES, True),
                }
            ),
            errors=errors,
        )

    async def _next_source(self) -> ConfigFlowResult:
        if not self._pending:
            if self._data[CONF_MODE] == MODE_MONITOR:
                return await self._finish_monitor()
            return await self.async_step_charger()
        return await getattr(self, f"async_step_{self._pending.pop(0)}")()

    async def async_step_obd_ble(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None and not _has_devices(self.hass, "elm327_obdii_ble"):
            return self.async_abort(reason="obd_missing")
        errors: dict[str, str] = {}
        if user_input is not None:
            source = ObdBleSource(self.hass, user_input[CONF_OBD_DEVICE], user_input.get(CONF_OBD_SOC_ENTITY))
            source.resolve()
            if not source.ready:
                errors["base"] = "obd_no_soc"
            else:
                self._data.update(user_input)
                return await self._next_source()
        return self.async_show_form(
            step_id="obd_ble",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_OBD_DEVICE): _device("elm327_obdii_ble"),
                    vol.Optional(CONF_OBD_SOC_ENTITY): _entity("sensor"),
                }
            ),
            errors=errors,
        )

    async def async_step_kia_uvo(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None and not _has_devices(self.hass, "kia_uvo"):
            return self.async_abort(reason="kia_missing")
        errors: dict[str, str] = {}
        if user_input is not None:
            source = KiaUvoSource(self.hass, user_input[CONF_KIA_DEVICE])
            source.resolve()
            if not source.ready:
                errors["base"] = "kia_no_soc"
            else:
                self._data.update(user_input)
                return await self._next_source()
        return self.async_show_form(
            step_id="kia_uvo",
            data_schema=vol.Schema({vol.Required(CONF_KIA_DEVICE): _device("kia_uvo")}),
            errors=errors,
        )

    async def async_step_entity(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return await self._next_source()
        return self.async_show_form(
            step_id="entity",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SOC_ENTITY): _entity("sensor"),
                    vol.Optional(CONF_PLUG_ENTITY): _entity(["binary_sensor", "sensor"]),
                }
            ),
        )

    # ----- charger --------------------------------------------------------------

    async def async_step_charger(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            kind = user_input[CONF_CHARGER_TYPE]
            self._data[CONF_CHARGER_TYPE] = kind
            if kind == CHARGER_OCPP:
                return await self.async_step_charger_ocpp()
            if kind == CHARGER_SWITCH:
                return await self.async_step_charger_switch()
            return await self.async_step_charger_kia()
        return self.async_show_form(
            step_id="charger",
            data_schema=vol.Schema(
                {vol.Required(CONF_CHARGER_TYPE, default=CHARGER_OCPP): _select(CHARGER_TYPES, CONF_CHARGER_TYPE)}
            ),
        )

    async def async_step_charger_ocpp(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None and not _has_devices(self.hass, "ocpp"):
            return self.async_abort(reason="ocpp_missing")
        errors: dict[str, str] = {}
        if user_input is not None:
            connector = user_input.get(CONF_CONNECTOR)
            charger = OcppCharger(
                self.hass,
                user_input[CONF_CHARGER_DEVICE],
                method=user_input[CONF_CONTROL_METHOD],
                connector=int(connector) if connector else None,
            )
            charger.resolve()
            if charger.cpid is None:
                errors["base"] = "ocpp_not_charger"
            elif not charger.ready:
                errors["base"] = f"ocpp_no_{user_input[CONF_CONTROL_METHOD]}"
            elif "status" not in charger.slots and "status_charger" not in charger.slots:
                errors["base"] = "ocpp_no_status"
            else:
                self._data.update(user_input)
                await self._claim(f"{charger.cpid}:{connector or 1}")
                return await self.async_step_limits()
        return self.async_show_form(
            step_id="charger_ocpp",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CHARGER_DEVICE): _device("ocpp"),
                    vol.Required(CONF_CONTROL_METHOD, default=METHOD_SESSION_LIMIT): _select(OCPP_METHODS, CONF_CONTROL_METHOD),
                    vol.Optional(CONF_CONNECTOR): _number(1, 10, 1),
                }
            ),
            errors=errors,
        )

    async def async_step_charger_switch(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            await self._claim(f"switch:{user_input[CONF_SWITCH_ENTITY]}")
            return await self.async_step_limits()
        return self.async_show_form(
            step_id="charger_switch",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SWITCH_ENTITY): _entity("switch"),
                    vol.Optional(CONF_STATUS_ENTITY): _entity(["sensor", "binary_sensor"]),
                    vol.Optional(CONF_POWER_ENTITY): _entity("sensor", "power"),
                    vol.Optional(CONF_ENERGY_ENTITY): _entity("sensor", "energy"),
                }
            ),
        )

    async def async_step_charger_kia(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._data.get(CONF_KIA_DEVICE) and user_input is None:
            user_input = {CONF_CHARGER_DEVICE: self._data[CONF_KIA_DEVICE]}
        if user_input is None and not _has_devices(self.hass, "kia_uvo"):
            return self.async_abort(reason="kia_missing")
        errors: dict[str, str] = {}
        if user_input is not None:
            charger = KiaUvoCloudCharger(self.hass, user_input[CONF_CHARGER_DEVICE])
            charger.resolve()
            if not charger.ready:
                errors["base"] = "kia_no_charging"
            else:
                self._data.update(user_input)
                await self._claim(f"{CHARGER_KIA_CLOUD}:{user_input[CONF_CHARGER_DEVICE]}")
                return await self.async_step_limits()
        return self.async_show_form(
            step_id="charger_kia",
            data_schema=vol.Schema({vol.Required(CONF_CHARGER_DEVICE): _device("kia_uvo")}),
            errors=errors,
        )

    # ----- limits -------------------------------------------------------------------

    async def async_step_limits(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = check_behaviour(user_input)
            if not errors:
                return await self._finish(user_input)
        suggested: dict[str, Any] = dict(user_input or {})
        if not suggested and self.source == SOURCE_RECONFIGURE:
            suggested = dict(self._get_reconfigure_entry().options)  # limits from last time, if any
        if not suggested and self._data.get(CONF_KIA_DEVICE):
            kia = KiaUvoSource(self.hass, self._data[CONF_KIA_DEVICE])
            kia.resolve()
            if (limit := kia.car_limit()) is not None:
                suggested[CONF_CAR_LIMIT] = int(limit)
        return self.async_show_form(
            step_id="limits",
            data_schema=behaviour_schema(suggested, charger_type=None),
            errors=errors,
        )


    # ----- finish ---------------------------------------------------------------------

    async def _claim(self, unique_id: str) -> None:
        """Make sure no other entry uses this charger (or, read-only, this car)."""
        self._unique_id = unique_id
        if self.source != SOURCE_RECONFIGURE:
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()
            return
        entry = self._get_reconfigure_entry()
        for other in self.hass.config_entries.async_entries(DOMAIN):
            if other.entry_id != entry.entry_id and other.unique_id == unique_id:
                raise AbortFlow("already_configured")

    async def _finish_monitor(self) -> ConfigFlowResult:
        first = self._data[CONF_VEHICLE_SOURCES][0]
        await self._claim(f"{MODE_MONITOR}:{self._data[SOURCE_ID_KEYS.get(first, CONF_SOC_ENTITY)]}")
        return await self._finish(None)

    async def _finish(self, options: dict[str, Any] | None) -> ConfigFlowResult:
        if self.source != SOURCE_RECONFIGURE:
            return self.async_create_entry(title=self._data[CONF_NAME], data=self._data, options=options or {})

        entry = self._get_reconfigure_entry()
        manager = getattr(entry, "runtime_data", None) if entry.state is ConfigEntryState.LOADED else None
        if isinstance(manager, ChargeManager):
            # The charger may be suspended by us: never walk away from that.
            try:
                await manager.async_release_control()
            except Exception as err:  # noqa: BLE001 - whatever went wrong, control must stay
                _LOGGER.warning("Couldn't lift the hold on the charger: %s", err)
                return self.async_abort(reason="release_failed")
        # A loaded entry whose data changes is reloaded by its update listener.
        reloads_itself = entry.state is ConfigEntryState.LOADED and dict(entry.data) != self._data
        self.hass.config_entries.async_update_entry(
            entry,
            data=self._data,
            # Keep the limits when going read-only, so they're there on the way back.
            options=dict(entry.options) if options is None else {**entry.options, **options},
            unique_id=self._unique_id,
        )
        if not reloads_itself:
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason="reconfigure_successful")

    # ----- reconfigure ------------------------------------------------------------------

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Switch between read-only and charging control, or choose another charger."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            mode = user_input[CONF_MODE]
            self._data = {k: v for k, v in entry.data.items() if k in VEHICLE_KEYS} | {CONF_MODE: mode}
            return await (self.async_step_charger() if mode == MODE_CONTROL else self._finish_monitor())
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {vol.Required(CONF_MODE, default=entry.data.get(CONF_MODE, LEGACY_MODE)): _select(MODES, CONF_MODE)}
            ),
            description_placeholders={"name": entry.title},
        )


class ChargeManagerOptionsFlow(OptionsFlow):
    """Change the limits and behaviour."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        kind = self.config_entry.data.get(CONF_CHARGER_TYPE)
        if user_input is not None:
            errors = check_behaviour(user_input)
            if not errors:
                return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=behaviour_schema(dict(user_input or self.config_entry.options), charger_type=kind),
            errors=errors,
        )
