# Building a Bluetooth proxy for the car

> **To be written.** This page is a placeholder for the build guide for a Bluetooth proxy near
> where the car is parked.

## What the proxy has to do

The proxy relays the OBD-II dongle's Bluetooth Low Energy connection to Home Assistant, so the
[ELM327 OBD-II BLE](https://github.com/tronikos/elm327_obdii_ble) integration can read the car
while it sits in the garage or driveway. It must:

- run **ESPHome** with `bluetooth_proxy` and **active connections** turned on (the integration
  connects to the dongle; passive listening isn't enough);
- be within reliable BLE range of the dongle with the car closed, which is often only a few
  metres through the car's body;
- stay on the network around the clock, ideally over Ethernet or on strong Wi-Fi.

A minimal ESPHome configuration (an ESP32 board on Wi-Fi) looks like this:

```yaml
esp32:
  board: esp32dev
  framework:
    type: esp-idf

wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password

api:

esp32_ble_tracker:
  scan_parameters:
    active: true

bluetooth_proxy:
  active: true
```

## Build guide

<!-- Hardware, enclosure, placement, flashing and testing steps go here. -->
