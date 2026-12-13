---
name: expo-phone-tablet
description: This skill should be used when building or changing an Expo / React Native (Expo Router) app that is a custom Home Assistant front end on iPhone, Android phones and an Android wall tablet. It covers EAS Update and the fingerprint runtime, signing in to HA (home address first, Nabu Casa fallback), mobile_app registration and webhooks, background location as a Life360 replacement, Expo push through an HA script, Android release builds and wireless adb, the always-on tablet (idle screen, keep-awake, a Three.js floor plan in a WebView), shared design rules, and gestures, loading and confirm-with-progress actions. Use it when the user says "publish the phone update", "the update didn't show up", "family location", "geofence", "background GPS", "battery drain", "the app uses too much battery", "tracking", "push alert", "install the APK", "adb", "tablet idle screen", "fingerprint changed", "the simulator didn't pick up changes" or "the swipe doesn't work".
---

# Expo phone and tablet app for Home Assistant

One Expo app, three kinds of device: iPhones, Android phones, and an Android tablet on a dock that acts as a wall
panel. There's no backend of its own. Home Assistant is the backend.

Read the matching reference before you change that area:

| Working on | Read |
| --- | --- |
| Publishing JS, runtimes, "the update didn't arrive" | `references/ota.md` |
| A display-only demo mode for shareable screenshots, and the ways it leaked or broke things | `references/demo-mode.md` |
| Sign-in, the websocket store, mobile_app, webhooks, phone sensors | `references/ha-connection.md` |
| Background location, geofences, trips, the backlog | `references/location.md` |
| The battery budget for tracking: what costs power, savings that backfired, how to measure | `references/tracking-and-battery.md` |
| iOS builds, Apple's background rules, the native sender | `references/ios.md` |
| Android builds, adb, APK installs, foreground service | `references/android.md` |
| The docked tablet, idle screen, 3D plan WebView | `references/tablet-kiosk.md` |
| Push alerts, silent pushes, who gets what | `references/push.md` |
| Colors, percentages, headers, layout, mockups, maps | `references/design.md` |
| Gestures, transitions, loading, confirm-and-progress actions | `references/ui-behavior.md` |
| Metro, debug vs release builds, tests, formatting, disk space | `references/dev-loop.md` |

Scripts (run as-is, they only read or connect):

- `scripts/fingerprints.sh` prints the iOS and Android fingerprints of the current source next to the runtimes your
  installed apps run.
- `scripts/adb-wireless.sh <phone-ip>` finds the phone's current wireless-debugging port and runs `adb connect`.

> **Mockups first.** Before building or restyling any screen here, make a mockup in Google Stitch or as a Claude Code
> artifact and get the owner's yes (`design-language` skill, `references/mockups-first.md`).

## Where logic lives

HA decides, the apps show and control. The phone, the tablet, a Mac app, a watch and widgets all read the same HA.
Anything worked out inside one app has to be rewritten for every front end, drifts, and needs an app update to change.

- Rules, schedules, thresholds, "who's home", "what happens next" and every automation run in HA as automations,
  helpers or template sensors. If two front ends need the same computed value, HA publishes it as an entity.
  Why: room schedules copied into app code went stale the first time someone changed them in HA.
- The app reads states and attributes, formats them (labels, colors, layout) and calls HA actions.
- Only the device itself may decide: background GPS, geofence wake-ups, Face ID and slide-to-confirm, haptics,
  battery and charging, widget timelines. Put a comment where the code lives saying why it's on the device.
- Place alerts are judged in HA, not on the phone. Why: phones judged arrivals for a while and each OS had its own
  bugs (iOS fires exit bursts on re-registration, Android fires exit for every circle at install), which sent false
  "left home" alerts. One HA automation on the person's state fixed it for every phone at once.
- Ask first for each new feature: is this a fact about the house (HA) or a way of showing it (app)?

HA-side YAML and Jinja belong in the repo too (mirror `/config` under `homeassistant/`). See the `ha-backend` skill
for packages, reloads and automation ids.

## Expo rules

**Install the official Expo plugin first** (`/plugin install expo@claude-plugins-official`). The iPhone and Android
apps here are written with Expo, and that plugin is Expo's own, kept current with each SDK. The two work together:

| Question | Where the answer is |
| --- | --- |
| How does this Expo or EAS feature work today? (EAS Update, EAS Build and stores, Expo Router, dev clients, native modules, an SDK upgrade) | The Expo plugin's skills. Start with its `expo-overview`, which routes to the rest. |
| How should a Home Assistant front end use it, and what went wrong when this one did? | This skill and its references. |

When the two disagree about an Expo API or command, the Expo plugin and Expo's current docs win: they follow the
SDK, and this kit records one project at one point in time. When the plugin isn't installed, say so and ask for it
before writing Expo code. Why: Expo changes with every SDK, and code written from memory compiled but did the wrong
thing more than once.

Expo ships breaking changes every SDK. Don't trust remembered APIs.

1. Read the `expo` major version in `package.json`, then read `https://docs.expo.dev/versions/v<major>.0.0/` for the
   module you touch. For anything else start at `https://docs.expo.dev/llms.txt`. Why: expo-location's options,
   expo-notifications' handler shape and expo-router's APIs all changed between SDKs, and code written from memory
   compiled but did the wrong thing.
2. Add packages with `npx expo install <pkg>` (or `bunx` if `bun.lock` exists), never plain npm/yarn add. Why: it picks
   the version that matches the SDK; a newer one built but crashed at launch.
3. Run `npx expo lint` and `npx tsc --noEmit` before calling anything done. They don't prove the app bundles: after
   gesture, Reanimated worklet or animation code, also load it or run `npx expo export --platform <p>`. Why: a swipe
   change passed both, then failed the worklet compiler and the app stopped running (`references/dev-loop.md`).
4. Never hand-edit `ios/` or `android/`. They're generated (Continuous Native Generation) and `expo prebuild` wipes
   them. Configure native behavior in `app.json` and config plugins; local native code goes in `modules/<name>` as an
   Expo module. Why: a hand edit to `android/` vanished on the next prebuild, along with `local.properties`.
5. Routes live in `src/app/` (every file is a screen, `_layout.tsx` is a navigator). Keep components, hooks and HA
   code outside it, or Expo Router turns them into routes.
6. Expo Go can't run this app (background location, custom native modules). Use a development or release build.
   Iterate on a Debug build with Metro in watch mode (never `CI=1`); a Release build ignores Metro. Why: "the
   simulator didn't pick up changes" cost 3-minute rebuilds per nudge.

## OTA updates: the short version

Details and the multi-runtime procedure are in `references/ota.md`.

- JS changes ship with EAS Update to the production channel:
  `npx eas-cli@latest update --channel production --environment production --message "..."`.
  When phone work passes lint and typecheck and the fingerprint still matches, publish without asking. Why: the
  owner said yes to publishing every single time; asking was friction, not caution.
- `runtimeVersion` uses the fingerprint policy. An update only reaches installs whose native fingerprint matches.
  Check before every publish (`scripts/fingerprints.sh`). If it changed, stop: native rebuilds are needed, and that
  is the owner's call.
- The **root** `.gitignore` is part of the fingerprint. Editing it gives every update a new runtime that no installed
  app accepts. Put new ignore rules in a folder-level `.gitignore`.
- Adding a package to `package.json` can change the fingerprint even when it is already linked through another
  package. Why: declaring `expo-asset` (already inside `expo`) added its config plugin and changed the runtime; import
  it without declaring it.
- Updates download in the background and apply at the next full app start. A phone can run old JS for hours or days.
  Before saying a feature is broken, check which update that phone started on (the app should report it, see
  `references/ota.md`). Why: a new "phone is charging" report "didn't work", and the only problem was that no phone
  had restarted since the publish.
- Before telling anyone how to get an update, check how this app applies one and give exactly those steps. Why: people
  were told "close and reopen twice" for days while the app only applied updates from its own Restart prompt.
- Test the empty case of every combined element before publishing. Why: a "garages open" pill crashed every phone at
  launch once no garage was open, and a crashing update takes two launches to recover.

## Talking to Home Assistant: the short version

Details in `references/ha-connection.md`.

- Try the home address first, Nabu Casa second, even when the saved sign-in address is Nabu Casa. Why: a phone signed
  in away from home saved the Nabu Casa address, never tried home, and every camera clip took minutes through the
  relay instead of about a second locally.
- One websocket connection (`home-assistant-js-websocket`) feeds one store. A selector that returns a new object or
  array each time needs `useShallow` or a string key. Why: `useHA(s => personLocation(...))` re-rendered forever and
  crashed the app on iOS.
- Each phone registers with HA's `mobile_app` integration and gets a webhook. Location and sensors go through it.
  Send to the home and remote addresses at once; the first OK wins. A `410` means the registration was deleted in
  HA: forget it and register again.

## Background location: the short version

Details in `references/location.md` and `references/ios.md`.

- iOS: every location feed must have **no distance filter and accuracy of 100 m or better**, or iOS 16.4+ suspends
  the app in the background (unless the blue location indicator is on). Why: one build broke this and slept a minute
  into every drive, waking only on the ~5-minute significant-change.
- Pace by motion (still / walking / driving), by whether someone is watching, and by distance to a place. Detect a
  stop by silence, not by a timer: iOS only hands over fixes after movement.
- Geofences: iOS allows 20 circles per app. Budget them (places + one wake fence + any native circle).
- Never send a fix rougher than 200 m, even a forced one. Why: an 800 m cell fix at night put someone 2 km away and
  everyone got "left home".
- Keep points that never got through and upload them later as an HA event with their own timestamps.
- Charging: neither OS wakes an app on plug-in. Report it with location sends and while the app is open, only when it
  changes or every 30 minutes.

## Android, tablet, push: the short version

- After `expo prebuild`, rewrite `android/local.properties`, install from the Gradle output folder, and check the new
  bundle is inside the APK before you say "installed" (`references/android.md`).
- Wireless adb's port changes every time debugging restarts; find it again rather than reusing the old one.
- The tablet keeps itself awake only while docked and in front, restarts into updates only when idle, and loads its
  3D plan from a single inlined HTML file (`references/tablet-kiosk.md`).
- Push goes through Expo's service, sent by one HA script that reads per-person token helpers. HA works out who gets
  each alert; the app only registers its token (`references/push.md`).

## Workflow for a change

1. Decide HA or app (above). If HA, build the entity first and read it from the app.
2. Read the Expo docs for the SDK in `package.json` for any Expo API you touch.
3. Make the change. Comment the *why* in the code, with the date and the failure that taught it.
4. `npx expo lint` and `npx tsc --noEmit`.
5. Load any new native module lazily (`require` inside try/catch where it's used, see `references/ota.md`).
   If you added a package, a config plugin, a native module or touched `app.json` or the root `.gitignore`, run
   `scripts/fingerprints.sh`. A changed fingerprint means native builds for every platform affected; ask first.
6. Otherwise publish the EAS update and say which devices still need a restart to see it.
7. For anything about location, read back HA's debug events from a real drive before claiming it works. Never state a
   guessed cause as fact; check logs and events first.

## Design rules that apply everywhere

Full list in `references/design.md`. The ones people trip on:

- Percentages are whole numbers rounded up (`Math.ceil`). Never `0.05%`.
- Screen headers sit at the left, beside the back arrow. Never centered.
- No borders, outlines or backdrop discs unless asked. Separate with fill, spacing and type.
- Lock, unlock, garage, car and routines go through one shared slide-to-confirm card that shows progress until HA
  reports the result, failing only after a per-device timeout (lock 15 s, garage 30 s, car 45 s). Why: a 5 s timeout
  said "didn't respond" just before every garage door moved (`references/ui-behavior.md`).
- Turn off iOS swipe-back (`gestureEnabled: false`) on any screen with a horizontal control (sliders, slide-to-dim
  rows, panning maps, swipeable charts). Why: each of those screens got swiped away mid-drag.
- Check every new row of chips or labels at about 360 pt wide (budget Android). Why: labels were cut off on a family
  phone while the emulator and the owner's phone were wider.
- Shared colors and formatters live in one module used by every screen (and mirrored by other front ends).
