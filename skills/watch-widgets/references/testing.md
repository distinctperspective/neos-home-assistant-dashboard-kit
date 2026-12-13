# Testing widgets, intents and the watch

The order every time: simulator with live data, look at it yourself, then the real iPhone in the same pass.

## 1. Simulator with live Home Assistant data

1. Build for the simulator with `-destination 'platform=iOS Simulator,id=<sim udid>'` (never `-sdk iphonesimulator`;
   it breaks the watch-widgets target). See `targets-and-builds.md` for the full command.
2. `xcrun simctl install <sim udid> <path to .app>`. Reinstalling reloads the widget extension; you don't need to
   remove and re-add the widget.
3. Give the simulator's widgets a login. If the app in the simulator is already signed in, it wrote the login itself.
   Otherwise run `scripts/seed-sim-login.sh <sim udid> <bundle id> <app group> <ha url>` with the token in the
   `HA_TOKEN` environment variable. It writes `ha.kind`, `ha.url`, `ha.token` into the group's plist and reboots the
   simulator: `cfprefsd` caches the plist, and without a reboot the widget keeps reading the old (empty) values.
4. Add the widget on the simulator's home or lock screen once (long-press, +). It stays across reinstalls.
5. `xcrun simctl io <sim udid> screenshot /tmp/widget.png` and look at it. Check light and dark
   (`xcrun simctl ui <sim udid> appearance dark`), and every family the widget supports.
6. Drive taps (arm, confirm) with a device-automation tool or by hand; check the armed state clears after 10 s.

Never print the token: read it from a secret store into the environment variable and pass nothing on the command line.

## 2. The real iPhone, same pass

Build Release for `generic/platform=iOS` and install with `xcrun devicectl device install app --device <id> <app>`.
Do it right after the simulator check, every time the widgets change. Owners look at their phone, not the simulator,
and an old layout on the phone reads as "the change didn't happen."

After installing, the phone's widgets update on their next timeline run; opening the app forces it (the app writes
its snapshot and calls `reloadWidget()`).

## 3. Watch app and complications

- Installing the iPhone app installs the watch app on a paired watch. Open the watch app once so it receives the login
  (the phone re-sends it whenever the phone app comes to the front).
- If the Watch app on the phone says only "Cannot install at this time", read the real reason from the phone's log:
  `pymobiledevice3 syslog live` and filter for `appconduitd`. The usual cause is a stale signature after a profile
  change: delete the build folder, build clean, `codesign --verify --deep --strict` the .app.
- Complications refresh about every 15 minutes, and immediately after the watch app goes to the background.

## 4. Shortcuts and Control Center

- New `AppShortcutsProvider` phrases appear in the Shortcuts app after the app is installed and opened once.
- Control Center controls: add them from the Control Center editor. If a door control opens the app but nothing
  happens, the intent type is missing from the app target (it must be in `_shared/` on iPhone, duplicated in the watch
  app on the watch).

## What to check before calling it done

- Live data on the simulator, both appearances, every supported family.
- The guarded controls: first tap arms (red, says the action), second tap acts, arming expires on its own.
- The optimistic "Locking…/Opening…" state shows, then gives way to HA's real state.
- The real iPhone has the new build.
- Lint and typecheck for any TypeScript touched (`widgetBridge.ts`), and the fingerprint consequences (both platforms
  need new native builds if a target config changed).
