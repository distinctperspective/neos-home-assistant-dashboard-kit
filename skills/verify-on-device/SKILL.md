---
name: verify-on-device
description: This skill should be used before saying a change to a Home Assistant front end works — on an iPhone, Android phone or tablet, Mac, Apple TV, or Home Assistant itself. It covers how to check each surface for real (screenshots, recordings, simulated remote presses, device logs, which app update is running, HA states and history) and how to report what was and wasn't verified.
---

# Verify on the device before saying it works

A change isn't done because it compiled. Each rule here exists because something "worked" in the code and didn't on
the screen.

## The rules

1. **Look at it.** Screenshot or record the surface after the change and read the image. Crop to the part you changed
   first; a scaled-down 4K frame hides small text.
2. **Check the whole frame before concluding something is missing.** A crop once made a row look scrolled out of view
   when it was just below the crop.
3. **Confirm the input landed.** Simulated presses get dropped silently (window not frontmost). If the highlight
   didn't move, the test tested nothing; say so and retry.
4. **Know which build the device is running.** OTA updates apply on the next app restart. Before saying a feature is
   broken on a phone, check which update it started on (log it to HA at startup). A charging report "didn't work"
   only because no phone had restarted since it shipped.
5. **Find the cause in data, not a guess.** Read HA states, history, logs or the app's debug events before explaining
   a failure. Never state a likely cause as fact; say what you checked and what you couldn't.
6. **Never press real controls to test.** Locks, garages, alarms, routines: test the confirmation dialog in a
   simulator; on a real device stop at the dialog and cancel.
7. **Ask before touching other systems.** Network gear, camera settings, home-server apps and VMs belong to the owner;
   propose the change and wait.
8. **Report honestly.** "Installed on the TV; verified in the simulator; the swipe itself I couldn't test" beats "done".

## How, per surface

- **Apple TV / tvOS simulator:** see the `appletv-app` skill's `references/simulator-testing.md` (launch-argument test
  switches, AppleScript remote presses, recordVideo + contact sheets, telling a crash from a slow launch).
- **iOS simulator / device:** `xcrun simctl io <sim> screenshot`, agent-device or Expo's cloud simulators for taps;
  install the real build on the phone for anything involving background location, widgets or push.
- **Android:** `adb exec-out screencap -p > shot.png`; wireless adb ports change when debugging restarts (scan, then
  `adb connect`); after installing, confirm the bundle you built is the one on the device.
- **Mac app:** build, install to /Applications, reopen, screenshot the window.
- **Home Assistant:** after a YAML change: config check, reload, then read the new entity's state and attributes over
  the API, and the history of anything time-based. A reload can briefly make entities `unavailable`; check again
  before blaming the change.

See `references/checklist.md` for a copyable per-change checklist.
