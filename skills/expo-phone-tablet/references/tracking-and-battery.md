# Tracking and battery

Family location only works if everyone keeps the app installed, and people uninstall a tracker that eats their
battery or shows a location arrow all day. So battery is a feature with a budget, measured like any other. This page
is the budget: what costs power, where to spend it, which savings backfired, and how to measure.

The mechanisms themselves (paces, fences, the backlog) are in `location.md`; Apple's and Android's rules are in
`ios.md` and `android.md`. Read this page before changing any of them.

## What costs battery, biggest first

1. **Sends.** Every upload wakes the cell radio, which then stays powered for seconds. Why it's first: one iPhone
   sent 1,561 points in 2.5 hours of driving and the app showed as 27% of the battery in Settings. The GPS had been
   running just as long on other days without that cost.
2. **Best-accuracy GPS left on after the trip ends.** Why: iOS never delivers a fix on a timer, so a parked phone
   produced no fixes, never noticed it had stopped, and stayed in the driving pace indefinitely.
3. **Two trackers for one person.** The native trip sender and the JS task both ran GPS and both sent; so did a
   person's spare phone. Why: "the battery showed it", and the spare's low battery warned the whole house.
4. **Requests from viewers.** Opening a map or a person's card asks phones for precise fixes by silent push. Why:
   a map screen kept mounted off screen would have kept asking every family phone for fixes all day.
5. **Staying awake to retry.** While a point is waiting to go out, iOS needs a running feed or it suspends the app.
   Bound it: retry every 5 s, give up after 15 minutes, park the point in the backlog.
6. **Debug traffic.** Why: one debug event per routine trip point added 409 events in a day.

## Where to spend it

Spend precision only where someone uses it. Everything else runs at the cheapest pace that still notices a departure.

| Situation | Spend | Why it's worth it |
| --- | --- | --- |
| Still (most of the day) | Cheapest feed, near-duplicates skipped, one wake fence | Has to notice leaving, nothing else |
| Moving, nobody watching, far from places | At most one send a minute | The trail only has to be good enough for trips |
| Moving within 2 km of a saved place | Dense fixes, edge crossings sent at once | Arrivals drive door unlocks and alerts; they must be exact |
| Someone has this person's card open | Precise for 3 minutes, renewed every 60 s while open | A viewer is looking right now |
| Someone follows them live on the map | About one send a second, renewed every 45 s | Same, and it rests after 1 minute sitting still |
| Battery under 20% and not charging | Every pace one step coarser | The phone matters more than the trail |

Rules that keep the table honest:

- **Thin the sends, not the fixes.** Take fixes as the OS delivers them and decide in code which ones go out. On iOS
  this is the only legal lever (see "Savings that backfired").
- **Every expensive mode expires by itself.** Watch and live are leases the viewer renews; if the viewer's app dies,
  the phone drops back within minutes. Never a mode that stays on until someone turns it off.
- **Viewer requests are gated on the screen being visible,** not mounted, and capped (a locate at most once a minute
  per phone, every 3 minutes while a map stays open).
- **A stop holds until a real departure, anywhere.** Indoor GPS drift looks like walking. Settled phones leave the
  still pace only on the phone's own driving speed, a place edge, or ~150 m from where they stopped (`location.md`,
  Stop detection). Why: a phone at a spot that wasn't a saved place spent half of every hour "walking", about 8× the
  sends of a parked phone.
- **Detect a stop by silence.** No fix for 2 minutes driving, 90 s walking or 5 minutes at the cheap pace: take one
  fix, drop to the still pace, center the wake fence there.
- **One tracker per person.** The person picks which phone shares; the other stops GPS and fences but still gets
  alerts. When a native sender is in a trip, JS skips its own unwatched sends.
- **Dense near places is what pays for sparse elsewhere.** It cut a day's sends from about 1,500 to a few hundred
  without late arrivals.

## Savings that backfired

Each of these looked like a battery win and broke tracking. Don't retry them.

| "Saving" | What happened |
| --- | --- |
| A distance filter on iOS (20-200 m) | Since iOS 16.4 the app may be suspended unless every feed has no distance filter and 100 m accuracy or better. It slept a minute into every drive; late stop checks went from 0 a day to 13 of 16. |
| Accuracy coarser than 100 m on iOS while resting | Same rule, same suspension. Rest at 100 m with one precise fix a minute instead. |
| `pausesUpdatesAutomatically` | It never resumes by itself. A paused phone noticed leaving 9 minutes and 7 km late. |
| Turning the feed off while parked | Nothing woke the app; departures were missed until a push reached the phone 600 m out. The cheap parked feed stays on, and a parked iPhone shows the location arrow. |
| Relying on batching (`deferredUpdatesInterval`) alone | It's only checked when the next fix arrives, so the last batch before parking sat on the phone. Ask for the newest fix about 20 s after each batch. |
| Dropping events inside a geofence burst | A real departure arrived 6 s into a burst and was dropped; iOS never reports leaving that circle twice. |
| Sending rough fixes to avoid waiting for a good one | An 800 m cell fix put someone 2 km away and the family got "left home". Drop anything over 200 m. |
| Holding a background session all the time | The blue arrow showed on every phone, and a family member uninstalled the app over it. |

The pattern: on iOS, anything that makes the location feed quieter can get the app suspended. Save battery in what
you **send** and how long precise modes last, never by starving the feed.

## Measure it

Don't claim a saving you haven't measured. Battery can't be measured in a simulator or by replaying a route.

1. **Count a day of updates per phone** from HA's history. Ask for every change: the default call skips
   attribute-only changes, and `minimal_response` returns almost nothing for a tracker (3 rows against 1,362 for the
   same phone and day).

   ```bash
   START=$(date -u -v-1d +%Y-%m-%dT%H:%M:%SZ)   # macOS; on Linux: date -u -d '1 day ago' +%Y-%m-%dT%H:%M:%SZ
   curl -s -H "Authorization: Bearer $HA_TOKEN" \
     "$HA_URL/api/history/period/$START?filter_entity_id=device_tracker.<phone>&significant_changes_only=false" |
     jq '.[0] as $r | {updates: ($r | length),
         moved: ([range(1; $r | length) | select($r[.].attributes.latitude != $r[. - 1].attributes.latitude
                 or $r[.].attributes.longitude != $r[. - 1].attributes.longitude)] | length)}'
   ```

   `updates` is every time the tracker changed; `moved` is how many carried a new position. A large gap between the
   two is worth explaining before anything else: find what is updating the tracker without moving it.
   Better, publish an hourly activity sensor from each phone (sends, fixes, wake-ups, fences, and minutes spent in
   each pace). A phone that sits in one place but shows walking or driving minutes, or thousands of fixes an hour,
   has its stop detection broken. A parked phone here runs about 4 sends and 300-450 fixes an hour.
2. **Read the phone's own number.** iOS: Settings > Battery, the app's share and its background time. Android:
   Settings > Battery > usage by app. Compare the same kind of day (a commute against a commute).
3. **Change one thing, then wait a day.** Record updates per phone, the battery share, and whether any arrival or
   departure was late (the `quiet`, `fence` and `moved` debug events, see `location.md`).
4. **Make sure nobody is watching during an unwatched test.** Opening a person's card switches their phone to a
   precise pace. Why: a late-arrival fix "passed" on a drive where someone opened that person's card a minute out.
5. **Test logic with replayed routes, battery with real days.** GPX replay (a plugged-in iPhone or the simulator)
   checks trip start, stop and fences without driving; pause door and garage automations first. It says nothing about
   power: the phone is plugged in and the radios behave differently.

A pacing change is done when updates per day went down, the battery share went down, and no arrival got later.

## Show battery honestly

- Phones report battery level only with a location, and iPhones in 5% steps, so a phone at home can cross a threshold
  between readings. Why: levels jumped from 80% to 20% with nothing in between.
- Publish the low-battery threshold from HA and color by that same value in every app. Why: apps showed red at 20%
  while the alert fired under 10%, so the owner saw red and nobody was told.
- Report charging as its own phone sensor, only on change or every 30 minutes, and with each location send. Neither
  OS wakes the app on plug-in. Show a bolt on the battery while charging.
- Decide in HA whether a plugged-in phone still counts as "low".
- A tracker that has gone quiet is a finding, not a blank. Report location permission (Always or While Using, Precise
  on or off) to HA so a downgrade can be dated. Why: a phone stopped reporting twice in 18 hours with no way to tell why.

## Not tested here

Say so when a user asks; don't present these as known.

- **iOS Low Power Mode.** Known only that silent pushes may be held back. Its effect on the feeds wasn't measured.
- **Android manufacturer battery managers** (app sleeping, "restricted" battery use). The app doesn't ask for an
  exemption from battery optimization. If an Android phone stops reporting while parked, check its per-app battery
  setting first, and research that phone's maker before changing code.
- **A week-long battery comparison** against a commercial locator on the same phone.

## Battery on the other surfaces

| Surface | Rule | Where |
| --- | --- | --- |
| Wall tablet | Panel behavior (keep-awake, idle screen, camera) only while docked and charging; phones are never kept awake; going idle closes every camera stream | `tablet-kiosk.md` |
| Mac app | A 3D view never idles by itself (about half a core when still): swap in a snapshot after a moment of stillness | `apple-swift-shared`: `3d-floor-plan.md` |
| Watch and widgets | Refreshes come from a budget the OS rations; don't spend it on values that rarely change | `watch-widgets`: `data-and-login.md` |
| Car | Wake on events, never on a timer; a "refresh everything" button must not wake the car | `tesla`: `ha-package.md` |
| Battery sensors and locks | A dead battery shows as "offline", not "low": alert on unavailable for a day too | `ha-backend`: `devices-and-integrations.md` |
