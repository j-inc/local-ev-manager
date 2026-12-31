"""Constants for EV Charge Manager."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "local_evse_charge_manager"
NAME: Final = "EV Charge Manager"
VERSION: Final = "0.2.0"

# ----- config entry data (set up once) ---------------------------------------
CONF_MODE: Final = "mode"
MODE_MONITOR: Final = "monitor"  # read-only: no charger, no commands
MODE_CONTROL: Final = "control"
MODES: Final = [MODE_MONITOR, MODE_CONTROL]
# Entries made before there was a choice (0.1.0) have no mode; they all control a charger.
LEGACY_MODE: Final = MODE_CONTROL

CONF_VEHICLE_SOURCES: Final = "vehicle_sources"
CONF_OBD_DEVICE: Final = "obd_device"
CONF_KIA_DEVICE: Final = "kia_uvo_device"
CONF_SOC_ENTITY: Final = "soc_entity"
CONF_OBD_SOC_ENTITY: Final = "obd_soc_entity"
CONF_PLUG_ENTITY: Final = "plug_entity"

CONF_CHARGER_TYPE: Final = "charger_type"
CONF_CHARGER_DEVICE: Final = "charger_device"
CONF_CONTROL_METHOD: Final = "control_method"
CONF_CONNECTOR: Final = "connector"
CONF_SWITCH_ENTITY: Final = "switch_entity"
CONF_STATUS_ENTITY: Final = "status_entity"
CONF_POWER_ENTITY: Final = "power_entity"
CONF_ENERGY_ENTITY: Final = "energy_entity"

SOURCE_OBD: Final = "obd_ble"
SOURCE_KIA: Final = "kia_uvo"
SOURCE_ENTITY: Final = "entity"
VEHICLE_SOURCES: Final = [SOURCE_OBD, SOURCE_KIA, SOURCE_ENTITY]

CHARGER_OCPP: Final = "ocpp"
CHARGER_KIA_CLOUD: Final = "kia_uvo_cloud"
CHARGER_SWITCH: Final = "switch"
CHARGER_TYPES: Final = [CHARGER_OCPP, CHARGER_KIA_CLOUD, CHARGER_SWITCH]

METHOD_SESSION_LIMIT: Final = "session_limit"
METHOD_MAX_CURRENT: Final = "max_current"
METHOD_CHARGE_CONTROL: Final = "charge_control"
OCPP_METHODS: Final = [METHOD_SESSION_LIMIT, METHOD_MAX_CURRENT, METHOD_CHARGE_CONTROL]

# ----- options (can be changed any time) -------------------------------------
CONF_CAR_LIMIT: Final = "car_limit"
CONF_DAILY_LIMIT: Final = "daily_limit"
CONF_MIN_TARGET: Final = "min_target"
CONF_DRIVE_DROP: Final = "drive_drop"
CONF_RESUME_MARGIN: Final = "resume_margin"
CONF_UNKNOWN_SOC: Final = "unknown_soc"
CONF_CAPACITY: Final = "battery_capacity"
CONF_EFFICIENCY: Final = "charge_efficiency"
CONF_RESUME_CURRENT: Final = "resume_current"
CONF_CLOUD_REFRESH: Final = "cloud_refresh_minutes"

DEFAULT_CAR_LIMIT: Final = 90
DEFAULT_DAILY_LIMIT: Final = 70
DEFAULT_MIN_TARGET: Final = 20
DEFAULT_DRIVE_DROP: Final = 5.0
DEFAULT_RESUME_MARGIN: Final = 2.0
DEFAULT_UNKNOWN_SOC: Final = "charge"
DEFAULT_EFFICIENCY: Final = 0.9
DEFAULT_CLOUD_REFRESH: Final = 0

# Settings shown as entities, that can also be changed in the options flow.
LIMIT_OPTIONS: Final = (CONF_CAR_LIMIT, CONF_DAILY_LIMIT)

# ----- runtime -----------------------------------------------------------------
STORAGE_VERSION: Final = 1
REASSERT_SECONDS: Final = 90  # re-send a command the charger hasn't acted on after this long
MAX_REASSERTS: Final = 3
EVALUATE_INTERVAL_SECONDS: Final = 60

SERVICE_SET_TARGET: Final = "set_charge_target"
SERVICE_RESET_TARGET: Final = "reset_charge_target"
ATTR_TARGET: Final = "target"
ATTR_DEVICE_ID: Final = "device_id"
ATTR_ENTRY_ID: Final = "config_entry_id"

CARD_FILENAME: Final = "evse-charge-card.js"
CARD_URL_BASE: Final = f"/{DOMAIN}"
