# Devices and integrations: quirks, cleanup, "who did it"

## Replacing, removing and cleaning up

To keep apps unchanged when hardware is replaced, take over the old entity id (see `locks-and-presence.md`). For
everything else:

- **Before replacing or removing an entity, search every automation, script, scene, light group, dashboard,
  `person` tracker list, notify target and the apps' entity lists. Swap every reference, then search again.** Why:
  scenes and automations skip a missing entity silently. A bedtime scene still targeted a removed light, so the
  new lights stayed on every night; a guest-room scene had only dead entities and did nothing for months; one
  automation had failed hundreds of times on a renamed lock. Run a periodic check that lists config referencing
  entities that don't exist. App-side id drift is in the `start-here` skill (`references/drift.md`).
- **Clean up in an audit first**: report three groups (safe to delete, needs the owner, broken things to fix), then
  re-check each item is still dead and unreferenced right before deleting it. Back up `core.entity_registry` and
  `core.device_registry` first. Why: one "dead" scene was still used by an Away automation, and an offline alert was
  still addressed to a deleted phone.
- **Before deleting a `mobile_app` registration**, remove its tracker from every `person` and repoint notify
  targets. Why: a person was still linked to a stale Companion tracker that would have kept deciding her
  home/away.
- **To drop one unwanted entity from a multi-sensor device, disable the entity**; delete the device only when none
  of its entities is in use. Why: the unwanted PIR and the presence sensor in use were two entities of one device.
- Expect limits: YAML entities need a config edit, some integrations refuse to delete their devices, config-entry
  titles can't be renamed from the API. Never rename entity ids as part of cleanup.

## One integration per device

When a device reaches HA twice (a native integration and HomeKit Controller, or cloud and local), use the more
reliable one in automations and apps and ask before removing the other's entities. When the owner says "I only have
N sensors", look for this first. Why: rooms showed "Temp sensor · Offline 8 d" rows that were thermostat sensors
seen again through a dead HomeKit pairing, and an office automation waited on three occupancy sensors in a room
with two.

## Offline looks like a value

- **A dead battery shows as `unavailable`, not low.** Alert on battery sensors unavailable for more than about a
  day, not only on a low percentage. Why: the sensor most in need of a battery never got a low-battery pill; it had
  dropped off Zigbee.
- **A battery sensor stuck "on" after being moved is probably offline**: check its last-seen first, since HA keeps
  the last report. A short button press wakes it and queued commands go out; pulling the battery for 10 s is the
  fallback and it stays paired.
- **A plug or sensor that has read exactly 0 for days**: check its network last-seen before calling it idle, and
  publish "Offline", not 0. Why: two energy plugs had shown 0 W for weeks; they'd been off the network since the
  readings stopped.
- **Cloud entities go `unavailable` on short upstream blips.** Show the last known value with "as of <time>" (a
  trigger-based sensor or history) and say "No update" rather than "Offline". Why: a DNS timeout at the generator
  vendor's cloud made the app say "Offline" about a generator that was fine.

## Batteries

- **Z-Wave**: after a battery swap, press the device's battery-maintenance (idle) button entity and clear the
  tamper flag from opening the cover. Low-battery UI reads the level and that flag. Why: a sensor read 100% but kept
  a red "replace battery" icon from a flag stuck on for three weeks.
- **Zigbee2MQTT** keeps the old percentage for up to 24 h after a swap, and re-interviewing doesn't refresh it. To
  refresh now, wake the device and read `genPowerCfg` `batteryVoltage` **alone** from the Z2M dev console. Why:
  asking for `batteryPercentageRemaining` in the same read failed the whole read with UNSUPPORTED_ATTRIBUTE.

## Cloud integrations that hang

- A repeating "Updating <integration> took longer than the scheduled update interval" every 30 s means a cloud
  integration is stuck: states frozen, commands go nowhere, the vendor's app still works. **Reload that
  integration, not HA.** Consider an automation that reloads it after an internet line switch, or when the warning
  repeats for a few minutes while the internet is up. Prefer local Zigbee or Z-Wave switches for motion lights.
  Why: Leviton Decora Wi-Fi's library waits forever (`read timeout=None`) on one kept-alive connection; after a
  15-second drop or a line failover, all its lights were dead in HA for hours.
- **Zigbee2MQTT can stop sending to a few devices while HA and Z2M agree on state.** Count commands sent against
  device replies in the log, restart the Z2M add-on (not HA), and ask the owner to report the next time at once,
  while the log still covers it. Why: two bulbs got 24 commands each and none went out over the radio.

## Who changed it

- Read the logbook **context**: an HA automation, script or user leaves one (a `user_id` means a person did it in
  an app); a change with none came from outside HA. Read it before calling a run noise. Why: a run blamed on a
  connection blip was the owner changing a setting.
- For cloud-polled Wi-Fi switches, "outside" covers the wall paddle, the vendor's app and voice assistants alike,
  and the logged time is the poll (up to about 30 s late), so two presses can look simultaneous. Say that rather
  than guess. Z-Wave and Zigbee switches report presses directly (and support multi-tap). Why: two lights going off
  0.1 s apart were first blamed on a voice command; it was the owner at the wall.
- **A wall-switch press can be a condition:** a state change with no user and no parent context came from the
  device. One rule here sets a light to 100% when it's switched on at the wall in Sleep mode, so a deliberate press
  beats the dim motion level; motion-on only acts when the light is off, so the two don't fight. The caveat above
  applies: on cloud-polled switches "no context" also covers the vendor app and voice.
- **"The thermostat won't turn on"**: compare `hvac_action` with the set point and room temperature, then watch the
  logbook live while the owner repeats the action. Why: it was in Cool with the set point above the room, so it sat
  idle, and the earlier "off" came from the thermostat's own app.

## Thermostats (ecobee)

- **HA doesn't expose the thermostat's own set-point limits.** `min_temp`/`max_temp` are the hardware range
  (44.6-95°). Get the real range from the thermostat's settings or the owner and publish it as a helper for slider
  ends. Why: a 60-85° slider let the owner pick values the thermostat refused (its limits were 65-80°).
- HA gives the preset (`temp` means a temporary hold) and the active set point, not the schedule or when a hold
  ends. Derive the schedule from about 10 days of preset history.
- Preset names are lowercase (`home`, `away`). Why: an automation using capitalized names did nothing.
- Cancel a hold with `climate.resume_program`.
- A half-degree set point that persists is stored on the thermostat; re-saving the comfort setting there fixes it.
- Room-sensor batteries come through the HomeKit Controller device, not the ecobee integration. Room-sensor
  occupancy is slow (see `automations.md`).

## TVs and media

- **TV power**: HA can't turn on LG webOS or Samsung TVs without wake-on-LAN. Turn them on by waking the attached
  Apple TV (HDMI-CEC), turn them off directly, and read on/off from the TV itself. Why: reading status through the
  Apple TV showed "off" while the TV was on in a built-in app.
- **Volume** goes to the TV's own integration unless the Apple TV has "Control TVs and Receivers" on. Why: volume
  sent through the Apple TV was accepted with no error and changed nothing.
- **Wire webOS TVs to Ethernet.** Why: an LG on weak Wi-Fi kept dropping out; the integration waits only a couple
  of seconds to connect.
- Leave shared-room TVs out of a bedtime "all off".
- **Every Apple TV fails with "Multicast is broken" right after an HA restart**, while other machines see them:
  reboot the HA host or VM (`hassio.host_reboot`), not Core, with the owner's OK. Why: Core restarts and reloads
  didn't help; a host reboot brought discovery back.
- **Cast speakers can stay unavailable after a reload** while displays reconnect. Check every Cast device came back;
  check the speakers' Wi-Fi network/VLAN or add them as known hosts. One missing member makes a whole speaker group
  unavailable. Why: six speakers dropped at one reload, and doorbell announcements played on two displays for days
  before anyone noticed.

- Show volume up/down buttons when a media player reports no volume level (a streaming box on some TVs); a slider
  has nothing to show.

## Pending updates in the apps

Publish one sensor listing pending updates for HA, add-on store components, network gear and the home server, and
show it in Settings. A "check now" button calls a script (so any member can run it) that refreshes those update
entities. Leave the car out. Why: refreshing its update entity polls a paid API and can reach a sleeping car.

## Govee lights

- Buy models with **Wi-Fi and LAN Control** (or Matter), never Bluetooth-only. Turn on LAN Control in the Govee
  app so govee2mqtt finds them; ignore "Govee Bluetooth" discovery cards. Don't add the official local Govee
  integration next to govee2mqtt. Why: a Bluetooth-only strip never appeared, Govee's cloud doesn't list some Wi-Fi
  models, and two integrations create a second copy of every light.
- Some models answer direct queries but not the multicast scan. **Probe the IP directly**, then put those addresses
  in govee2mqtt's direct-IP list with DHCP reservations. Why: otherwise they silently fall back to Govee's cloud.
- Scenes made (or AI-generated) in the Govee app reach HA only as their base color, so an HA scene can't save them.

## Other integrations

- **HomeKit Controller device stuck on an old port** after it reboots (HA retries the old port while mDNS
  advertises a new one, checked from another machine): if reloads and a restart don't help, with the owner's OK,
  stop HA, back up `.storage/core.config_entries`, change that entry's stored port, start HA. Try this before
  re-pairing, which can rename every entity automations use. Why: five reloads, two restarts and a power-cycle
  didn't help; editing the one number fixed it in a minute with every name intact.
- **Tuya**: HA's integration links only Smart Life or Tuya Smart accounts. Say early that a device on a brand's own
  Tuya app may refuse to move, and don't suggest key extraction or reflashing for low-value devices.
- **Irrigation controllers' "next run" can ignore their own restrictions** (RainMachine checks them only when a
  run is due). Compute "next watering" in HA as the first time the restrictions (month, weekday, freeze, rain delay)
  allow, show "at the earliest" when unsure, and confirm how the controller numbers weekdays. Why: it kept saying
  "Next: Today 4:37 AM", already past, during a month-long restriction.
- **News headlines**: use the HACS Feedparser sensor (a list), not the built-in Feedreader (newest only). It's
  YAML-only and needs a restart; after the owner pastes the config, check it was saved before restarting. Google
  News RSS is sorted by relevance and titles end in " - Source". Its links are redirects; to get `og:image`, decode
  to the article and read the whole page (it sat near the end of about 600 KB).

## Check where a reading comes from

Before putting "temperature" or "conditions" on screen, compare the entity with the integration's others and look
at how often it updates. Prefer an observed station over model output. Why: a generator's "outside temperature" was
its vendor cloud's weather report, matching the integration's weather entity and changing every ~2 h; met.no
"current conditions" said "Clear" while the nearby NWS station read cloudy.
