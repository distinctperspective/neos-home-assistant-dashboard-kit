---
name: verify-on-device
description: This skill should be used before saying a change to a Home Assistant front end works — on an iPhone, Android phone or tablet, Mac, Apple TV, or Home Assistant itself. It covers how to check each surface for real (screenshots, recordings, simulated remote presses, device logs, which app update is running, HA states and history), how to test safely around real devices and the people using them, and how to report what was and wasn't verified.
---

# Verify on the device before saying it works

A change isn't done because it compiled. Each rule here exists because something "worked" in the code and didn't on
the screen.

## The rules

1. **Look at it.** Screenshot or record the surface after the change and read the image. Crop to the part you changed
   first; a scaled-down 4K frame hides small text. This includes mockups and design canvases: render and look after
   every publish. Why: replies kept saying "I haven't seen it rendered" while the owner found controls knocked over
   the drawing, a clipped roof and labels missing their targets.
2. **Check the whole frame before concluding something is missing.** A crop once made a row look scrolled out of view
   when it was just below the crop.
3. **Confirm the input landed.** Simulated presses get dropped silently (window not frontmost). If the highlight
   didn't move, the test tested nothing; say so and retry.
4. **Know which build you're looking at.** OTA updates apply on the next app restart. Before saying a feature is
   broken on a phone, check which update it started on (log it to HA at startup; see the `expo-phone-tablet` skill's
   `references/ota.md`). When the owner sends a screenshot of a problem, compare it with the last install or publish
   time before re-fixing. Rebuild the simulator app after any native change. Why: a charging report "didn't work" only
   because no phone had restarted since it shipped, and the owner reported already-fixed bugs several times from
   screenshots of the previous build.
5. **Test the path people actually use.** Trace how the owner reaches the feature (menu, screen, panel) and confirm
   the code you edited is on that path, not in an older view with a similar name. Why: a lock button was reported "on
   the desktop", but the edit was in an old room panel nobody opened.
6. **Find the cause in data, not a guess.** Read HA states, history, logs or the app's debug events before explaining
   a failure. If a bug happens only on a phone whose log you can't read, ship `system_log.write` lines at each suspect
   step, have the owner retry, and read HA's log; once the cause is known, log failures only. Why: the first fix for
   a phone-only audio bug aimed at the wrong component; HA's log showed iOS pausing the video.
7. **Never press real controls to test.** Locks, garages, alarms, routines: test the confirmation dialog in a
   simulator; on a real device stop at the dialog and cancel. Moving a real door only when the owner says so, and
   then by the procedure in `references/checklist.md`.
8. **Fake states safely, and put things back.** Before faking a state, check no automation listens to it; pause any
   that notifies people. After any test that touches a real device, read the state back from HA and re-send if it
   didn't stick. Why: a thermostat "set back to 75°" sat at 76° until a later screenshot showed it. Recipes (sample
   data for hidden sections, replayed GPS routes, test notifications) are in `references/checklist.md`.
9. **Test unwatched behavior unwatched.** Some paths change when someone looks: opening a person's card or the live
   map switches their phone to a precise, live pace; opening the app after an install makes it report. Prove a
   background fix with a real event while nobody has those screens open and the app stays closed, then read the
   device's debug events. Why: an arrival fix "passed" on a drive where someone opened that person's card a minute
   out, which bypassed the code under test.
10. **Don't drive a device someone is using.** Screenshot before each injected tap to confirm the screen is the one
    you left; if it changed, stop and say so. Open screens by deep link, not by tapping through menus. Before
    relaunching or clicking a desktop app, check how long the computer has been idle (`ioreg -c IOHIDSystem`,
    HIDIdleTime); if the owner was active in the last few minutes, install without relaunching and ask them to look.
    Stop driving a shared simulator when the owner starts using it. Why: test taps landed on screens the owner had
    switched to, one opening the doorbell on its unlock slider, and relaunches for screenshots restarted the Mac app
    under the owner's hands.
11. **Ask before touching other systems.** Network gear, camera settings, home-server apps and VMs belong to the
    owner; propose the change and wait.
12. **Watch live tests quietly.** When monitoring a drive home or a walk-up, report only transitions: entered the
    zone, marked home, camera detection, door moved, check result. Pull only the time window asked about; restart the
    monitor when it times out. Why: a drive-home watch posted a message for every GPS point, dozens a minute.
13. **Report honestly.** "Installed on the TV; verified in the simulator; the swipe itself I couldn't test" beats
    "done". Say two surfaces match only after comparing screenshots.

## How, per surface

- **Apple TV / tvOS simulator:** see the `appletv-app` skill's `references/simulator-testing.md` (launch-argument test
  switches, AppleScript remote presses, recordVideo + contact sheets, telling a crash from a slow launch).
- **iOS simulator:** `xcrun simctl io <sim> screenshot`; drive taps with agent-device (it needs no visible Simulator
  window; synthetic clicks go nowhere once the window is hidden) or Expo's cloud simulators. The simulator has no
  motion sensor: test landscape with an in-app rotate control or the simulator's rotate command, and read the raw
  screenshot; never rotate the image yourself. Relaunch the app before judging a camera or auth bug: a day-old
  session holds expired camera tokens and gets 403s.
- **iPhone:** install the real build for anything involving background location, widgets or push. A release build
  prints nothing to the console; to see which OTA update it runs, show the update id in Settings, or copy the app's
  data container off the phone (`xcrun devicectl device copy from --domain-type appDataContainer ...`) and read the
  expo-updates SQLite database (status, launch and failure counts per update). Why: "iOS isn't getting the update"
  looked like a crash fallback; the database showed the phone current with 0 failures, and the test update had gone
  to Android only.
- **Android:** `adb exec-out screencap -p > shot.png`; wireless adb ports change when debugging restarts (scan, then
  `adb connect`); after installing, confirm the bundle you built is the one on the device.
- **Mac app:** build, install to /Applications, reopen (idle check first, rule 10), screenshot the window. Without
  Screen Recording permission, add a debug flag that makes the app write its rendered frame to a file when the view
  comes to rest; read the file, say what it doesn't cover (overlays drawn outside the 3D layer), and turn the flag off
  afterwards.
- **Home Assistant:** after a YAML change: config check, reload, then read the new entity's state and attributes over
  the API, and the history of anything time-based. A reload can briefly make entities `unavailable`; check again
  before blaming the change.

See `references/checklist.md` for a copyable per-change checklist, safe-faking recipes and common traps.
