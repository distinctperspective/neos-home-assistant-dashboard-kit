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
- **When the main sensor is `unavailable`, do nothing.** Don't fall back to a weaker sensor on the same terms. Why:
  with the room's radar offline, "lights off when empty" fell back to a kitchen motion sensor that can't see the
  couch and turned the lights off every minute while people sat there.
- **An `off` condition is false while the entity is `unavailable`,** so a gate built on one sensor never passes while
  that sensor is dead. Why: with a radar offline, the bedtime automation ran every 2 minutes all night and failed its
  conditions every time; hall, patio and fence lights stayed on until morning. One dead sensor took out the whole
  night shutdown.
- **A gate that must pass eventually gets three ways through:** the main sensor clear for the normal window (10
  min); the main sensor unavailable **and** a weaker one clear for much longer (30 min, because it sees less of the
  room); and a hard latest time (1 AM). A lights-off branch may accept "clear 5 min or unavailable" only when other
  live sensors must also be clear. This is the one exception to "do nothing": a longer window plus another source,
  never the weaker sensor standing in on the main one's terms.
- **Anchor a "just turned on" grace period to one local light, not a light group.** A group's `last_changed` only
  resets once every member has been off together, and one slow member (a LAN strip that lags about 6 s) means it
  never does on a manual turn-on. The guard then measures from the wrong moment.
- **Thermostat room sensors (ecobee-style) are slow.** They update every few minutes and hold "occupied" for about
  30 min after the last motion. Use them to keep a room "occupied" for lights-off rules; keep them out of
  motion-alert triggers and out of "someone is in there" on cards. For display, publish a separate sensor that
  clears about 10 min after the last motion on any motion sensor in the room. Why: the office card read occupied 40
  minutes after they left.
- **Don't try to detect "that was them walking out" with a short window.** A rule that treated motion within 45 s
  of the desk sensor as the person leaving was removed: that sensor fires every 10-40 s while someone works, so it
  swallowed real alerts. One walk-through gets one alert through a cooldown timer (2 min) instead.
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
- **A `for:` timer restarts on any moment of `unavailable`.** Keep a slow backstop poll (every 10 minutes) for the
  edge that was missed, never a per-minute one (see "Cloud devices" below for what that did).
- **One automation owns a light in each house mode.** Say so in both descriptions. Why: one automation set a
  dining light to 100% from its own zone while another set it to 5% from kitchen motion in the same mode, and the
  light visibly fought itself every time someone walked in.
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

- **Dusk:** the sun below −1° **or**, if sooner (a cloudy evening), a UniFi Protect camera's `is dark` sensor held 2
  minutes, **from a camera no house light shines on**. The camera can only make it earlier, and never before 45 min
  before sunset (a dark storm in the afternoon). Catch up after a restart.
- **Dawn:** the sun back above −1° **and** that camera reading light, so a dark cloudy morning keeps the lights on;
  at the latest 45 min after sunrise. Don't tie it to Day mode.
- **Pick the angle with the owner's eyes:** have them say "now" when the light level is right and read the sun's
  elevation at that moment (−0.9° here, 2 minutes after sunset; the camera went dark about 15 minutes later). An
  angle follows the seasons; a clock offset doesn't.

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
- **A hung cloud call wedges `queued` and `single` automations.** Use state triggers with `for:`, `parallel` for an
  on/off automation and `restart` for motion-on, and check a light is on before sending off. Why: a `queued`
  automation (max 10) with a 1-minute poll filled its queue in ten minutes and a garage ignored motion for two
  days; a `single` motion automation dropped 16 triggers as "already running"; and the poll had been sending "off"
  to lights that were already off 1,440 times a day.
- **Turning off an `unavailable` light succeeds and does nothing.** Retry every 30 s (up to 10 times) until the state
  reads `off`, and alert when a light an automation depends on has been unavailable for 15 minutes, with a helper
  as a latch so the "it's back" notice only follows a real outage. Why: a Bluetooth light strip stayed on all night
  while the automation reported success.
- **In a routine that must finish, every device step gets `continue_on_error`,** and the steps most likely to fail
  (a push, a TV that reads unavailable when it's already off, cloud lights) go last. Why: one offline device stops
  everything after it, and in a bedtime routine what comes after is the lock and the garage doors.
- For integrations that hang outright, see "Cloud integrations that hang" in `devices-and-integrations.md`.

## Scenes

A scene has no on/off state, only the last time it ran. Work out "All on / All off" from the member lights, and
drop members that no longer exist. Why: the owner expected scene buttons to show state, and the scenes still
listed deleted lights.

TV boot flicker (LG webOS reports on → off → on): see "TV lights follow the TV" in `house-modes.md`.
