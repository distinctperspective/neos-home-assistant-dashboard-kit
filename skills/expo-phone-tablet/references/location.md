# Background location (a Life360 replacement)

Every phone signed into the app sends its GPS to its own HA `mobile_app` tracker, in the background too. HA does the
rest: who's home, place arrive/leave alerts, trips. iOS-specific rules are in `ios.md`, Android ones in `android.md`.

Packages: `expo-location`, `expo-task-manager`, `expo-battery`. Define the tasks in a module imported from the app's
entry file (`index.ts`), so they exist when the OS wakes the app with no UI.

Permission: the sharing phone needs **Always + Precise**. Block the app with a "location required" screen until it has
it, and re-run the sharing setup when permission changes so nobody has to restart. Why: half-granted phones looked
like they were sharing and sent nothing in the background.

Report the permission to HA (Always or While Using, Precise on or off) whenever the app wakes or sends a location, so a
downgrade can be dated. iOS periodically asks whether to keep allowing background location, with a "Change to Only
While Using" button; one tap quietly stops background tracking until someone opens the app. Why: a phone stopped
reporting twice in 18 hours and was found on the "set location to Always" screen, and with no permission history the
cause could only be guessed.

## Paces

Pick location options from: motion (still / walking / driving), battery (low = under 20% and not charging), watched
(someone has this person's card open), live (someone follows them on the map), near (within 2 km of a place's edge).

| Situation | Accuracy | Feed (Android) | Sends |
| --- | --- | --- | --- |
| Still | Balanced | a fix every 3 min | near-duplicates (<50 m, <150 s) skipped |
| Moving, unwatched, away from places | High (Android driving: Balanced, 200 m / 60 s) | 50-200 m | at most 1 / 60 s |
| Moving near a place | Highest | 20 m, 5 s | edge crossings at once, else at most 1 / 5 s |
| Watched, driving | Highest | 30 m, batched 15 s | as they come |
| Watched, walking | High | 20 m, batched 30 s | as they come |
| Live (followed on the map) | Highest | every 1 s | ~1 / s; rests after 1 min sitting still |
| Low battery | one step coarser | sparser | sparser |

On iOS, distances in this table don't apply: no distance filter ever (see `ios.md`). Thin the sends in JS instead.

Why the "near places" row: unwatched drives were the biggest battery cost, yet arrivals must be exact. Dense points
only near places (or when watched) cut a day's sends from ~1,500 to a few hundred without late arrivals.

Why sends are throttled even when fixes aren't: one iPhone sent 1,561 points in 2.5 hours of driving and the app was
27% of the battery in Settings. Each send wakes the cell radio.

## Stop detection

- iOS never hands over a fix on a timer, only after movement. A parked car produces no fixes, so a stop is noticed by
  **silence**: no fix for 2 min driving, 90 s walking, 5 min at the cheap pace. Then take one GPS fix, drop to the
  still pace and center a wake fence there. Why: without it a parked phone stayed in driving mode (best accuracy, no
  pauses) indefinitely and drained the battery.
- While still, a fix more than `max(150 m, 1.5 × accuracy)` from the stop (and ≤200 m accuracy) means they left.
  Why: the speed from the stop's fix is ~0, so the motion model alone kept them "still" for a whole drive.
- After a long gap, reset the motion model before stepping it with the new fix.
- While still, snap a coarse check-in that fits inside the last good spot to that spot. Why: the pin wandered ~100 m
  around the house on Wi-Fi fixes.
- While still, treat any new fix within about 40 m of the held spot as drift, even one claiming 5 m accuracy. Replace
  the spot only when the new fix is at least twice as accurate or clearly elsewhere. Why: an on-demand fix taken
  indoors put one person 26 m from the rest of the family at the same house while claiming 5 m, and because they
  weren't moving the bad spot stayed on the map all evening.
- **Ask the motion chip before believing GPS speed.** iPhone: Core Motion through expo-location's
  `getMotionActivityAsync` (already compiled into expo-location 58, so it can ship as an over-the-air update; ask
  for Motion & Fitness on screen; time out after 1.5 s). Android: expo-location turns its activity updates off in the
  background, so register Play activity *transitions* to a manifest receiver in your own module, save the newest one,
  and read it from the location task (needs ACTIVITY_RECOGNITION, a runtime permission on Android 10+). When the chip
  is confident the phone is still, fixes that only look like walking or driving don't move it off the still pace;
  the phone's own driving speed, a place edge, or the chip saying moving still do. Ask only when GPS says moving and
  no drive is under way. Count the chip's answers in the hourly activity sensor to see it working.
- **Once stopped, stay stopped until they really leave, anywhere.** Indoor fixes wander 20-60 m in a few seconds,
  which works out to walking or even driving speed when iOS gives no speed of its own. So while settled (the last
  point sent was slow and nobody is watching), ignore speed worked out from two fixes. Leave the still pace only on a
  speed the phone itself reports at driving pace, a place edge crossed, or a fix past the leave distance above from
  the spot where they stopped (keep that spot; don't drag it along with each fix). Skip sends inside that distance
  too, apart from the routine check-in. Why: this was first done only inside saved places (one person on their feet
  through a work shift: 80-150 sends an hour). Then another person sat 3 hours somewhere that wasn't a saved place. The phone counted 26-35 minutes an hour as walking, took about 2,000 GPS fixes and sent about 30
  times an hour, against about 4 sends parked, and went from 85% to 30%. Two other family phones showed the same pattern that
  same hour.

## Geofences

- iOS allows **20 monitored regions per app**. Budget: places (17 here) + one wake fence around where they stopped +
  any native circle (`ios.md`). Register places nearest first if there are more.
- Wake fence: 150 m around the stop. Smaller is sooner, but under ~150 m iOS (Wi-Fi/cell) gets unreliable.
- Re-center the wake fence only while still. Why: re-registering 19 regions every few hundred meters while driving was
  churn, and iOS answers each re-registration with a burst of exit/enter events.
- iOS fires a burst (one event per circle) on every re-registration, i.e. every app start. Take one position per
  burst (10 s window), but **never drop an exit from the wake fence**. Why: a real departure arrived 6 s into a burst,
  was dropped, and iOS never reports leaving that circle twice.
- An "exit" from a circle that is far away (more than radius + 2 km) is a re-registration artifact, not a crossing.
  Why: a downtown circle 60 km away flipped a parked phone into driving mode.
- Android fires exit for every circle you're outside of when they're registered. With no known prior state, treat the
  first event as the baseline, never an alert. Why: a fresh install sent "left <place>" for every place.
- On a fence event: start the moving feed **first**, then wait (≤15 s) for a fresh fix. iOS gives a woken app only
  seconds; waiting for the fix before starting let iOS freeze the app.
- The phone only sends a precise position at an edge. HA decides arrive/leave (one automation on the person's state:
  arrive needs accuracy ≤100 m, leave needs clearly outside radius + max(accuracy, 30 m), previous state held ≥2 min).
  See the `ha-backend` skill.
- Android geofence enter can come minutes late. Also check each tracked fix against the places, and send at once when
  a fix crosses an edge.

## Never send rough fixes

- Drop any fix with accuracy over 200 m, even a forced one. `force` only skips the duplicate check. Why: an 800 m
  cell fix at night put someone 2 km away and the whole family got "left home". (HA's own apps use the same 200 m.)
- Drop iOS's `-1` speed and course; send battery as 0-100.

## Delivery, retries and the backlog

- Weak signal near the house is normal. Keep the newest unsent point and retry every 5 s; give up after 15 minutes
  (the next fix will go anyway). One send in flight at a time; newer fixes wait and only the newest goes next.
- Don't replay old points as `update_location`: HA stamps a location with its arrival time, so they'd land at the
  wrong time. Put every point that won't go out (replaced or given up) in a **backlog**.
- Backlog: thinned to one point per 15 s (a jump over 300 m is kept anyway), max 2,000 points, 36 hours. Stored in
  SecureStore as base-36 deltas over numbered keys of 80 points. After the next successful send, upload it oldest first
  as `fire_event` `<app>_location_backlog {device, src: 'js'|'native', points: [[t, lat, lon, acc, spd], ...]}`, at
  most 150 points per event; a chunk leaves the queue only once HA took it. HA merges by device id and drops
  duplicates by time. Why: an outage on the remote address lost 24 minutes of one drive.
- iOS: while a point is waiting, keep the location feed continuous. Only a running feed keeps iOS from suspending the
  app, and a suspended app can't retry. Why: one arrival point sat unsent for 10 minutes until the app was opened, and
  the door's auto-unlock didn't happen because HA still had the person away.

## Watch, live and locate (silent pushes)

- Opening the Family map: HA sends every phone a silent "locate" push; each answers with one fresh fix. Again every
  3 minutes while the map is open, max once a minute per phone.
- "Open" means visible. A map screen kept mounted off screen (so it slides in ready) gates its locate requests on
  actually being shown. Why: left ungated, it would keep asking every family phone for fixes and drain their batteries.
- Opening one person's card: a silent "watch" push; that phone tracks precisely for 3 minutes, renewed every 60 s
  while the card is open. On the map, also watch everyone currently moving.
- Silent pushes are best-effort. iOS may hold them back (app swiped away, Low Power Mode, push budget). Unwatched
  drives must still produce a good trail on their own. If a watch gets no fix for 75 s, show "updates may be delayed:
  their phone isn't answering".
- Push details in `push.md`.

## Two phones, one person

Let the person choose which phone shares (HA helper `input_text.<app>_phone_<first>` = `<tracker>|<device id>`, set by
a script that also silent-pushes the change). The other phone stops GPS and geofences but still gets alerts. Decide
this before checking permission. Why: the quiet phone never got past the permission check, so its old tracking kept
running.

## Battery and charging

The full battery budget, the savings that backfired and how to measure are in `tracking-and-battery.md`. Read it
before changing any pace.

- Low battery (under 20%, not charging) lightens the precise paces.
- Report charging as a phone sensor (see `ha-connection.md`): with every location send and while the app is open,
  only on change or every 30 minutes. Neither OS wakes the app on plug-in.

## Diagnose from data

- Fire a debug event for start, start-error, quiet (stop detected), moved, fence, fence-nofix, watch, backlog. Read a
  drive back from the recorder before explaining what went wrong.
- Check the gap between a stop's `quiet` event and the actual stop. Late `quiet` events while driving mean iOS
  suspended the app (see the Apple rule in `ios.md`).
- Compare Settings > Battery on a driving day after any pacing change; don't claim savings unmeasured.
- If a commercial locator reports reliably on the same phone, the bug is ours. Stop blaming the phone's settings, the
  signal or the user, and compare which OS mechanisms that app relies on with the ones ours uses. Why: weak signal,
  permissions and swiped-away apps were blamed several times; the real causes were JS-only wake-ups, a dropped
  geofence exit and the feed turned off while parked.
- The iOS app switcher doesn't prove an app is running; it keeps snapshots of killed and suspended apps. Use the app's
  own start-up events in HA and what it remembered across the gap. Why: a tracking gap was explained one way after
  "the app was running, I checked", then the explanation flipped twice once the log was read.

## Reference numbers from open-source trackers

Useful when tuning: OwnTracks requires a zone change to persist 2 min; HA's Android app passive = Balanced, 60 s,
batched 200 s, min accuracy 200 m; HA's iOS one-shot accepts ≤100 m and ≤30 s old; Transistor background-geolocation
uses a 5 min stop timeout and 200 m minimum geofence; Life360's minimum place is 250 ft and places must not overlap.
Suggest a minimum place radius of 150 m in any place editor.

## Trips

Let HA derive trips from the trackers' recorder history (a script every few minutes, keeping ~14 days in its own store
because the recorder keeps ~10). Rules that worked: a stop is 5 min within 150 m (a silent gap counts as staying put);
a trip is ≥0.3 mi of path and ≥250 m start to end; walk/drive/fly from speeds. Merge backlog events and re-derive
trips after late points. Routes on demand only (HA attribute size limit is 16 KB). Travel badges in the apps: under
1 m/s or a fix older than 3 min = none, under 3 m/s walking, ≥70 m/s (or altitude >3,000 m and ≥40 m/s) flying, else
driving.

Naming trip ends that aren't saved places:

- Show the street address ("Near Main St"), not a guessed business. Show a business only from a reliable lookup, and
  offer to save the spot as a place to get a real name. Why: a nearest-business lookup named a fast-food stop after an
  unrelated shop, and the feature was pulled rather than show wrong names.
- Use one permission-free lookup on every platform. Android's built-in Geocoder needs location permission. Why: every
  trip name failed on the wall tablet, which has no location permission.
