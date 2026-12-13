# Entities

Ids assume the car's device is named `car` and the charger's `wall_connector`. HA names entities after the device,
so yours will differ; map them in `config.yaml`. These are the Tesla Fleet integration's entities as used with HA
2026.12. Teslemetry exposes a similar set; check the names on its device page.

## From the car (Tesla Fleet / Teslemetry)

| Entity | What it is | Notes |
|---|---|---|
| `sensor.car_battery_level` | % | Show rounded up, whole number. |
| `sensor.car_battery_range` | rated miles | Also the input for `car_full_at` and trip energy. |
| `number.car_charge_limit` | % | Settable 50-100. Show the new value at once and hold it up to 45 s until the car answers. |
| `sensor.car_charging` | car's charging state | Stale while asleep. Apps read `sensor.car_charge_state` instead. |
| `binary_sensor.car_charge_cable` | cable in | Stale while asleep. Apps read `binary_sensor.car_plugged` instead. |
| `sensor.car_charger_power` | kW | Used away from home. At home `sensor.car_charge_power` takes the Wall Connector's. |
| `sensor.car_charger_current` | A | The `· 48 A` while charging. |
| `sensor.car_charger_voltage` | V | Detail screen only. |
| `sensor.car_charge_energy_added` | kWh this session | Stays after the charge ends: "kWh added" while plugged in. |
| `sensor.car_charge_rate` | miles of range per hour | Input for `car_full_at`; `+30 mi/hr` on the detail screen. |
| `sensor.car_time_to_full_charge` | timestamp | Only moves when the car revises it. Used only at/past the limit (topping off). |
| `sensor.car_odometer` | miles | Drives `sensor.car_parked`, trips and mileage. `total_increasing`, so it has long-term statistics. |
| `device_tracker.car_location` | zone / `not_home` | Unavailable when Tesla's cloud can't be reached. Names the place when away. |
| `lock.car_lock`, `climate.car_climate` | controls | Slide-to-confirm. Climate on = `heat_cool`; accept `heat`, `cool`, `auto` as "on" too. |
| `cover.car_frunk`, `cover.car_trunk`, `cover.car_charge_port_door` | controls | Slide-to-confirm. |
| `switch.car_sentry_mode` | control | |
| `button.car_flash_lights`, `button.car_honk_horn` | controls | A never-pressed button reads `unknown`; that is not "offline". |
| `button.car_wake` | wakes the car | Used by the wake-on-home-charge automation. Check your integration has it; the update script wakes the car through the library instead. |
| `sensor.car_inside_temperature`, `sensor.car_outside_temperature` | °F/°C | |
| `binary_sensor.car_user_present` | someone in the car | Splits trips. |
| `binary_sensor.car_status` | car online/awake | Tells "asleep" from "parked, awake". |
| `update.car_update` | software update | `on` while a newer version waits or installs. Attributes: `installed_version`, `latest_version`, `in_progress`, `update_percentage`. Reports only; it can't install (see `software-update.md`). |

## From the Wall Connector

Two integrations feed it, and the source setup used both:

| Entity | Integration | Notes |
|---|---|---|
| `sensor.wall_connector_status` | Tesla Wall Connector (local, polled every few seconds) | `charging` the moment it starts. |
| `binary_sensor.wall_connector_vehicle_connected` | local | Cable in, at once. |
| `sensor.wall_connector_vehicle_current` | local | A. Times grid voltage gives real kW. |
| `sensor.wall_connector_grid_voltage` | local | V. |
| `sensor.wall_connector_energy` | local | kWh, `total_increasing`: home charging energy for mileage cost. Counts charging losses and what the parked car uses, which is the real cost. |
| `sensor.wall_connector_total_power` | local | **Don't use**: counts a third phase on a split-phase service (14.6 kW for a real 11.5). |
| `sensor.wall_connector_vehicle` | Tesla Fleet (energy site, via the cloud) | VIN of the car on the charger. Can be `unknown`/`unavailable` while the local sensors work, so the package treats those as "the car". If another Tesla uses the same charger, drop that leniency. |

## Local presence sources (optional)

| Entity | Where from | Notes |
|---|---|---|
| `device_tracker.car_wifi` | UniFi (track only the car's client) | Confirms home only; the car leaves Wi-Fi when it sleeps. Leave UniFi's auto-created block switch for this client disabled. |
| `binary_sensor.car_in_garage` | a camera check you run | Event-triggered template in the package. The source used CLIP against labeled garage frames; YOLO failed on a night-vision top-down view. |

`rest:` isn't loaded in a default HA and adding it needs a restart, so local HTTP checks (like the camera one) use
`rest_command` + an automation that fires an event + an event-triggered template sensor.

## Derived (from `scripts/car_package.yaml`)

| Entity | Replaces in the apps | What decides it |
|---|---|---|
| `sensor.car_charge_state` | `sensor.car_charging` | Wall Connector first at home, else the car. Attribute `source`: `home_charger` / `car`. |
| `binary_sensor.car_plugged` | `binary_sensor.car_charge_cable` | Wall Connector at home, else the car. |
| `sensor.car_charge_power` | `sensor.car_charger_power` | Vehicle current × grid voltage at home, else the car. kW, one decimal. |
| `sensor.car_full_at` | `sensor.car_time_to_full_charge` | Range still to add ÷ charge rate, from the car's last report. |
| `binary_sensor.car_home` | `device_tracker.car_location == home` | Tesla, charger, Wi-Fi, camera, last answer. Attribute `source`. |
| `sensor.car_parked` | — | `driving` / `parked`, attribute `since` and `moved_at`. |
| `binary_sensor.car_in_garage` | — | Event from the camera check. |
