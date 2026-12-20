## Disclaimer
This was a quick project built by Claude (albeit briefly reviewed by me), and by downloading you agree to use at your own risk and that you are solely responsible for any consequences that result from the adoption of this code.

# Local EVSE Charge Manager

A Home Assistant integration that charges your EV to a **daily limit** and lets you raise it for a
**trip** with a slider and a Confirm button. It all runs locally. It suspends and resumes the
charging session at your charger over OCPP, using the car's state of charge from an OBD-II
Bluetooth dongle, the Hyundai / Kia cloud, or both.

It comes with **EVSE Charge Card**, a dashboard card based on
[HMG Card](https://github.com/j-inc/hmg-card), with the target slider at the bottom.

![Charging, held at the daily limit, trip target, OBD-II only](docs/preview.webp)

## How it works

Say the charge limit set in your car is 90 %, but day to day you only want 70 %:

1. **Every day:** you plug in, and the car charges. At 70 %, the integration tells the charger to
   suspend the session. The car stays plugged in and the session stays open.
2. **Before a road trip:** drag the slider to 90 % and press **✓**. The session resumes and the car
   charges to 90 %, where it stops by itself.
3. **After the trip:** once the car has been unplugged and its charge has dropped a few percent
   (5 % by default), the target goes back to 70 % without you doing anything.

Both limits are settings in the integration. You can also set them from the dashboard.

> [!IMPORTANT]
> **Your car's own charge limit is the safety net.** Set it in the car to the highest level you'll
> ever want, such as 90 %. If Home Assistant, the OBD-II dongle or the charger stops responding, the
> car still stops there.

## What you need

| | Needed? | |
|---|---|---|
| Home Assistant **2025.1+** | Required | |
| A charger that **suspends and resumes** sessions | Required | Through [OCPP](https://github.com/lbbrhzn/ocpp) (recommended), a charger switch, or the Hyundai / Kia cloud |
| [**OCPP** integration](https://github.com/lbbrhzn/ocpp) | Recommended | Makes Home Assistant your charger's OCPP server. Best with a charger that supports OCPP 1.6 *Smart Charging* |
| [**ELM327 OBD-II BLE**](https://github.com/tronikos/elm327_obdii_ble) + a BLE OBD-II dongle | One car data source is required | Live state of charge while the car is awake, through a local Bluetooth adapter or an ESPHome Bluetooth proxy. Needs HA 2026.11+ |
| [**Kia Uvo / Hyundai Bluelink**](https://github.com/Hyundai-Kia-Connect/kia_uvo) | One car data source is required | State of charge from the cloud, plus everything HMG Card shows |

You can use the OBD-II and cloud sources together: the most recent reading wins. Any other
integration's state-of-charge sensor works too.

See **[docs/SETUP.md](docs/SETUP.md)** for step-by-step setup, including setting up OCPP and the
OBD-II dongle. **[docs/BLE_PROXY.md](docs/BLE_PROXY.md)** covers the Bluetooth proxy.

## Installation

### Marketplace (custom repository)

[![Open your Home Assistant instance and add this repository to the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=j-inc&repository=local_evse_charge_manager&category=integration)

1. Select the button above, or go to **Settings → Marketplace → Add from link** and enter
   `j-inc/local_evse_charge_manager` with the type **Integration**.
2. Install **Local EVSE Charge Manager** and restart Home Assistant.

### Manual

Copy `custom_components/local_evse_charge_manager` into `/config/custom_components/` and restart
Home Assistant.

### Set it up

[![Add the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=local_evse_charge_manager)

Go to **Settings → Devices & services → Add integration → Local EVSE Charge Manager**, then:

1. **Your car:** choose where the state of charge comes from.
2. **Car device(s):** pick the OBD-II device and/or the Hyundai / Kia car. The right sensors are
   found automatically. For OBD-II, the dashboard (display) state of charge is used rather than
   the BMS value, because that's the number the car's own limit uses.
3. **Charger:** pick your OCPP charger and how to suspend charging (see below).
4. **Limits:** the car's own charge limit (pre-filled from Hyundai / Kia when available) and
   your daily limit.

## The card

The card is served by the integration, so there's nothing else to install. Add it to a
dashboard with **Add card → EVSE Charge Card**, or:

```yaml
type: custom:evse-charge-card
```

It looks and works like HMG Card: range, status, the car (with lights in dark mode), the battery
bar and status buttons. It also has:

- **The target slider** at the bottom. Drag it, then press **✓** to apply or **✕** to cancel.
  Nothing changes until you confirm. The slider stops at the car's own limit and snaps to your
  daily limit. A small dot marks the current charge.
- **A ↺ button** while a trip target is set, to go back to the daily limit straight away.
- **The battery bar** shows a marker at the active target, "≈" when the charge is estimated
  between readings, and "Held at 70 %" while the session is suspended.
- **New buttons:** *Charger* (power and energy this session, held, fault) and *Battery data
  source* (OBD live, or Cloud 20m ago). 12V battery, health and odometer come from OBD-II when the
  cloud doesn't report them.
- **Without Hyundai / Kia Connect,** the big number shows the charge level instead of the range.

Every option of HMG Card works the same way: `image`, `car_position`, lamp positions,
`accent_color`, `chips`, `limit_bars`, `entities`, `debug`, and so on; see the
[HMG Card README](https://github.com/j-inc/hmg-card#configuration). New options:

| Option | Default | Description |
|---|---|---|
| `device` | first charge manager found | The charge manager's device, if you have more than one car |
| `slider` | `true` | `false` hides the target slider |
| `slider_step` | `5` | The slider moves in steps of this many percent. The daily limit can always be picked exactly |
| `chips` | all | Adds `charger` and `source` to HMG Card's list |

No dashboard card? The same controls are entities: **Target to confirm** (a slider) and the
**Confirm target** button, which work in any card.

## Choosing how to suspend charging (OCPP)

| Method | How | Use when |
|---|---|---|
| **Session current limit** (recommended) | Sets the connector's limit to 0 A; the session stays open (`SuspendedEVSE`) | Your charger supports OCPP *Smart Charging* |
| **Maximum current** | Sets the charger-wide maximum to 0 A, and restores it when the car is unplugged | The charger refuses per-session limits |
| **Stop and restart the session** | Ends the transaction and starts a new one | The charger has no Smart Charging. Some cars won't accept a new session without being unplugged |

> [!NOTE]
> **Try it before you rely on it.** A few cars go to sleep after a long pause at 0 A and don't wake
> up when the current comes back. Set a trip target while the car is held and check it resumes. If
> it doesn't, use *Stop and restart the session*, or ask your charger's maker about it.

The manager sends each command once, and repeats it only if the charger visibly hasn't acted on
it (up to 3 times, 90 seconds apart). It only ever lifts a hold it placed itself, so it doesn't
fight other automations that pause the charger, such as solar or tariff ones.

## Entities

| Entity | |
|---|---|
| **Status** | `charging`, `holding` (suspended at the target), `complete` (the car stopped at its own limit), `waiting`, `unplugged`, `no_data`, `charger_offline`, `fault`, `disabled`. Its attributes feed the card |
| **State of charge** | The best reading from all sources, estimated between readings while charging. Attributes: `source`, `estimated`, `measured_at` |
| **Charge target** | The target in effect |
| **Estimated completion** | When the car should reach the target (needs the battery capacity) |
| **Target to confirm** + **Confirm target** | The slider and its button |
| **Back to daily limit** | Drops a trip target |
| **Daily charge limit**, **Car's charge limit** | The two settings |
| **Charge management** | Off: lifts any hold, and the car charges to its own limit |
| **Trip target**, **Charging held** | On while a trip target is set / while charging is suspended |
| **Charger state** (diagnostic) | The charger's state, the same for every charger type |

### Services and events

```yaml
action: local_evse_charge_manager.set_charge_target
data:
  target: 90          # anything but the daily limit is a trip target
  device_id: …        # only with more than one car
```

`local_evse_charge_manager.reset_charge_target` goes back to the daily limit.

Events: `local_evse_charge_manager_trip_ended` (with the reason, such as `driven`) and
`local_evse_charge_manager_command` (each hold, charge or release sent to the charger).

## Settings

All of these can be changed later in **Configure**:

| Setting | Default | |
|---|---|---|
| Car's charge limit | 90 % | The limit set in the car; the slider goes no higher |
| Daily charge limit | 70 % | |
| Lowest target allowed | 20 % | |
| Drop that counts as a drive | 5 % | How far the charge has to fall, after unplugging, to end a trip target |
| Resume below target by | 2 % | Charging resumes only this far below the target, so it doesn't switch on and off |
| If the state of charge is unknown | Let it charge | Or hold charging. The car's own limit still applies |
| Usable battery capacity | – | With a charger energy meter, estimates the charge between readings and the finish time. Useful with the cloud only |
| Charging efficiency | 0.9 | |
| Refresh cloud data while charging every | off | Hyundai / Kia only, and only while charging toward a target below the car limit |
| How to suspend charging, current when resuming, sensor overrides | | OCPP only |

### When does a trip target end?

When all three of these have happened since it was set:

1. it took effect: the car charged while it was set, or was already at or past it;
2. the car was unplugged;
3. the charge fell by the drive drop (5 %) below its highest point since.

So a quick errand before the trip charge doesn't cancel it, and neither does a week of standby
drain while plugged in. Press ↺ to end it yourself.

## Development

```bash
pip install -r requirements_test.txt   # Python 3.13
pytest                                  # core policy + integration tests
python3 scripts/build_card.py           # card/ → custom_components/…/frontend/
```

- `custom_components/local_evse_charge_manager/core/` is the decision logic, in plain Python with
  no Home Assistant imports: the charge policy, trip targets and combining state-of-charge
  readings.
- `vehicle/` and `charger/` are adapters for other integrations. To add a car data source or a
  charger (a cloud-connected wallbox, say), see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- `card/evse-charge-card.js` is the card's source. `dev/preview.html` shows it with mock data in
  several states.

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

> Not affiliated with or endorsed by Hyundai, Kia, the Open Charge Alliance or any of the
> integrations above. All terms are trademarks of their respective owners.
