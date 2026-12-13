---
name: watch-widgets
description: This skill should be used when adding or changing iOS home-screen or lock-screen widgets, Control Center controls, App Intents / Siri Shortcuts, an Apple Watch app or watch complications for an Expo (React Native) Home Assistant app, where the native targets live in `targets/` and are added by the `@bacons/apple-targets` config plugin. It covers how the targets build, how widgets and the watch get Home Assistant data and the login (app group, ExtensionStorage, WatchConnectivity), widget timelines versus live data, guarded controls (two taps plus Face ID for locks, garages and car controls), and testing on the simulator with live data and then on the real iPhone.
---

# Apple Watch, widgets and App Intents for an Expo Home Assistant app

The phone app is Expo / React Native. Everything Apple-native beside it is a Swift target under `targets/`, generated
into `ios/` at prebuild by `@bacons/apple-targets`. Widgets, complications, intents and the watch app each talk to
Home Assistant themselves over REST, using a login the phone app hands them.

```
targets/
  widgets/              type: widget        Home + lock screen widgets, iOS 18 Control Center controls
    _shared/            linked into the APP as well (intents that open the app must exist there)
  intents/              type: app-intent    Shortcuts / Siri actions on the iPhone (sync to the watch)
  watch/                type: watch         the watch app (SwiftUI), its own Shortcuts, WatchConnectivity
  watch-widgets/        type: watch-widget  complications + watchOS Control Center controls
  notification-service/ type: notification-service  rich alerts (see the push alerts material, not here)
modules/watch-bridge/   a local Expo module: sends the login to the watch (updateApplicationContext)
src/ha/widgetBridge.ts  writes the login + a state snapshot into the app group, reloads widgets
```

Each target folder holds `expo-target.config.js`, `Info.plist` and its Swift. Never edit `ios/`; it is regenerated.
Details and config files: `references/targets-and-builds.md`.

> **Needs the official Expo plugin** (`/plugin install expo@claude-plugins-official`): these targets live inside the Expo
> app (`expo-phone-tablet` skill, "Expo rules").

> **Mockups first.** Before building or restyling any screen here, make a mockup in Google Stitch or as a Claude Code
> artifact and get the owner's yes (`design-language` skill, `references/mockups-first.md`).

## Rules

**Targets and builds**

- Put the same app group (`group.com.example.home`) in the app's `ios.entitlements` and in every target's
  `entitlements`. A target without it reads an empty `UserDefaults(suiteName:)` and shows sample data forever.
- Give the watch complications target a bundle id **under the watch app's** (`bundleIdentifier: '.watch.complications'`,
  relative). iOS refuses to install the watch app otherwise.
- Put the communication-notifications entitlement on the app only. Apple rejects it on the notification extension.
- An intent with `openAppWhenRun = true` (a Control Center button that opens the app) runs **in the app**, so the app
  must contain the same intent type with the same name and parameters. On iPhone put it in `targets/widgets/_shared/`
  (linked into both); on the watch keep a copy in the watch app. Without it the button does nothing at all.
- Give the iPhone intents extension and the watch app the same intent names, so a shortcut run on the watch uses the
  watch's own copy instead of waking the phone.
- Treat any change under `targets/` or to plugin settings in `app.json` as a native change: the runtime fingerprint
  changes (for Android too, since the target configs are part of it), so rebuild and install both platforms before
  publishing OTA updates, or installed apps stop accepting them.
- Build for the simulator with `-destination 'platform=iOS Simulator,id=<udid>'`, never `-sdk iphonesimulator`.
  Forcing the SDK applies it to every target and breaks the watch-widgets target, which needs the watchOS SDK.
- After a provisioning profile change, delete the build folder and build clean. An incremental build re-copied the new
  `embedded.mobileprovision` without re-signing, and the watch refused the app ("Cannot install at this time").

**Data and login** — full pattern in `references/data-and-login.md`

- The phone app writes the HA login into the app group (`ExtensionStorage` from `@bacons/apple-targets`): a long-lived
  token, or the OAuth access token, refresh token, expiry and client id. Widgets refresh the OAuth token themselves at
  `/auth/token`; HA refresh tokens don't rotate, so the app, widgets and watch can each refresh independently.
- Require `ExtensionStorage` lazily inside `try`, iOS only. The native module only exists in builds with a target, and
  widgets are never allowed to break sign-in.
- The watch is a separate device; the phone's app group doesn't reach it. Send the login with
  `WCSession.updateApplicationContext`, stamped with `sentAt` so iOS never drops it as unchanged, and re-send each time
  the phone app comes to the front, so a freshly installed watch app always picks it up.
- Fetch with one `GET /api/states` per refresh, home URL first with a 3 s timeout, then the cloud with 12–15 s.
  Widgets have a short time budget, and one request for everything stays well inside it.
- Shrink camera stills to ~480 px wide and save them in the app group container. Widgets have a tight memory budget,
  and a saved file keeps the last good picture when a fetch fails.

**Timelines versus live data**

- Widgets are not live. Return one entry and `.after(now + 15 min)`; iOS decides when it actually runs.
- Make them feel live from the app instead: whenever the states a widget shows change while the app is open, write a
  snapshot to the app group and call `ExtensionStorage.reloadWidget()`. Compare a joined key string first so the app
  doesn't reload widgets on every unrelated state change.
- In `getTimeline`, take whichever of the widget's own cache and the app's snapshot is newer; skip the network when the
  snapshot is under 2 minutes old (complications) or when the user just tapped (draw the optimistic state now).
- After a tap, store what was asked for with a timestamp and show "Locking…/Opening…" until HA reports it, for up to
  45 s. A set point or climate tap wins for 60 s. Otherwise the next fetch shows the old state again before the device
  has moved, and the tap looks ignored.

**Guarded controls** — full pattern in `references/guarded-controls.md`

- Never unlock, open a garage, or open a car's frunk on a single tap from a widget. Widgets can't do a slide, so use
  two taps: the first (`ArmIntent`) arms that control for 10 s and turns it red with "Tap to unlock"; the second
  (`ConfirmIntent`, `authenticationPolicy = .requiresAuthentication`) acts only if the same control is still armed, and
  iOS asks for Face ID when the phone is locked. The owner chose this over opening the app for every guarded tap.
- Control Center buttons for doors open the app straight to that door's slide-to-confirm (deep link
  `<scheme>:///?confirm=door`); lights and scenes run at once.
- On the watch, doors and garages open a slide-to-confirm screen; never a single tap. In Shortcuts and Siri, unlocking
  and opening call `requestConfirmation` first; locking and closing don't need it.
- Every Siri phrase must include `\(.applicationName)`; Apple rejects phrases without it.

**Testing** — full steps in `references/testing.md`

- Check every widget change on the simulator with live HA data and look at the screenshot yourself before saying it's
  done.
- Then, in the same pass, build Release and install on the real iPhone. Never leave the phone on an older build: the
  owner once found the old layout still on the phone after only the simulator had been updated.
- The simulator's widgets need a login in the app group plist; after writing it, reboot the simulator so `cfprefsd`
  drops its cache (`scripts/seed-sim-login.sh`). Reinstalling the app reloads the widgets.

## Where logic lives

Widgets and the watch display and control; Home Assistant decides. Each Swift target here ends up with its own list
of entity ids, and every copy is a place to forget when an id changes. Keep each target's ids in one enum at the top,
list in a comment where else they are mirrored, and when a value is computed (who's home, what's next, a schedule),
publish it from HA as a sensor and read that instead of recomputing it in Swift.

## Look and feel

- Use the app's color tokens as dynamic `UIColor { $0.userInterfaceStyle == .dark ? … : … }`, never a fixed light or
  dark background; widgets follow the phone's appearance like the app does.
- On iOS 18's tinted and clear home screens, widgets are recolored; keep logos in color with
  `.widgetAccentedRenderingMode(.fullColor)`.
- `containerBackground(for: .widget)` is required on iOS 17+; without it the widget shows a "please adopt" placeholder.
- Every widget area should deep-link into the matching app screen (`.widgetURL` / `Link`), so a tap always lands
  somewhere useful.
- Thermostat +/- steps land on whole degrees (a half degree snaps to the next whole one in the direction tapped), and
  quick taps stack from the last desired value, not the last reported one.

## Files

- `references/targets-and-builds.md` — the target configs, bundle ids, `_shared`, fingerprint, signing, build commands.
- `references/data-and-login.md` — app group keys, ExtensionStorage, WatchConnectivity, token refresh, fetch, timelines.
- `references/guarded-controls.md` — Arm/Confirm intents, Control Center, watch slide, Shortcuts confirmation.
- `references/testing.md` — simulator with live data, the real iPhone, the watch, and install errors.
- `scripts/seed-sim-login.sh` — writes an HA login into a simulator's app group so widgets show live data.
