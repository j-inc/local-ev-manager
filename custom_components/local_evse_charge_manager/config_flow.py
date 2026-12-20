"""Set up a car + charger pair, and change its limits later."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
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
    METHOD_SESSION_LIMIT,
    OCPP_METHODS,
    SOURCE_OBD,
    VEHICLE_SOURCES,
)
from .vehicle import KiaUvoSource, ObdBleSource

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
    """One entry per car + charger pair."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._pending: list[str] = []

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
                self._data = {CONF_NAME: user_input[CONF_NAME], CONF_VEHICLE_SOURCES: chosen}
                self._pending = list(chosen)
                return await self._next_source()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default="EV"): str,
                    vol.Required(CONF_VEHICLE_SOURCES, default=[SOURCE_OBD]): _select(VEHICLE_SOURCES, CONF_VEHICLE_SOURCES, True),
                }
            ),
            errors=errors,
        )

    async def _next_source(self) -> ConfigFlowResult:
        if not self._pending:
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
                await self.async_set_unique_id(f"{charger.cpid}:{connector or 1}")
                self._abort_if_unique_id_configured()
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
            await self.async_set_unique_id(f"switch:{user_input[CONF_SWITCH_ENTITY]}")
            self._abort_if_unique_id_configured()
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
                await self.async_set_unique_id(f"{CHARGER_KIA_CLOUD}:{user_input[CONF_CHARGER_DEVICE]}")
                self._abort_if_unique_id_configured()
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
                return self.async_create_entry(title=self._data[CONF_NAME], data=self._data, options=user_input)
        suggested: dict[str, Any] = dict(user_input or {})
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
