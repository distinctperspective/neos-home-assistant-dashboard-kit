# Per-change checklist

Copy into your notes for each change and tick as you go.

```
[ ] Lint + typecheck (phone app, exit codes read) / both targets build (shared Swift) / config check passes (HA)
[ ] Change visible in a screenshot of the real UI (cropped to the change and the full frame)
[ ] Screenshot is of the new build, on the screen the owner actually opens
[ ] Interaction tested: input confirmed to have landed, result seen
[ ] Edge states: loading, empty, offline/stale data, error, long names, many items
[ ] Same feature on every surface, screenshots side by side: same colours, icons, words, order, states (only the
    layout may differ to fit the screen)
[ ] The device runs the new build (OTA restarted / installed / reloaded)
[ ] Data cross-checked in HA (state, attributes, history) where the UI shows HA data
[ ] Nothing real was pressed (locks, garages, routines) — dialogs only
[ ] Every faked state restored and read back; paused automations turned back on
[ ] Report says what was verified, where, and what wasn't
```

## Faking states safely

**A section that only shows when something is wrong** (blocked devices, alerts):

1. Find the automations that react to the sensor; pause any that notify people.
2. Set the sensor to sample data for a few seconds.
3. Take the screenshot.
4. Restore the sensor, read it back, and turn the automations on again.

Why: the new "new devices" section was hidden on every screen because nothing was waiting; this let the owner review
it without blocking anything or alerting the family. A faked doorbell ring was safe only because no automation
watched that sensor.

**What tapping a notification does:** send a test alert marked "(test)" to the admin only.

**Location logic** (trip start/stop, geofences, HA arrive/leave): replay GPX routes instead of driving, with
`xcrun simctl location` in the simulator or pymobiledevice3 on a plugged-in iPhone. First pause auto-unlock and garage
auto-open, or use a test person: a fake arrival opens real doors. Real trips stay the final check for OS throttling
and dead spots. Why: days spent waiting on real commutes to find bugs that a replayed route shows in minutes.

## Moving a real door (only when the owner says so)

1. Check the camera for a clear doorway before every move.
2. Record the app while reading each state HA reports.
3. Put the device back the way you found it and read the state back.
4. Report any other door you saw open but didn't touch.

Why: measuring a real garage showed about 30 s end to end, including a 15 s pre-close warning before HA even reports
"closing"; the guessed animation timing had been far off.

## Common traps, each from a real miss

- A test switch left a page in a state no user can reach; verify the real path too.
- A still image looked like live video; check the player is actually playing.
- An animation finished after the screenshot; wait or record.
- A list reordered between two presses; screenshot after every step.
- A change "didn't work" on a phone that hadn't restarted into the update.
- A screenshot from the owner showed bugs already fixed; it came from the previous build.
- The simulator "didn't show" changes because its build predated new native modules.
- "Phone and tablet use the same blue" was true of the color token, but the phone drew its icons in the default grey.
  Check where each screen uses the shared value, or compare screenshots.
- A landscape check "passed" on a screenshot rotated by hand while the app was still portrait.
- An edit landed in an older view with a similar name that nobody opens.
- Opening the app after installing a background-location fix made the phone report and look fixed; only an untouched
  real trip proved it.
- A reset "set back to 75°" didn't stick; read state back after every test.
- A monitor that reports every reading buries the moments that matter; report transitions only.
