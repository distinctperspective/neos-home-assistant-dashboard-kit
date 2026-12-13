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
- The lock state's `changed_by` is the lock's own label and goes stale. Use the logbook context instead: an HA
  command has a `context.user_id` and a `lock.unlock` service call; a change at the lock has none.
- Have every front end call a small `script.report_action` about 2 s after a lock/unlock with the device it came
  from ("phone", "Mac app", "home screen widget"), which writes one logbook line. Why: without it, an unlock from
  one of several signed-in devices couldn't be traced to a device.
- To get user slots at all, run a bridge that listens to the Matter server for the lock's events and posts them to
  a `local_only` webhook trigger (see `patterns.md`). A `USERS` map in the package turns slot numbers into people.

## Presence sensors (Aqara FP2, FP300, FP400)

- **An FP2 stopped detecting people sitting still after a multi-day power outage**: couch zones showed a few
  minutes "on" while people sat there all afternoon, and "lights off on no movement" turned lights off within a
  minute of someone turning them on. Turn the motion-lights switch off while a sensor is suspect, and give any
  lights-off automation a grace period after a light is turned on.
- **FP300** (Zigbee2MQTT): in "both" detection mode it waits for its PIR, which reaches only about 6 ft. Set the
  mode to `mmwave` (about 20 ft). PIR re-trigger interval 5 s.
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

1. A camera face match is strong: 2 or more frames at a match score of 0.60 or better (alerts use lower bars,
   about 0.45 at the doorbell and 0.55 at the driveway).
2. That person's `input_boolean.auto_unlock_<person>` is on. Off by default; only an admin can turn it on.
3. Their phone has them home.

Relock after 2 minutes. **Never weaken it to face-only** or to a looser phone rule without the owner asking. Why:
the face score alone has named the wrong family member in the driveway (0.50).

When auto-unlock "didn't work", check the arrival point first: more than once the cause was the phone's arrival
location never reaching HA (iOS held the app asleep), which is a phone-side fix (see `mobile-app.md`), not a reason
to loosen the rule.

## Arrive/leave as its own fact

Publish `sensor.home_changes` (trigger-based) with `people: {"person.x": {"at": ..., "home": true|false}}`, counting
only real home ↔ not-home changes. Why: apps that used `person.last_changed` showed "left home" when someone left
work, and a restart looked like everyone arriving.
