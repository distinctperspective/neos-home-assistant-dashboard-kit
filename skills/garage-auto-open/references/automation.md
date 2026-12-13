# The automation, and how to debug it

Entity ids are examples. Keep the automation in HA's own storage and put the reasons in its `description`
(`ha-backend` skill, `automations.md`: check an id is unused before creating one).

## Helpers

| Helper | Purpose |
| --- | --- |
| `input_boolean.garage_auto_open_alex` | The driver's switch. Off by default. |
| `input_text.alex_car_bluetooth` | Part of the car's Bluetooth name as the phone reports it. |
| `input_datetime.alex_car_seen` | When the phone was last on that car's Bluetooth. |
| `input_boolean.alex_in_car` | On while connected; turns itself off after 4 hours. |

## Car Bluetooth: from the phone to a timestamp

The app fires an event with each position it sends (`ha-backend` skill, `mobile-app.md`, "Things only the phone
sees"): `app_car_audio {device, name}`, on every change and once a minute while connected.

```yaml
alias: Alex car Bluetooth
mode: queued
triggers:
  - trigger: event
    event_type: app_car_audio
    id: audio
  - trigger: state
    entity_id: input_boolean.alex_in_car
    to: "on"
    for: "04:00:00"
    id: stale
conditions:
  - condition: or
    conditions:
      - condition: trigger
        id: stale
      - alias: From the phone Alex shares from
        condition: template
        value_template: >-
          {{ trigger.event.data.device | default('') != ''
             and trigger.event.data.device == (states('input_text.app_phone_alex').split('|') + [''])[1] }}
actions:
  - variables:
      car: "{{ states('input_text.alex_car_bluetooth') | lower | trim }}"
      name: "{{ (trigger.event.data.name | default('') | lower) if trigger.platform == 'event' else '' }}"
  - if: "{{ car not in ['', 'unknown', 'unavailable'] and car in name }}"
    then:
      - action: input_boolean.turn_on
        target: { entity_id: input_boolean.alex_in_car }
      - action: input_datetime.set_datetime
        target: { entity_id: input_datetime.alex_car_seen }
        data: { timestamp: "{{ now().timestamp() }}" }
    else:
      - action: input_boolean.turn_off
        target: { entity_id: input_boolean.alex_in_car }
```

Match on the car's name so headphones don't count. Send it from whichever part of the app sends positions in the
background. Why: after a native sender took over trips, only the JS side still reported the car, about every 6
minutes, and arrivals saw a sighting 8-9 minutes old.

## The open

```yaml
alias: Open garage when Alex drives home
mode: single
triggers:
  - trigger: state
    entity_id: binary_sensor.driveway_motion
    to: "on"
  - trigger: state
    entity_id: binary_sensor.driveway_vehicle_detected
    to: "on"
  - trigger: state
    entity_id: person.alex
    to: home
    not_from: [unavailable, unknown]
  - trigger: state
    entity_id: input_datetime.alex_car_seen
conditions:
  - condition: state
    entity_id: input_boolean.garage_auto_open_alex
    state: "on"
  - condition: state
    entity_id: cover.garage_door_1
    state: closed
  - alias: Alex is arriving
    condition: or
    conditions:
      - alias: Just marked home (last 5 minutes)
        condition: template
        value_template: >-
          {{ is_state('person.alex', 'home')
             and (now() - states.person.alex.last_changed).total_seconds() < 300 }}
      - alias: Away 3+ minutes, last fix close to home and fresh
        condition: template
        value_template: >-
          {% set p = states.person.alex %}
          {% set t = states.device_tracker.alex_phone %}
          {% set d = distance('zone.home', 'device_tracker.alex_phone') %}
          {{ p is not none and t is not none and p.state == 'not_home'
             and (now() - p.last_changed).total_seconds() > 180
             and (now() - t.last_updated).total_seconds() < 180
             and d is not none and d < 0.7 }}
  - alias: On the car's Bluetooth in the last 10 minutes
    condition: template
    value_template: >-
      {% set t = state_attr('input_datetime.alex_car_seen', 'timestamp') %}
      {{ t is not none and now().timestamp() - t < 600 }}
  - alias: Driveway saw movement in the last minute
    condition: template
    value_template: >-
      {{ is_state('binary_sensor.driveway_motion', 'on')
         or is_state('binary_sensor.driveway_vehicle_detected', 'on')
         or (now() - states.binary_sensor.driveway_motion.last_changed).total_seconds() < 60
         or (now() - states.binary_sensor.driveway_vehicle_detected.last_changed).total_seconds() < 60 }}
actions:
  - action: cover.open_cover
    target: { entity_id: cover.garage_door_1 }
  - action: script.app_push
    continue_on_error: true
    data:
      title: Garage
      message: Garage Door 1 opened automatically for Alex
      group: doors
  - delay: "00:05:00"   # with mode single: nothing re-opens the door for 5 minutes
```

Notes:

- `distance()` answers in your HA unit system: miles on US units, kilometers on metric. Check one value in the
  template editor before trusting a number. 0.7 here is miles.
- `device_tracker.alex_phone` is the phone that person shares from, not a Wi-Fi client tracker.
- The near-home branch needs the person's state to be `not_home`. A named zone that overlaps the last mile gives a
  zone name instead and that branch won't pass; keep other zones clear of the approach.
- `not_from: [unavailable, unknown]` on the person trigger: a restart looks like an arrival otherwise.
- In the "opened at night" alert, skip openings within 90 s of this automation's `last_triggered`.

## Choosing the windows from your own data

1. For a week, leave the switch off and note each real arrival time (the driveway camera's vehicle event).
2. For each arrival read: how far from home and how old the phone's last fix was, and how old `alex_car_seen` was.
   The phone's debug events show sends that waited (`expo-phone-tablet` skill, `location.md`, "Diagnose from data").
3. Set the distance, fix-age and car-seen windows just past the worst normal arrival. Wider windows open the door
   for more wrong situations: write down what you chose and why.

## When it didn't open

Open the automation's traces and find the run nearest the arrival.

| What you see | Cause | Fix |
| --- | --- | --- |
| No run at all near the arrival | No trigger fired: the camera missed the car, or the automation was mid-delay | Check the camera's events; check the last run's time |
| A run stopped at "arriving" | The phone's last fix was too old or too far, and "home" hadn't arrived | Read the phone's send gaps; widen from data, or fix the phone side |
| A run stopped at the car condition, and a fresh sighting landed seconds later | The late signal has no trigger | Add the `input_datetime` trigger |
| A run stopped at the car condition, sightings minutes apart during a drive | The background sender doesn't report the car | Report it with every position |
| Every condition passed, the door didn't move | The opener or its integration | Call `cover.open_cover` by hand; compare the local and cloud entities |

Explain a miss from the trace and the phone's events, never from a guess about signal or settings.

## When it opened and shouldn't have

Find the run in the traces and read which branch of "arriving" passed and how old each signal was. Tighten that
window, or add the missing fact (usually the car signal or the "away 3+ minutes" rule). Tell the owner what opened it.
