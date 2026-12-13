# Locks and presence

## Replace a device without touching the apps: take over its entity id

When new hardware replaces old, rename the old entities to `*_old` (and disable the old device), then give the new
entities the old ids (`lock.front_door`, `binary_sensor.hallway_motion`, with the same `device_class`). Every
automation, dashboard, app, widget and watch face keeps working with no change. Back up
`.storage/core.entity_registry` and `core.device_registry` first (`*.bak-<tag>-YYYYMMDD`). Why: this replaced a
lock and three presence sensors with zero app releases.

Search the apps for hard-coded sub-entities (zones, extra sensors) afterwards. Why: two couch zones that no longer
existed stayed listed in two apps' constants and showed as unavailable.

## Aqara U200 lock over Matter

What finally worked after an hour of Aqara app failures:

- **The Aqara hub (M200) does not bridge Matter or Thread locks to HA.** Its Matter bridge carries some sensors
  only. Share the lock to HA directly with a Matter pairing code (multi-admin from the Aqara app).
- "Hub not on same local network" / "LAN cannot connect to Primary Matter Controller" in the Aqara app was fixed
  by a new cable on a different switch port and standing next to the hub. The network itself tested fine.
- Lock → Third-Party Matter Ecosystems → Matter Pairing Code said "QR code failed to load"; a retry showed the
  11-digit code. Commission it from HA's Matter server websocket with that code.
- "Add to Apple Home" from iOS never showed up in Apple Home; don't spend time there.
- Matter may report a different model name than the box. Go by the node.

**Who unlocked it** — the limits, tested:

- The Matter `LockOperation` event's user index is empty for fingerprints and app-made codes, and Aqara's cloud
  developer API gives 0 for fingerprint and manual alike. The lock's Matter feature map has PIN users but no
  fingerprint users. Only **PIN codes created through HA** (`matter.set_lock_user` + `matter.set_lock_credential`)
  carry a user. Don't retry the other two routes.
- The lock's `changed_by` is the only field that says **how** (Biometric = fingerprint, Keypad = code, Manual =
  thumb turn or key, Remote = an app outside HA, Auto = its own auto-lock), and HA updates it a few milliseconds
  **after** the state. In a lock alert, wait a moment before reading it, or it names the previous operation. Skip
  unlocks made by an automation that sends its own alert.
- `changed_by` goes stale between operations, so for **who**, use the logbook context instead: an HA
  command has a `context.user_id` and a `lock.unlock` service call; a change at the lock has none.
- Have every front end call a small `script.report_action` about 2 s after a lock/unlock with the device it came
  from ("phone", "Mac app", "home screen widget"), which writes one logbook line. Why: without it, an unlock from
  one of several signed-in devices couldn't be traced to a device.
- To get user slots at all, run a bridge that listens to the Matter server for the lock's events and posts them to
  a `local_only` webhook trigger (see `patterns.md`). A `USERS` map in the package turns slot numbers into people.

**Adding lock users stalls the lock's events.** After `set_lock_user` / `set_lock_credential`, or reading all user
slots, expect HA to hear nothing from the lock for about 5 minutes. Add everyone's codes in one sitting and confirm
events flow again before relying on lock-triggered automations. A command that times out makes HA fall back to the
last state, which can fire a false "locked/unlocked" alert. Why: after one test code, HA missed 8 lock operations
for 5.5 minutes (auto-lock, hall lights and alerts all silent), then got them in one burst, plus one false "locked
by hand" push.

**Wake a sleepy Thread lock before an automatic unlock.** The moment the doorbell sees motion, send a harmless read
that really reaches the lock (credential or PIN-slot status). Actions that "get lock info" may answer from HA's
cache and wake nothing. Why: a face unlock waited 10 s in the Matter server before reaching the lock and the owner
used the fingerprint instead; the same unlock awake took under 0.5 s.

## Matter commissioning

- **A new, out-of-box Matter device isn't on the network yet.** HA can't commission it from a code alone ("No
  commissionable device was discovered") unless a phone with the HA companion app does the Bluetooth step. Add it in
  the phone's Home app or the vendor app first, then open a pairing window and give HA the new code. For Wi-Fi
  brands with a LAN API (Govee), the local integration may be simpler than Matter.
- **Report each attempt within a minute** instead of waiting out silent 3-minute timeouts, and get a fresh code per
  attempt: codes expire after about 10-15 minutes. Why: two codes expired during long silent waits.
- If discovery fails, commission by the device's or hub's IP directly.
- Wake a battery lock's keypad before generating the code. Why: the vendor app's "QR code failed to load" came
  from a sleeping lock.

## Presence sensors (Aqara FP2, FP300, FP400)

- **An FP2 stopped detecting people sitting still after a multi-day power outage**: couch zones showed a few
  minutes "on" while people sat there all afternoon, and "lights off on no movement" turned lights off within a
  minute of someone turning them on. Turn the motion-lights switch off while a sensor is suspect, and give any
  lights-off automation a grace period after a light is turned on.
- **Give every mmWave zone trigger a short dwell (3 s).** Camera person detections and a hardware-debounced PIR can
  stay instant. Why: a zone was recorded on for 5 milliseconds, and that blip switched on the patio and fence lights.
- **Radar presence lags a PIR by about 10 s and can update only on minute boundaries.** Use a PIR as the instant-on
  trigger and require every source clear for off. Why: in a garage the radar read present about 4% of the time,
  and a per-minute off check killed the light 12-59 s after it came on.
- **FP300** (Zigbee2MQTT): in "both" detection mode it waits for its PIR, which reaches only about 6 ft. Set the
  mode to `mmwave` (about 20 ft). PIR re-trigger interval 5 s. If range is still short, turn off "AI adaptive
  sensitivity" and check which side faces the room: the logo side is the back. Why: settings changes did nothing
  while the sensor faced the wall, and moving it to the other end of the hall fixed what lowering it made worse.
- **Measure range with a timed walk test**: someone calls out distances while you match them to state-change
  timestamps. Never call it fixed from one "on" event, which may date from walking away. Z2M doesn't report target
  distance, and spatial learning sends no "done" event, so allow about a minute with nobody in view (standing
  behind the sensor is fine). Why: one "on" was wrongly declared a 20 ft detection.
- **FP2 over HomeKit**: "Presence Sensor 1/2" lose their Aqara zone names, and one of them is whole-room presence.
  If one zone covers the room, show it as one row. Why: a single-zone room showed unexplained "Zone 1 / Zone 2"
  tiles.
- **FP400 zones**: Zigbee2MQTT can't draw zones, so draw them in the Aqara app. Two routes into HA:
  - Thread mode (blue breathing LED; purple is Zigbee), add it in the Aqara app via Matter using Apple TVs or
    HomePods as Thread border routers, draw zones, then share a secondary Matter pairing code to HA. Each zone
    becomes its own occupancy entity.
  - Zigbee to an Aqara M200 hub, then share the hub to HA via Matter. Same result: one occupancy entity per zone.
    An older Aqara M2 hub does not support the FP400.
- **Zones arrive with no names over Matter.** Walk each zone and watch which entity turns on, then rename.
- **Matter commissioning failed when HA ran as a VM whose virtual NIC filtered multicast** (on TrueNAS,
  `trust_guest_rx_filters` off): mDNS never reached HA. Turn it on and restart the VM, with the owner's OK. HA also
  needs IPv6 routes to the Thread mesh through the border routers.
- **No x/y positions in HA.** Over a hub's Matter bridge or HomeKit, the FP400 and FP2 give zones only. Positions
  need the FP400 commissioned to HA directly plus a HACS integration reading Aqara's vendor clusters, which needs
  the Matter server run with a different vendor id, which means recommissioning every Matter device (locks
  included). The FP2 only gives positions through Aqara's cloud or by flashing ESPHome (irreversible). Researched,
  not pursued; highlight zones instead.

## Auto-unlock on arrival

All three must hold, decided in HA:

1. A camera face match is strong: 2-4 agreeing frames at a match score of 0.60 or better, or 5 or more at 0.55
   (alerts use lower bars,
   about 0.45 at the doorbell and 0.55 at the driveway).
2. That person's `input_boolean.auto_unlock_<person>` is on. Off by default; only an admin can turn it on.
3. Their phone has them home.

**A photo fools the face match** (no live-face check), so the phone condition is the real safety, and a photo of
someone already home still passes. Full setup and warnings: `server-services` skill, `face-unlock-setup.md`.

Relock after 2 minutes. **Never weaken it to face-only** or to a looser phone rule without the owner asking. Why:
the face score alone has named the wrong family member in the driveway (0.50).

When auto-unlock "didn't work", check the arrival point first: more than once the cause was the phone's arrival
location never reaching HA (iOS held the app asleep), which is a phone-side fix (see `mobile-app.md`), not a reason
to loosen the rule.

**When an arrival automation needs several fresh signals** (phone position, car Bluetooth, a vehicle in the
driveway), trigger it again when each one arrives, not only on the first. Size the freshness windows to the phone's
measured send gaps near home (here 0.7 mi / 3 min and 10 min), and have the phone's sender include the car-Bluetooth
state and record each failed send's error and network type. Why: the garage didn't open because sends failed for
~3 min in a cell dead zone half a mile out, and the late Bluetooth report arrived 14 s after the last run with
nothing to re-check.

**"Make it faster": split the delay by timestamps first** (trigger → decision → command → device confirms) and name
the slow leg. Why: face-to-unlock took about 8 s; 2.5 s was HA and the face service, 5 s was the lock vendor's
cloud. Cloud face processing would have made it slower; only a local lock would help.

## Arrive/leave as its own fact

Publish `sensor.home_changes` (trigger-based) with `people: {"person.x": {"at": ..., "home": true|false}}`, counting
only real home ↔ not-home changes. Why: apps that used `person.last_changed` showed "left home" when someone left
work, and a restart looked like everyone arriving.

Arrival and departure **alerts** need more than that:

One automation judges every arrive and leave, for home and saved places:

- Never fire on a change from or to `unavailable` / `unknown`.
- Fire only when the person held the previous state for 2 minutes (an earlier version used 10). Why: after a host
  reboot a person read "away" for under a second and then "home"; a 5-minute `for:` on the new state didn't stop a
  false arrival alert.
- Arrive needs a fix within 100 m accuracy. Leave needs the position clearly outside: the radius plus the fix's
  accuracy, at least 30 m.
- **A leave waits up to 3 minutes for a fix that confirms it, then sends anyway, stamped with the time they left.**
  Why: a real "left home" alert was dropped when the phone sent nothing for 5 minutes.
- No extra leaving delay with GPS presence. Why: a 5-minute delay that existed only for Wi-Fi drops made every "left
  home" late.
- The person who moved never gets their own alert, and when nobody else is picked for a place, nothing is sent.

## What decides home/away

- **A `person` lists only phone trackers.** HA counts the person home if any tracker says home. Why: a laptop and a
  tablet left at home kept a person "home" for a whole trip.
- **Use GPS zones, not the Wi-Fi network name or UniFi client trackers**, once phone GPS is available. Remove Wi-Fi
  trackers from `person` entries, then disable them. Why: a travel router or VPN carrying the home SSID showed
  family members home while they were out of state. Wi-Fi trackers also broke when a phone switched between its
  random and real MAC, or a MAC passed to another family member's phone.
- Re-adding the UniFi integration brings old client trackers back; see `network.md`.
- **Renaming a person**: the first name is often a key (a push helper `input_text.push_<first>`, a calendar id,
  template matching). Update those together, keep the `person.*` entity id, and change both the person's name and
  the HA user's display name; they are separate, and the logbook shows the user's. Why: a misspelled name kept
  appearing in alerts and the logbook after the first fix.

## Zones

- **Zones from YAML or core config can't be edited through the zone API.** A save can return success and change
  nothing. Have the editor detect them and offer "move only" or "edit in config".
- **If saving the home zone "reverts", look for a `zone.home` override in `configuration.yaml`** before debugging
  the editor. Remove it (back up, config check, `homeassistant.reload_core_config`) so HA's storage owns the zone.
  Why: an old YAML line forced a 210 m radius; every save from the tablet's editor snapped back, and arrivals used
  210.
- Editors that save or delete zones keep the previous object first (see "Apps that edit HA objects" in
  `patterns.md`).

## Trips from phone GPS

- **Thresholds that matched real errands on the first run across four phones**: a stop is 5+ minutes within 150 m
  of one spot; a trip is the movement between two stops, at least 0.3 mi; classify drive, walk or flight by speed.
- Keep trips in HA's own file for 14 days (the recorder keeps about 10), and backfill once from what the recorder
  still holds. Late points arrive as backlog events (see `mobile-app.md`).
- **When merging non-home states into one away period, collect every zone seen**, not the first state. Request
  history with attributes when stop coordinates matter; the minimal history query drops them. Why: the merge kept
  "Away" from the drive out and lost the place visited.
