# The HA side

`scripts/car_package.yaml` holds the template sensors and the `shell_command`. Automations and the install script
live in HA's own storage (paste the YAML below into the editors' YAML mode). Write the reason into each
`description`, so the next person knows why it is there.

## Getting the VIN without writing it down

Every template that needs to know "is it this car on the charger" looks the VIN up from the car's device:

```jinja
{% set ids = device_attr(device_id('sensor.car_charging'), 'identifiers') | list %}
{% set vin = (ids | first)[1] if ids else '' %}
```

`identifiers` is a set of `(domain, id)` pairs; the car's Tesla Fleet device has one, `('tesla_fleet', <VIN>)`.
Python scripts read `/config/.storage/core.device_registry` and take the `tesla_fleet` identifier that is 17
characters long: the integration's config entry doesn't carry the VIN, and the energy site and Wall Connector devices
have identifiers of other lengths. With two cars on the account, also match the device name.

## Charging state: `sensor.car_charge_state`

| Wall Connector | Car's last report | Result | Why |
|---|---|---|---|
| status `charging`, this car | anything | `charging` | Charging began; the asleep car said `disconnected` for about 2 more minutes. |
| connected, this car, not charging | `disconnected` / unknown | `stopped` | Plugged in; the car hasn't woken to say so. |
| nothing connected, car home | `charging`/`starting`/`stopped`/`complete`/`no_power` | `disconnected` | Unplugged; the asleep car said "complete, cable in" for 4 more minutes. |
| anything else (away, or the car knows better) | — | the car's state | Superchargers and other chargers only reach HA through the car. |

"This car" accepts `unknown`/`unavailable` for the charger's VIN sensor, which comes through the cloud and can drop
out while the local sensors work. Drop that if another Tesla uses the same charger.

`binary_sensor.car_plugged` is the same idea for the cable, and only uses the charger when `car_home` is on, so a
car plugged in elsewhere isn't marked unplugged by an empty garage charger.

## Power: `sensor.car_charge_power`

At home: Wall Connector vehicle current × grid voltage ÷ 1000, one decimal. Its `total_power` sensor assumes three
phases and read 14.6 kW for a real 11.5 on a split-phase service. Away: the car's `charger_power`.

## Time to full: `sensor.car_full_at`

`full_at = last report + (range × (limit − battery) ÷ battery) ÷ charge_rate` hours, where "last report" is the
latest `last_updated` of range, rate and battery. The car's own `time_to_full_charge` said 20 minutes for a charge
that took about 50 right after waking, then only moved when the car revised it, so apps counted "Full in 4m" with 10
left. Publish a timestamp, not "minutes left": every app counts down from it with its own clock (once a minute while
charging), and a minutes sensor would need HA to update it every minute. At or above the limit (topping off), fall
back to the car's estimate. `none` when not charging, so apps hide the line.

## Parked or driving: `sensor.car_parked`

The odometer rises every poll while driving (the integration reads the car about every 5 minutes then). A rise in
the last 12 minutes (720 s) is `driving`. `moved_at` is kept in the sensor's own attributes, so a restart doesn't
reset "parked since" the way the odometer's `last_changed` would. `since` is the drive's start while driving and
`moved_at` while parked; apps show "Driving · for 20m" or "Parked at Home · 3h".

## Home: `binary_sensor.car_home`

Order and reasons are in the package comments. Two things that were learned the hard way:

- **Tesla "away" doesn't always win.** A short trip ended, the car slept before the cloud heard it arrive, and a
  stale fix 600 m out said "Away" all night while the car sat in the garage on Wi-Fi. Now Wi-Fi or the camera win
  if they saw the car home after the last odometer rise (`car_parked.moved_at`). Leaving still goes away as soon as
  Tesla sees the odometer rise.
- **Use `moved_at`, not the tracker's `last_changed`.** A reload of the integration resets `last_changed`.

`source` attribute (`tesla`, `charger`, `wifi`, `garage_camera`, `last_known`) is for debugging, not display.

## Automation: wake on home charge

```yaml
alias: Car wake on home charge
description: >-
  The Wall Connector knows a charge started at once; the car only reports through Tesla's cloud once awake, a minute
  or more later. Waking it now makes battery, range and charge rate follow within seconds.
mode: single
triggers:
  - trigger: state
    entity_id: sensor.wall_connector_status
    to: charging
conditions:
  - condition: template
    value_template: >-
      {% set ids = device_attr(device_id('sensor.car_charging'), 'identifiers') | list %}
      {{ states('sensor.wall_connector_vehicle') in [((ids | first)[1] if ids else ''), 'unknown', 'unavailable'] }}
actions:
  - action: button.press
    target:
      entity_id: button.car_wake
```

Wake on events, never on a timer: a car kept awake drains its battery, and every wake is a Fleet API command.

## Automation: reconnect

```yaml
alias: Car reconnect
description: >-
  After an internet drop the Tesla integration stayed unavailable. While the tracker is unavailable, ask for a fresh
  read every 2 minutes and when the internet comes back; after 20 minutes reload the integration.
mode: single
triggers:
  - trigger: time_pattern
    minutes: /2
  - trigger: state
    entity_id: binary_sensor.internet_up   # whatever tells you the WAN is back
    to: "on"
conditions:
  - condition: state
    entity_id: device_tracker.car_location
    state: unavailable
actions:
  - if:
      - condition: template
        value_template: "{{ now() - states.device_tracker.car_location.last_changed > timedelta(minutes=20) }}"
    then:
      - action: homeassistant.reload_config_entry
        target:
          entity_id: device_tracker.car_location
    else:
      - action: homeassistant.update_entity
        target:
          entity_id: device_tracker.car_location
```

A reload resets `last_changed`, so this reloads at most every 20 minutes on its own. This is for an unreachable
cloud (tracker `unavailable`), not a sleeping car: reloading while the car sleeps changes nothing and costs API calls.

## Automation: wake after an HA restart

```yaml
alias: Car wake after restart
description: >-
  After every HA restart the car's entities stayed unknown until it next woke, and the apps showed it offline.
  Reloading the integration while it slept changed nothing and cost API calls; one wake fixed it.
mode: single
triggers:
  - trigger: homeassistant
    event: start
actions:
  - delay: "00:03:00"
  - condition: template
    value_template: "{{ states('sensor.car_battery_level') in ['unknown', 'unavailable'] }}"
  - action: button.press
    target:
      entity_id: button.car_wake
  - delay: "00:00:30"
  - action: homeassistant.update_entity
    target:
      entity_id: sensor.car_battery_level
```

Once per start, never on a timer. Don't add hourly reloads "to keep it fresh".

## Automation: charging alerts

Two rules, both learned from double or false alerts:

- **"N minutes left" fires once per charge.** Guard it with "already sent since this charge began", not with the
  estimate's value. The estimate can pass zero before the car's next 5-minute refresh and then jump back, which
  re-armed the alert and sent "10 minutes left" twice in one charge.
- **"Charging started" waits about a minute.** A quick plug and unplug then sends nothing, and the car has time to
  report its numbers.

```yaml
# The "sent since this charge began" guard: this automation's last run is older than the charge's start.
conditions:
  - condition: state
    entity_id: sensor.car_charge_state
    state: charging
  - condition: template
    value_template: >-
      {{ this.attributes.last_triggered is none
         or this.attributes.last_triggered < states.sensor.car_charge_state.last_changed }}
```

For "started", trigger on `sensor.car_charge_state` to `charging` with `for: "00:01:00"`.

## Automation: open the garage on arrival

Open only when all of these hold:

| Condition | Why |
|---|---|
| The driveway camera saw a vehicle or motion in the last minute | the car is actually there, not passing |
| The driver's phone was on the car's Bluetooth in the last ~6 min | they're in the car, not walking home |
| Their last phone fix is under 3 min old and within ~0.3 mi of home | fresh and close, without waiting for HA's "home" |
| They had been away more than 3 min | it never opens while they back out |
| The door is closed and a per-person switch is on | off by default; the owner opts each person in |

- **Don't require HA to have marked them home.** Why: the first version did; the phone went quiet for 4 minutes while
  switching from cellular to home Wi-Fi about 330 m out, and the door stayed shut. With the near-home fix rule it
  opened about 14 s after the car reached the driveway.
- **Don't use the car's cloud location.** It is polled about every 5 minutes, far too slow for a driveway.
- The phone app reports the audio route (car Bluetooth or not) and refreshes it every minute while connected. That's
  one of the few things only the device knows; HA does the deciding.

## Garage camera check (optional)

An automation every 5 minutes and 90 s after a garage door moves calls a `rest_command` against whatever looks at a
camera snapshot, then fires `car_garage_check` with `{present, score}`. The package's event-triggered binary sensor
holds the answer. Use `rest_command` + event rather than a `rest:` sensor: `rest:` isn't loaded by default and adding
it needs a restart.

## Script: install the update

See `software-update.md` for the whole flow.

```yaml
alias: Car update install
description: >-
  Starts the car's waiting software update for the apps' Install button (they ask with slide-to-confirm first).
  HA's update entity only reports, so this runs shell_command.car_update. Fails with Tesla's reason (for example,
  the update hasn't finished downloading), which the apps show.
mode: single
sequence:
  - if:
      - condition: state
        entity_id: update.car_update
        state: "off"
    then:
      - stop: The car is already up to date
        error: true
  - action: shell_command.car_update
    data:
      action: install
    response_variable: r
  - variables:
      out: >-
        {{ (r.stdout | from_json) if (r.stdout or '').startswith('{') else {'ok': false, 'error': 'The update script failed'} }}
  - if:
      - condition: template
        value_template: "{{ not out.ok }}"
    then:
      - stop: "{{ out.error }}"
        error: true
```

This is the shape running in the source setup. `stop` takes a template, so `error: true` with `"{{ out.error }}"` makes
the app's service call fail with Tesla's own words ("update not downloaded yet"); the apps catch the error and show its
message. Check the update entity first: installing with nothing waiting is a billed Fleet API call for nothing.

## Changing any of this

Back up the file on HA first, run a config check, then `template.reload`. A new `shell_command` needs a restart;
ask before restarting.
