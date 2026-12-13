# Targets, configs and builds

## How the targets get into the build

`@bacons/apple-targets` (a dev dependency, listed in `app.json` `plugins`) reads every `targets/<name>/expo-target.config.js`
at `expo prebuild` and adds a native target to the generated Xcode project. Swift files in the folder become that
target's sources; files in `targets/<name>/_shared/` are linked into the main app too. `ios/` is generated: change the
config and re-run prebuild, never edit the project by hand.

After `expo prebuild --platform ios` the Pods and build folders are wiped: run `pod install` in `ios/` and do a full
rebuild.

## The configs

```js
// targets/widgets/expo-target.config.js
/** @type {import('@bacons/apple-targets/app.plugin').ConfigFunction} */
module.exports = () => ({
  type: 'widget',
  name: 'Home Widgets',
  deploymentTarget: '17.0',
  entitlements: { 'com.apple.security.application-groups': ['group.com.example.home'] },
});
```

| Folder | `type` | Notes |
| --- | --- | --- |
| `widgets` | `widget` | iOS 17 for `Button(intent:)` and `containerBackground`; Control Center controls behind `@available(iOS 18.0, *)` |
| `intents` | `app-intent` | `@main struct X: AppIntentsExtension {}`; Info.plist `EXExtensionPointIdentifier = com.apple.appintents-extension` |
| `watch` | `watch` | `displayName`, `icon: '../../assets/images/icon.png'`, `deploymentTarget: '10.0'` |
| `watch-widgets` | `watch-widget` | `bundleIdentifier: '.watch.complications'` — must sit under the watch app's id or iOS refuses to install it |
| `notification-service` | `notification-service` | `entitlements: {}` — communication notifications go on the app only |

Every target that reads HA directly needs `NSAppTransportSecurity` → `NSAllowsLocalNetworking = true` in its own
Info.plist; the app's ATS settings don't carry over to extensions.

In `app.json` the app itself needs:

```json
"ios": {
  "bundleIdentifier": "com.example.home",
  "entitlements": {
    "com.apple.security.application-groups": ["group.com.example.home"],
    "com.apple.developer.usernotifications.communication": true
  },
  "appleTeamId": "<from config.yaml>"
}
```

## The watch bridge module

A tiny local Expo module (`modules/watch-bridge/`, `expo-module.config.json` with `"platforms": ["apple"]`) exposes
one function, `sendContext(dict)`, which calls `WCSession.default.updateApplicationContext`. Keep the context pending
and flush it only when the session is activated, the watch is paired and the watch app is installed; flush again from
`activationDidCompleteWith` and `sessionWatchStateDidChange`. Calling it earlier throws and the login is lost. In
`sessionDidDeactivate`, call `activate()` again (watch switching).

## Fingerprint and OTA updates

With `runtimeVersion: { policy: "fingerprint" }`, the fingerprint covers `targets/*/expo-target.config.js`, the local
modules and the plugin settings in `app.json`, for **both** platforms. Adding or changing an iOS target changes the
Android runtime too, and an Android widget plugin change changes iOS. After such a change, build and install new
native apps on both platforms before publishing an OTA update, or installed apps on the old runtime stop receiving
updates. Swift edits inside an existing target's `.swift` files need a native rebuild to reach the phone; OTA updates
carry JavaScript only.

## Signing and provisioning

- New target bundle ids need provisioning profiles. If `xcodebuild` says "No Accounts", open the workspace in Xcode
  once and view each new target's Signing & Capabilities; Xcode creates the profiles. "No Accounts" can also mean the
  Xcode account session expired: sign in again under Xcode → Settings → Accounts.
- A new device (a watch) must be registered before profiles include it. If Xcode never discovers the watch, its UDID
  can be read from the paired iPhone over USB (`pymobiledevice3 companion list`). Then delete the app's old profiles in
  `~/Library/Developer/Xcode/UserData/Provisioning Profiles` and rebuild so they are regenerated with the device.
- After any profile change, delete the device build folder and build clean. An incremental build re-copies the new
  `embedded.mobileprovision` without re-signing, and the watch rejects it ("A signed resource has been added, modified,
  or deleted", shown in the Watch app only as "Cannot install at this time"). Check with
  `codesign --verify --deep --strict <App>.app`.

## Build commands

Simulator (Debug or Release):

```sh
xcodebuild -workspace ios/<App>.xcworkspace -scheme <App> -configuration Debug \
  -destination 'platform=iOS Simulator,id=<sim udid>' -derivedDataPath ios/build/sim build
xcrun simctl install <sim udid> ios/build/sim/Build/Products/Debug-iphonesimulator/<App>.app
```

Use `-destination`, not `-sdk iphonesimulator`: a forced SDK applies to the watch targets as well and breaks the
watch-widgets build.

Real iPhone:

```sh
xcodebuild -workspace ios/<App>.xcworkspace -scheme <App> -configuration Release \
  -destination 'generic/platform=iOS' -derivedDataPath ios/build/device \
  DEVELOPMENT_TEAM=<team id> -allowProvisioningUpdates build
xcrun devicectl device install app --device <iphone id> ios/build/device/Build/Products/Release-iphoneos/<App>.app
```

`xcrun devicectl list devices` gives the device id; keep it in `config.yaml`. Installing the iPhone app also delivers
the embedded watch app to a paired watch.

## Before the first watch build

- Install the watchOS platform from Xcode's first-launch screen (or Settings → Components) before building the watch
  target. Why: Xcode's first launch blocked Settings until its platforms were installed, and the watch build can't
  start without the watchOS SDK. The full checklist is in the `start-here` skill (`references/prerequisites.md`).
- Check free disk space before connecting a new device or doing a full native build. Connecting an iPhone or watch
  copies gigabytes of debug symbols, and simulator builds plus DerivedData add more. Why: the symbol copy on top of a
  night of builds filled the disk, and no shell command could even start. Clear this project's own build folders and
  DerivedData first; what else is safe to clear is in the `apple-swift-shared` skill
  (`references/build-and-install.md`, "The build machine").
