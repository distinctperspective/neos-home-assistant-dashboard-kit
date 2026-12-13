# Automations: lights, motion, occupancy, cloud devices

Lessons from automations that misbehaved in a lived-in house. Alerts and the house timeline are in
`alerts-and-timeline.md`; device quirks are in `devices-and-integrations.md`.

## Before you change one

- **Create a new enable helper, turn it on, then add it as a condition.** New `input_boolean`s start off. Why: a
  new per-room "motion lights" switch was about to be added to six automations, which would have silently
  disabled all six.
- **Replay a narrower trigger against history first.** Count how many past positives the new rule would have
  missed. Why: "announce only when the object model sees a box" would have silenced all 40 logged deliveries,
  because every one came from the other detection method.
- **Check what fires when an integration reloads.** Its entities go `unavailable` and come back, so give
  "device turned off" triggers `not_from: [unavailable, unknown]`. Why: a reload done to investigate fired
  "TV off → TV lights off" again.
- **Test message text by rendering the template with test variables**, never by firing a fake event. Why: a fake
  doorbell or face event writes a false timeline entry and can set off the speakers.

## Occupancy and "room empty"

- **"Room empty" needs every presence source clear for a long window** (mmWave, thermostat occupancy and motion,
  about 30 min). Never a motion-only sensor with a short window. Why: Day mode turned off an office's lights and
  TV with someone sitting in it, because the rule checked only a PIR that hadn't seen movement for 5 minutes.
- **When the main sensor is `unavailable`, do nothing.** Don't fall back to a weaker sensor. Why: with the room's
  radar offline, "lights off when empty" fell back to a kitchen motion sensor that can't see the couch and turned
  the lights off every minute while people sat there.
- **Thermostat room sensors (ecobee-style) are slow.** They update every few minutes and hold "occupied" for about
  30 min after the last motion. Use them to keep a room "occupied" for lights-off rules; keep them out of
  motion-alert triggers and out of "someone is in there" on cards. For display, publish a separate sensor that
  clears about 10 min after the last motion on any motion sensor in the room. For "they just got up", use a fast
  motion sensor with a window of about 45 s. Why: a "motion elsewhere while the office is occupied" alert fired on
  the owner's own walk to the kitchen, and the office card read occupied 40 minutes after they left.
- **Give occupancy and motion groups a `device_class`**, or trigger on their plain state. Why: the "occupancy
  detected" trigger skipped a group with no class, so a new alert would never have fired.
- **Re-read the mode after any wait.** An automation that waits (delay, `wait_for_trigger`) and then sets lights by
  house mode must evaluate the mode after the wait. Why: a 3-minute "dim the hall to Night level" timer outlived
  the switch to Sleep and turned the hall back on for the whole night.

## Motion lights

- **Don't override a light someone chose.** Night/sleep motion-on does nothing if any light in the room is
  already on. Why: someone turned on only the counter light; walking in then set the ceiling and dining lights to
  5%, which looked like "the lights dimmed on their own".
- **Publish the auto-off countdown from HA**: one template sensor per room with the time its auto-off will fire
  (empty when lights are off, the room is occupied, or the mode has no auto-off). Every app renders that. Write the
  off automations with state triggers and `for:` so lights go off when the countdown says zero. Why: off
  automations that checked every 5 minutes turned lights off up to 5 minutes late.
- **A light that keeps cycling: compare the trigger's history with the room's other sensors before changing
  anything.** Short blips that only the camera saw point at the camera (a web in the infrared, the light switching
  itself). Options: require agreement, use person detection, or clean the lens. Why: a garage light came on every
  10-20 min from 8-second camera blips no other sensor saw. It was a spider web; no automation change was needed.
- **Vendor-app minimum levels are invisible to HA.** HA reports whatever brightness the cloud stored, not real
  output. Find the lowest visible level by stepping it up while the owner watches, then write it in the
  automation's description. Why: HA showed 5-10% after asking for 1%, but the lights were dark until 18%.
- **`transition` is silently dropped** by lights that can't fade, so passing it to a mixed group is safe, but tell
  the owner which ones won't fade. Hue fades color itself; the Govee MQTT bridge fades brightness and switches
  color at once.

## "Outside is dark"

Publish one "outside dark" flag and use it for both the evening lights-on and motion brightening, morning
included:

- A UniFi Protect camera's `is dark` binary sensor, **from a camera no house light shines on**, held 2 minutes,
  combined with sun elevation below −1°.
- Bounded: never earlier than 45 min before sunset, always by 30 min after. Catch up after a restart.

Why: cameras next to porch lights flipped dark/light a dozen times a night (Protect gives no lux number), and
motion brightening tied to house mode turned the outside lights on an hour before dusk.

## Cloud devices in automations

A cloud command that fails is only logged; the run still ends as a success.

- **Repeat "on" until the light reports on** (3 tries, 3 s apart) for lights on a flaky cloud integration. Why:
  two of three kitchen lights answered "Failed to turn on", and because the third came on, every later motion was
  skipped by the "do nothing if a light is on" guard.
- **Check that "off" happened**: read the final state a minute later, retry once, alert if still on. Some bridged
  lights have a light entity and a separate power switch (govee2mqtt); test both, and if the controller ignores
  light-off, use the power switch in automations and app controls. Why: outdoor lights stayed on 19 hours; the
  light-off went out with no error and the controller ignored it.
- **Schedule automations that drive cloud devices use `mode: restart`.** Send the flaky devices last, one call
  each, and make any backup step re-check each device's state instead of a flag. Why: a dawn "off" call hung for
  hours, and the `single`-mode automation silently skipped its 45-minute backup and would have skipped that
  evening's dusk run too.
- For integrations that hang outright, see "Cloud integrations that hang" in `devices-and-integrations.md`.

## Scenes

A scene has no on/off state, only the last time it ran. Work out "All on / All off" from the member lights, and
drop members that no longer exist. Why: the owner expected scene buttons to show state, and the scenes still
listed deleted lights.

TV boot flicker (LG webOS reports on → off → on): see "TV lights follow the TV" in `house-modes.md`.
