## Disclaimer
This was a quick project built by Claude (albeit briefly reviewed by me), and by downloading you agree to use at your own risk and that you are solely responsible for any consequences that result from the adoption of this code.

# Local EV Manager

A Home Assistant integration and dashboard card for your EV. When you add a car, you choose what it
should do:

| | Read-only | Charging control |
|---|---|---|
| Dashboard card: range, battery, charging, locks, warnings | ✓ | ✓ |
| Best state of charge from OBD-II, Hyundai / Kia Connect or any sensor | ✓ | ✓ |
| Charge to a **daily limit**, and raise it for a **trip** with a slider | | ✓ |
| Sends commands to the charger or car | never | to suspend and resume charging |
| Needs a charger Home Assistant can control | | ✓ |

You can switch at any time; see [Changing the mode](#changing-the-mode).

**Read-only**

![Charging and parked, light and dark](docs/preview-read-only.webp)

**Charging control**

![Charging, held at the daily limit, trip target, OBD-II only](docs/preview-control.webp)

> **Used HMG Card, Ioniq 5 Card or Local EVSE Charge Manager?** This replaces them. See
> [docs/MIGRATING.md](docs/MIGRATING.md).

## What you need

| | Needed? | |
|---|---|---|
| Home Assistant **2025.1+** | Required | |
| [**Kia Uvo / Hyundai Bluelink**](https://github.com/Hyundai-Kia-Connect/kia_uvo) | One car data source is required | State of charge from the cloud, plus range, locks, warnings and the rest of the card |
| [**ELM327 OBD-II BLE**](https://github.com/tronikos/elm327_obdii_ble) + a BLE OBD-II dongle | One car data source is required | Live state of charge while the car is awake, through a local Bluetooth adapter or an ESPHome Bluetooth proxy. Needs HA 2026.11+ |
| A charger that **suspends and resumes** sessions | Charging control only | Through [OCPP](https://github.com/lbbrhzn/ocpp) (recommended), a charger switch, or the Hyundai / Kia cloud |

You can use the OBD-II and cloud sources together: the most recent reading wins. Any other
integration's state-of-charge sensor works too.

The card can only show what your sources report. With Hyundai / Kia Connect, that's what the automaker
makes available to *your* car under *your* plan; whatever is missing is hidden.

### Running it fully local

Charging control can run entirely on your own network, with no automaker or charger account. That takes
two things: **Bluetooth (BLE)** to read the car and **OCPP** to control the charger.

| Part | What it has to do |
|---|---|
| **OBD-II dongle** | Be ELM327-compatible with **Bluetooth Low Energy**, and support switching CAN headers (`ATSH`), which some very cheap clones don't. Classic Bluetooth, Wi-Fi and USB dongles won't work |
| **Bluetooth near the car** | Reach the dongle where the car is parked: Home Assistant's own adapter, or an [ESPHome Bluetooth proxy](docs/BLE_PROXY.md) with active connections turned on |
| **ELM327 OBD-II BLE** integration | Read the car. It needs Home Assistant **2026.11+** and an [OBDb](https://github.com/OBDb) profile for your car that includes the state of charge |
| **Charger with OCPP** | Let you set its OCPP server address, and reach Home Assistant over your network (`ws://<home-assistant-ip>:9000/<charger-id>`). OCPP 1.6 with **Smart Charging** is best; without it, see [the other ways to suspend charging](#choosing-how-to-suspend-charging-ocpp) |
| **OCPP** integration | Act as the charger's server inside Home Assistant |

When you add the car, choose **OBD-II over Bluetooth** as the only vehicle data and **OCPP charger
(local)** as the charger. For a local **read-only** setup, you only need the Bluetooth half.

- **Internet is only needed for setup:** to install and update the integrations, and to download your car's
  OBDb profile.
- **What you give up:** range, locks, location, climate and door or tire warnings come from the Hyundai /
  Kia cloud. The card shows the charge level instead of the range and hides the rest. 12V battery, battery
  health and odometer still appear if your car's OBDb profile has them.
- **You enter the car's own charge limit yourself,** because only the cloud reports it.
- **The car is only read while it's awake,** which includes while it's charging. When it's asleep, the card
  shows the last reading and how old it is.
- **The charger's own app may stop working.** Many chargers accept only one OCPP server.

Adding Hyundai / Kia Connect as a second source brings the missing data back, but the car's data then
also comes through the cloud. Charging commands still go over OCPP.

### Setup guides

See **[docs/SETUP.md](docs/SETUP.md)** for step-by-step setup, including OCPP and the OBD-II dongle.
**[docs/BLE_PROXY.md](docs/BLE_PROXY.md)** covers the Bluetooth proxy.

## Installation

### Marketplace (custom repository)

[![Open your Home Assistant instance and add this repository to the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=j-inc&repository=local-ev-manager&category=integration)

1. Select the button above, or go to **Settings → Marketplace → Add from link** and enter
   `j-inc/local-ev-manager` with the type **Integration**.
2. Install **Local EV Manager** and restart Home Assistant.

### Manual

Copy `custom_components/local_evse_charge_manager` into `/config/custom_components/` and restart
Home Assistant. The folder keeps the integration's original internal name.

### Set it up

[![Add the integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=local_evse_charge_manager)

Go to **Settings → Devices & services → Add integration → Local EV Manager**, then:

1. **Read-only or charging control**, and where the state of charge comes from.
2. **Car device(s):** pick the OBD-II device and/or the Hyundai / Kia car. The right sensors are
   found automatically. For OBD-II, the dashboard (display) state of charge is used rather than
   the BMS value, because that's the number the car's own limit uses.

Read-only is done at this point. Charging control also asks for:

3. **Charger:** pick your charger and [how to suspend charging](#choosing-how-to-suspend-charging-ocpp).
4. **Limits:** the car's own charge limit (pre-filled from Hyundai / Kia when available) and
   your daily limit.

Then add the card to a dashboard with **Add card → EVSE Charge Card**. The integration serves it, so
there's nothing else to install. **[docs/CARD.md](docs/CARD.md)** lists every option.

### Changing the mode

On the integration's page, open the car's **⋮** menu and select **Reconfigure**.

- **To read-only:** if charging is being held, the hold is lifted first. If the charger can't be reached,
  nothing changes, so it isn't left suspended. The charging entities are removed. With *Stop and restart
  the session* or the Hyundai / Kia cloud, a session that was already stopped stays stopped: unplug the
  car and plug it in again to charge.
- **To charging control:** choose the charger and limits. Limits you set before are filled in.

Choosing *Charging control* again lets you change the charger.

## How charging control works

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

Read-only mode has the first two. Charging control has all of them.

| Entity | |
|---|---|
| **Status** | `charging`, `holding` (suspended at the target), `complete` (the car stopped at its own limit), `waiting`, `unplugged`, `no_data`, `charger_offline`, `fault`, `disabled`. Read-only: `charging`, `complete`, `plugged`, `unplugged`, `no_data`. Its attributes feed the card |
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
  device_id: …        # only with more than one controlled car
```

`local_evse_charge_manager.reset_charge_target` goes back to the daily limit.

Events: `local_evse_charge_manager_trip_ended` (with the reason, such as `driven`) and
`local_evse_charge_manager_command` (each hold, charge or release sent to the charger).

These need charging control; for a read-only car the services report an error.

## Settings

Charging control only. All of these can be changed later in **Configure**:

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
- `monitor.py` is read-only mode and has no way to send a command. `manager.py` builds on it to add
  charging control.
- `vehicle/` and `charger/` are adapters for other integrations. To add a car data source or a
  charger (a cloud-connected wallbox, say), see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- `card/evse-charge-card.js` is the card's source. `dev/preview.html` shows it with mock data in
  several states.

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

> Not affiliated with or endorsed by Hyundai, Kia, the Open Charge Alliance or any of the
> integrations above. All terms are trademarks of their respective owners.
