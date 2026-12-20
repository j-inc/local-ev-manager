# Changelog

## 0.1.0

First version.

- Daily charge limit, enforced by suspending the session at the charger.
- Trip targets from a slider and Confirm button, which go back to the daily limit once the car
  has been driven.
- Car data from OBD-II over Bluetooth (ELM327 OBD-II BLE + OBDb), Hyundai / Kia Connect, or any
  sensor; the most recent reading wins, with energy-based estimates between readings.
- Charger control through OCPP (session current limit, maximum current, or stop/restart), a
  switch, or the Hyundai / Kia cloud.
- EVSE Charge Card, based on HMG Card 1.3.1, served by the integration.
