# mobile_app: the phone's channel into HA

A custom phone app doesn't need the Companion app. It registers itself with HA's `mobile_app` integration and
gets the same things: a device, a `device_tracker` added to the signed-in user's person, sensors on that device,
and a webhook that works from the lock screen. The phone-side code (background tasks, permissions, native
senders) belongs to the `expo-phone-tablet` skill; this is the HA contract.

## Register

```http
POST /api/mobile_app/registrations
Authorization: Bearer <the user's access token>

{"app_id": "com.example.home", "app_name": "Home", "app_version": "1.0.0",
 "device_id": "<random uuid, kept on the phone>", "device_name": "Home Alex's iPhone",
 "manufacturer": "Apple", "model": "iPhone", "os_name": "iOS", "os_version": "26.1",
 "supports_encryption": false}
```

- The answer's `webhook_id` is the phone's key from now on. Save `{hassUrl, deviceId, webhookId}` in secure storage
  readable after first unlock. Why: the background location task runs while the phone is locked and couldn't read
  a key saved with the default accessibility.
- Register once per HA, not per address. Local and Nabu Casa addresses reach the same HA; reuse the saved one.
- Put the owner's first name in `device_name`. HA names the tracker after it, and that is how the backend finds
  "whose phone is this" when the tracker isn't on the owner's person.
- Clear the registration on sign-out, so the next user registers their own tracker.

## Send

Everything after registration is `POST /api/webhook/<webhook_id>` with a JSON body and **no auth header**.

```json
{"type": "update_location",
 "data": {"gps": [12.3456, 65.4321], "gps_accuracy": 12, "battery": 80, "speed": 3, "altitude": 40, "course": 90}}
```

- Add `"location_name": "home"` only when the phone is sure (for example on the home Wi-Fi). Otherwise leave it
  out and let HA place the point in zones.
- `battery` here is the tracker's `battery_level`. iPhones report it only with a location, in 5% steps, so a
  phone sitting at home can cross a threshold between readings. Set low-battery alerts with that in mind.

Sensors only the phone knows (here, charging):

```json
{"type": "register_sensor",
 "data": {"type": "binary_sensor", "unique_id": "charging", "name": "Charging",
          "device_class": "battery_charging", "state": true,
          "icon": "mdi:battery-charging", "attributes": {"battery_state": "charging"}}}

{"type": "update_sensor_states",
 "data": [{"type": "binary_sensor", "unique_id": "charging", "state": false,
           "icon": "mdi:power-plug-off-outline", "attributes": {"battery_state": "unplugged"}}]}
```

- Registering again only updates it, so register on the first send after each app start (the sensor may be new,
  or deleted in HA) and update after that.
- Neither iOS nor Android wakes an app when it's plugged in. Piggyback the state on location sends and app opens,
  only when it changed or every 30 minutes. Note in HA that it can lag on a phone sitting still.
- HA then publishes the house-wide fact: a template sensor walks `device_tracker.phone_*`, finds each one's
  device with `device_id()`, picks `binary_sensor.*_charging` from `device_entities()`, and lists the trackers
  that are plugged in. Matching through the device survives a renamed phone.

Things only the phone sees, as events:

```json
{"type": "fire_event", "data": {"event_type": "home_zone", "event_data": {"zone": "zone.school", "event": "enter"}}}
```

Automations trigger on the event. Use it for phone-computed geofences, car Bluetooth connections, debug events
(`app_location_debug` with `what`/`why`), and backlogs.

## 410 Gone

**A 410 from the webhook means the registration was deleted in HA** (the device was removed). Forget the saved
registration and register again on the next run. Treat 410 as "done" for the current send, not as a failure to
retry. Why: the webhook id is gone for good, so no retry can succeed; re-registering is the only way back, and it
creates a new tracker the person picks up automatically.

## Where to send: home first, then Nabu Casa

- **Send to the home address first even when the phone signed in over Nabu Casa.** Why: phones that had saved the
  Nabu Casa address sent only there; when Nabu Casa cut off Remote UI for older HA versions (2026-12-10), two
  phones sitting at home went silent for hours.
- **For location, race both at once** (home with a ~5 s timeout, Nabu Casa with ~30 s), first success wins. Why:
  in the driveway the phone is on the edge of the house Wi-Fi (passes nothing) and a weak cell signal; trying home
  first wasted the short window and an arrival point never got out. A point that lands twice is harmless.
- For other calls, try home (3 s) then Nabu Casa (15 s) in order.

## Backlog of missed points

Keep points that never reached HA on the phone (thin them to one per 15 s or 300 m, cap ~2000, keep 36 h) and
after the next successful send fire them as events of at most 150 points:
`{"event_type": "location_backlog", "event_data": {"device": "<device_id>", "points": [[t, lat, lon, acc, spd], ...]}}`.
The backend's trips script reads these events from the recorder, maps `device` to the tracker through the device
registry (`identifiers` `["mobile_app", <device_id>]`), de-duplicates, and re-derives saved trips that the late
points change.

## One person, two phones

Publish which phone counts: `input_text.phone_<person>` = `"<tracker>|<mobile_app device id>"`, set by a script
the app calls. The inactive phone stops sending GPS but still gets alerts; an automation mirrors only the active
phone's tracker into the person's presence tracker; the low-battery sensor ignores the spare. Why: a rule that
counted both phones let the spare decide its owner's presence, and the spare's low battery warned the whole house.

## Debugging a silent phone

Check, in order: the tracker's `last_updated`, the phone's debug events in the recorder, whether the saved address
was Nabu Casa only, then the webhook's HTTP results on the phone. Don't explain it before you've read those.
