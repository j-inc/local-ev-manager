# The dashboard card

**EVSE Charge Card** is served by the integration, so there's nothing else to install. Add it with
**Add card → EVSE Charge Card**, or:

```yaml
type: custom:evse-charge-card
```

It follows the mode the car is set up with: the target slider and the *Charger* button only appear
with charging control. `custom:hmg-card` and `custom:ioniq5-card` are the same card under its earlier
names.

## What it shows

- **Range, status and car image** at the top. Without Hyundai / Kia Connect, the big number is the
  charge level instead of the range.
- **Battery bar** with the charge limits, and an estimate such as "To 80% by 9:40 PM" while charging.
  "≈" means the charge is estimated between readings. It turns coral at 20% or below.
- **Status buttons** for warnings, lock, climate, 12V battery, location and more. Tap one for its
  details. 12V battery, health and odometer come from OBD-II when the cloud doesn't report them.
- **Headlights and taillights** in dark mode, and charging animations. All motion turns off when
  "reduce motion" is set on the device.
- **The target slider** (charging control only). Drag it, then press **✓** to apply or **✕** to cancel;
  nothing changes until you confirm. It stops at the car's own limit and snaps to your daily limit. A
  small dot marks the current charge. **↺** drops a trip target.

The refresh button asks for the status Hyundai / Kia already has (`kia_uvo.update`). It never forces an
update, which would wake the car and drain its 12V battery.

## Options

Every option is optional, and all of them can be set in the visual card editor as well as in YAML.

| Option | Default | Description |
|---|---|---|
| `device` | first car found | The car's device from this integration, or its `kia_uvo` device, if you have several |
| `name` | the car's name in HA | Label above the status line |
| `slider` | `true` | `false` hides the target slider (charging control only) |
| `slider_step` | `5` | The slider moves in steps of this many percent. The daily limit can always be picked exactly |
| `prefix` | detected | Fallback entity prefix, e.g. `ioniq_5` for `sensor.ioniq_5_ev_battery_level` |
| `image` | built-in drawing | URL of a transparent side-view image |
| `car_position` | `right` | `left` puts the car on the left and the text on the right |
| `headlight_position` | built-in drawing only | `x% y% [width%]` on the image; separate several lamps with commas |
| `taillight_position` | built-in drawing only | `x% y% [width%]` |
| `charge_port_position` | built-in drawing only | `x% y%`; glows when plugged in and pulses while charging |
| `lights` | `auto` | `auto` (follows dark mode), `on` or `off` |
| `limit_bars` | `always` | Charge limit bars on the battery bar (solid: the car's AC limit, dashed: DC): `always`, `charging` (only while charging), `ac` or `dc` |
| `accent_color` | `#e8964a` | Battery fill, charging glow, status dot, active buttons |
| `chips` | all, in the order below | Which status buttons to show, and in what order |
| `aux_battery_warning` | `60` | The 12V button turns red below this %. A voltage from OBD-II turns red below 12.0 V |
| `show_ok` | `false` | Also show "All closed", "Tires OK", and Health when it has no value |
| `debug` | `false` | Shows a table of every entity the card looks for and its state |
| `entities` | auto | Override individual entities (see below) |

## Your own car image

The card has a simple built-in drawing. To use a picture, put a transparent PNG or WebP side view in
`/config/www/` and point `image:` at it. [`examples/ioniq5.webp`](../examples/ioniq5.webp) is a sample:

```yaml
type: custom:evse-charge-card
image: /local/ioniq5.webp
car_position: left
headlight_position: 95.3% 50.9% 5%
taillight_position: 4.3% 41.4%
charge_port_position: 8.4% 43.1%
```

## Status buttons (`chips`)

`alerts`, `charger`, `source`, `lock`, `climate`, `aux_battery`, `location`, `outside_temp`, `odometer`,
`soh`, `updated`

- **`alerts`:** open doors, liftgate, hood, sunroof or windows; a charge port left open while
  unplugged; tire pressure, key fob battery, washer fluid and brake fluid warnings. These only
  appear when something is wrong, unless `show_ok` is on.
- **`charger`:** power and energy this session, held, fault. Charging control only.
- **`source`:** where the state of charge comes from and how old it is, such as *OBD live* or
  *Cloud 20m ago*.
- **`climate`:** only appears while climate control or defrost is running.
- **`updated`:** shows how long ago the car last reported. Tapping it calls `kia_uvo.update`.

## Entity overrides

These are for the Hyundai / Kia entities. Normally you don't need these. If auto-detection picks the wrong entity or misses one, set it
here, using only the lines you need. The IDs shown are examples; use your own.

```yaml
entities:
  battery: sensor.my_car_ev_battery_level
  range: sensor.my_car_ev_range
  charging: binary_sensor.my_car_ev_battery_charge
```

<details>
<summary>All entity names you can override</summary>

| Slot | Entity (usual suffix) |
|---|---|
| `battery` | `sensor.*_ev_battery_level` |
| `range` / `total_range` | `sensor.*_ev_range` / `sensor.*_total_driving_range` |
| `charging` / `plugged` | `binary_sensor.*_ev_battery_charge` / `*_ev_battery_plug` |
| `charge_time` / `charge_power` | `sensor.*_estimated_charge_duration` / `*_ev_charging_power` |
| `limit_ac` / `limit_dc` | `number.*_ac_charging_limit` / `*_dc_charging_limit` |
| `lock` / `unlocked` | `lock.*_door_lock` / `binary_sensor.*_locked` |
| `climate_on` / `set_temp` / `defrost` | `binary_sensor.*_air_conditioner` / `sensor.*_set_temperature` / `binary_sensor.*_defrost` |
| `engine` | `binary_sensor.*_engine` |
| `aux_battery` / `aux_fault` | `sensor.*_car_battery_level` / `binary_sensor.*_12v_battery_fault` |
| `outside_temp` / `odometer` / `soh` | `sensor.*_outside_temperature` / `*_odometer` / `*_ev_battery_state_of_health` |
| `tires` / `smart_key` / `washer` / `brake_fluid` | `binary_sensor.*_tire_pressure_all` / `*_smart_key_battery_warning` / `*_washer_fluid_warning` / `*_brake_fluid_warning` |
| `location` / `geocode` / `updated` | `device_tracker.*_location` / `sensor.*_geocoded_location` / `sensor.*_last_updated_at` |
| `door_fl` `door_fr` `door_rl` `door_rr` | `binary_sensor.*_front_left_door` … |
| `trunk` `hood` `sunroof` `charge_port` | `binary_sensor.*_trunk` / `*_hood` / `*_sunroof` / `*_ev_charge_port` |
| `win_fl` `win_fr` `win_rl` `win_rr` | `binary_sensor.*_front_left_window` … |

</details>

## Styling

Set these in your theme, or with [card-mod](https://github.com/thomasloven/lovelace-card-mod).
The card also follows Bubble Card's variables if your theme sets them.

| Variable | Default | Controls |
|---|---|---|
| `--ev-accent` | `#e8964a` | Same as `accent_color` |
| `--ev-low` | `#e0604c` | Battery fill at 20% or below |
| `--ev-warn` | `#e0604c` | Warning buttons |
| `--ev-text-width` | `108px` | Width of the text column; the car fills the rest |
| `--bubble-border-radius` | `32px` | Card corner rounding |
| `--bubble-main-background-color` | theme secondary background | Card background (a faint warm tint is mixed in) |
| `--bubble-secondary-background-color` | card background | Battery bar and button backgrounds |
| `--bubble-sub-button-background-color` | same as above | Button background only |
| `--bubble-sub-button-border-radius` | `17px` | Button rounding |
| `--bubble-border`, `--bubble-box-shadow` | none | Card border and shadow |

```yaml
card_mod:
  style: |
    :host { --ev-text-width: 120px; --ev-accent: #d98a4e; }
```

## Positioning lamps on your own image

Positions are percentages of the image, measured from its top-left corner:

- `x` is the distance across, `y` the distance down, and the optional third value is the lamp's
  width.
- The headlight beam points away from the centre of the car on its own, so it works whichever
  way the car faces.
- Set `lights: on` while you adjust the positions so the lamps stay visible.
