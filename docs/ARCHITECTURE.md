# Architecture

For contributors: how the integration is put together, and how to add a car data source or a
charger.

```
custom_components/local_evse_charge_manager/
├── core/            Decision logic. Plain Python, no Home Assistant imports.
│   ├── models.py      ChargerState, Decision, Status, SocReading, SocEstimate
│   ├── soc.py         SocTracker: picks the freshest reading, estimates from charger energy
│   ├── policy.py      ChargePolicy: daily limit, trip targets, hold/charge, hysteresis
│   └── status.py      the status shown to the user, for each mode
├── vehicle/         Car data sources (adapters over other integrations)
│   ├── base.py        VehicleSource
│   ├── obd_ble.py     ELM327 OBD-II BLE (OBDb signals)
│   ├── kia_uvo.py     Hyundai / Kia cloud
│   └── entity.py      any sensor
├── charger/         Charger adapters
│   ├── base.py        ChargerAdapter
│   ├── ocpp.py        OCPP integration: session limit / maximum current / charge control
│   ├── kia_uvo_cloud.py  cloud start/stop through the car (example of a cloud adapter)
│   └── switch.py      any switch
├── monitor.py       ChargeMonitor: read-only mode. Reads the sources, no commands
├── manager.py       ChargeManager(ChargeMonitor): adds the charger and policy, sends commands
├── config_flow.py   setup, reconfigure (change the mode or charger) and options
├── sensor.py, number.py, button.py, switch.py, binary_sensor.py
└── frontend/        the built card (source in card/, build with scripts/build_card.py)
```

## The two modes

`CONF_MODE` in the entry's data picks the class: `monitor` runs `ChargeMonitor`, `control` runs
`ChargeManager`. Entries without a mode come from 0.1.0 and mean `control`.

- **Keep `ChargeMonitor` free of commands.** It never builds a charger adapter and calls no services;
  that's what makes read-only a guarantee rather than a setting. Anything that acts belongs in
  `ChargeManager`.
- Read-only entries only set up the sensor platform, with `status` and `state_of_charge`. On setup they
  also remove the entities and stored state that control mode left behind.
- Leaving control, or changing charger, goes through `ChargeManager.async_release_control()`, which lifts
  any hold first. If that fails, the reconfigure flow aborts and control carries on.
- The card reads the mode from the **Status** sensor's attributes. Without a `target` there, it hides the
  slider.

## The loop

This is control mode; read-only does the first half of steps 1 and 2.

Whenever an entity the manager uses changes (debounced by 1 s), and once a minute regardless:

1. every `VehicleSource.soc()` and `ChargerAdapter.energy_kwh()` → `SocTracker.update()` → one
   `SocEstimate`;
2. `ChargerAdapter.state()` plus each source's `plugged()` → is a car plugged in?
3. `ChargePolicy.evaluate()` → `Decision.HOLD`, `CHARGE` or `RELEASE`;
4. `ChargeManager._apply()` sends the command once, and again only while
   `ChargerAdapter.obeys()` says the charger hasn't acted on it (at most every
   `reassert_seconds`, 3 times). It only lifts holds it placed (`held_by_us`).

The policy state (trip target, hold) and `held_by_us` are saved, so a restart picks up where it
left off.

## Adding a car data source

Subclass `vehicle.base.VehicleSource`:

```python
class MyCarSource(VehicleSource):
    key = "my_car"            # also stored in the config entry
    label = "My Car Cloud"

    def resolve(self) -> None:
        # Find entities, usually by device + platform + translation_key or unique_id.
        self.slots = {"soc": "sensor.my_car_battery", "plugged": "binary_sensor.my_car_plugged"}

    def soc(self) -> SocReading | None:
        # Date the reading with when the car measured it, not when HA polled:
        # the freshest reading wins across sources.
        ...
```

Then add it to `vehicle/__init__.py:build_sources`, add a config flow step, and add strings.

## Adding a charger

Subclass `charger.base.ChargerAdapter` and implement `resolve`, `state`, `async_hold` and
`async_charge`. Override `async_release` if undoing a hold differs from charging. For example, a
charger-wide current limit must be restored when the car is unplugged, but a stop command
mustn't start a new session. For a cloud API, set a long `reassert_seconds` so the manager
doesn't spend the account's rate limit, and override `obeys` if "charging" can't be told apart
from "paused".

`charger/kia_uvo_cloud.py` is a complete small example.

## Tests

```bash
pytest tests/core          # the core alone: needs only pytest
pytest                     # everything, with pytest-homeassistant-custom-component
```

The integration tests build fake OCPP, OBD-II and kia_uvo devices with the same unique IDs and
translation keys the real integrations use, then play through scenarios like the road trip in
`tests/integration/test_manager.py`.
