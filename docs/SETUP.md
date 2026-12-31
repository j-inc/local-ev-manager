# Setup guide

This guide sets everything up in the order you'll need it: the charger (only for charging control),
then the car's data, then the integration and the card.

## 1. The charger: OCPP

> **Read-only?** Skip to [Car data](#2-car-data). You don't need a charger in Home Assistant.

The [OCPP integration](https://github.com/lbbrhzn/ocpp) turns Home Assistant into your charger's
OCPP server (the "central system"), so the charger talks to Home Assistant instead of a cloud
service.

1. Go to **Settings → Marketplace**, search for **OCPP**, install it and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → OCPP** and keep the defaults
   (port 9000) unless you need others.
3. In your charger's own app or web page, set the OCPP server (backend) address to
   `ws://<home-assistant-ip>:9000/<charger-id>`. Use `wss://` if you turned on SSL. Pick any
   charger ID; it becomes the start of the entity names.
4. When the charger connects, check its **Features** sensor. It should include `SMART` (Smart
   Charging). Plug in a car and check that a **Session Current Limit** number becomes available.

No Smart Charging? You can still use *Maximum current* or *Stop and restart the session*, chosen
when you set up the integration.

> [!TIP]
> Many chargers only accept one OCPP server. Pointing yours at Home Assistant usually
> disconnects the maker's cloud app.

## 2. Car data

You need at least one of these. With both, the most recent reading is used.

### OBD-II over Bluetooth (local, live)

You need:

- an **ELM327-compatible OBD-II dongle with Bluetooth Low Energy (BLE)**. Classic Bluetooth, Wi-Fi
  and USB dongles won't work. For EV battery data, the dongle must support switching CAN headers
  (`ATSH`), which some very cheap clones don't;
- a **Bluetooth adapter within range of where the car is parked**. That can be Home Assistant's own
  adapter or an ESPHome Bluetooth proxy in the garage; see **[BLE_PROXY.md](BLE_PROXY.md)**.

Then:

1. Plug the dongle into the car's OBD-II port.
2. Install [**ELM327 OBD-II BLE**](https://github.com/tronikos/elm327_obdii_ble) from the
   Marketplace. It needs Home Assistant 2026.11 or newer.
3. When Home Assistant discovers the dongle, select **Add**. Otherwise add the integration and pick
   it from the list.
4. For the vehicle profile, choose **Import from OBDb community**, then your make, model and model
   year. This downloads your car's signal definitions from [OBDb](https://github.com/OBDb).
5. Enable at least the **state of charge** signal. Hyundai and Kia list several: prefer the one
   named *HV battery charge* or *dashboard* (the value the car shows) over the BMS one. Useful
   extras: state of health, 12V battery voltage, odometer.
6. Check the device's **Adapter State** sensor: `car_on` while the car is awake or charging,
   `car_off` while it sleeps.

The ELM327 integration only polls while the car is awake (it watches the 12V voltage) so it
doesn't drain the 12V battery. While charging the car is awake, so readings are live, which is
exactly when charging control needs them.

### Hyundai / Kia Connect (cloud)

1. Install **Kia Uvo / Hyundai Bluelink** from the Marketplace and restart.
2. Add the integration and sign in with your Bluelink / Kia Connect account.
3. Open the new vehicle device and check that its sensors have values, above all the EV battery level.

How much you get depends on your region, model and subscription; some sensors may never be created.

> [!TIP]
> Every request that *wakes* the car (a "force update") draws on its 12V battery. Keep that
> integration's force-refresh interval long, or turn it off.

The cloud reports what the car last sent it, which can be half an hour old. If it's your only
source for charging control, set the **usable battery capacity** in the settings. The integration then
adds the energy the charger has delivered since the last reading, and stops on time.

## 3. The integration

1. Install **EV Charge Manager** (see the [README](../README.md#installation)) and restart.
2. Go to **Settings → Devices & services → Add integration → EV Charge Manager**.
3. Choose **Read-only** or **Charging control**, your car data source(s) and your car's device(s).
4. With charging control, also choose your charger and how to suspend charging, then set the **car's
   charge limit** (the limit set in the car) and your **daily limit**.

Not sure yet? Start read-only and turn on charging control later with **Reconfigure**.

## 4. The card

Add **EVSE Charge Card** to a dashboard. It's served by the integration, so there's nothing to
install. If it shows *Custom element doesn't exist*, reload the browser; in the companion app,
reset the frontend cache. See [CARD.md](CARD.md) for its options.

## 5. Check charging control

Skip this if you chose read-only.

Before relying on it, try it once with the car plugged in:

1. With the car below the daily limit, **Status** should read `charging`.
2. Temporarily set the daily limit just below the current charge. Within a few seconds the
   charger should report *SuspendedEVSE* (**Charger state:** *Paused by charger*) and **Status**
   should read `holding`.
3. Drag the slider above the current charge and press **✓**. Charging should resume within a minute.
4. Put the daily limit back.

If charging doesn't resume in step 3, your car may not wake up after a long pause at 0 A. Switch
to *Stop and restart the session* in **Configure**, or check with your charger's maker.

## Troubleshooting

- **Status `no_data`:** no source has a state of charge. Check the OBD-II device's adapter state,
  or the Hyundai / Kia integration.
- **"Charger not responding" on the card:** the charger didn't act on a command after 3 tries.
  The **Status** sensor's `last_error` attribute says why. Check the OCPP integration's logs.
- **No slider on the card:** the car is set up as read-only. Use **Reconfigure** to turn on charging
  control.
- **"Custom element doesn't exist":** the card loads once at least one car is added. Reload the browser.
- **Status `charger_offline`:** the charger isn't connected to Home Assistant's OCPP server.
- **Wrong state-of-charge sensor:** pick it yourself when setting up. See which entities the
  integration uses in the **Status** sensor's attributes, or download diagnostics from the
  integration's page.
- **The card shows nothing from Hyundai / Kia:** check that the car was set up with
  Hyundai / Kia Connect as a source. Add `debug: true` to the card to see every entity it found.
