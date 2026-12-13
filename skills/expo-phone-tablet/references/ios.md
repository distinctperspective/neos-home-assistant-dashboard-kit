# iOS

## Apple's background location rule (the one that matters most)

Since iOS 16.4, an app that runs `startUpdatingLocation` **and** significant-change monitoring with the location
indicator off may be suspended in the background unless **every** feed has `distanceFilter = kCLDistanceFilterNone`
and `desiredAccuracy` of `kCLLocationAccuracyHundredMeters` or better (Apple engineer, Apple Developer Forums thread
726945; a DTS answer in 776698 adds that starting updates from the background only holds after a significant-change
wake). expo-location runs significant-change alongside every feed, so this applies to every pace.

```ts
/** iOS: no distance filter and at least Balanced (100 m), always. Thin the sends in JS instead. */
function appleSafe(o: Location.LocationTaskOptions): Location.LocationTaskOptions {
  if (Platform.OS !== 'ios') return o;
  return { ...o, distanceInterval: 0,
    accuracy: Math.max(o.accuracy ?? Location.Accuracy.Balanced, Location.Accuracy.Balanced) as Location.Accuracy };
}
```

Why: a build with 20-200 m distance filters, after the indicator was turned off, slept a minute into every drive and
woke only on the ~5-minute significant-change. Late stop checks went from 0 a day to 13 of 16. Never reintroduce a
distance filter or coarser-than-100 m accuracy on iOS. Use report() pacing and `deferredUpdatesInterval` batching to
keep sends and JS wake-ups down.

## expo-location on iOS: what actually applies

- The iOS task consumer applies accuracy, distance filter, activity type, pauses and deferred updates. **`timeInterval`
  is Android-only.** Why: a pace built around "a fix every 10 s" got nothing once the car parked.
- `pausesUpdatesAutomatically` never resumes by itself, and Expo surfaces no pause/resume callbacks. Don't pause the
  still pace. Why: a paused phone noticed leaving a stop 9 minutes and 7 km late.
- `deferredUpdatesInterval` is only checked when the next fix arrives. When the car parks no next fix comes, so the
  last batch (the ones inside the home circle) sits on the phone. ~20 s after each batch, ask for the newest fix and
  send it if the batch didn't include it.
- `Highest` (Best) instead of `BestForNavigation`: the latter adds sensor work meant for plugged-in navigation.
- Region exits arrive ~200 m out and 3-5 minutes late. `startMonitoring(for:)` is deprecated (CLMonitor replaces it).
- `watchMotionActivityAsync` (CoreMotion) and `expo-location/next` (CLLocationUpdate.liveUpdates on iOS 17+) exist in
  SDK 58; neither allows a distance filter.

## The blue arrow and the background session

- `CLBackgroundActivitySession` (iOS 17+) shows the location indicator and keeps a when-in-use app receiving updates.
  `showsBackgroundLocationIndicator` only affects apps with Always authorization.
- Holding a session all the time showed the blue arrow on every phone. With Always authorization, skip (and invalidate)
  the session. Why: the arrow was the reason a family member uninstalled the app.
- Accepted trade: the cheap parked feed (Balanced, no filter, never paused) keeps running, so a parked iPhone shows the
  arrow. Turning the feed off while parked missed departures until a push woke the phone 600 m out.
- Apple docs pages are JS shells. Fetch them as JSON:
  `https://developer.apple.com/tutorials/data/documentation/<path>.json`.

## Native wake-ups and the native trip sender

JS alone lost drives: iOS froze the JS side and nothing restarted it. A small Swift module (an Expo module in
`modules/background-session`, started at launch from an AppDelegate subscriber) adds:

- **Significant-change + CLVisit + one native home circle**: wake-ups that work even when JS is frozen.
- **Trip mode**: a home exit, a visit departure, or a wake 300 m+ from the last point sent starts Best GPS, a send every
  15 s once moved 30 m. Precise within 2 km of a place edge or while watched; otherwise rest at 100 m accuracy (not
  3 km: Apple's rule) with one precise fix per minute. Ends after 3 minutes within 50 m.
- **Its own sender**: Swift posts `update_location` to the webhook (home and Nabu Casa, same order as JS), retries every
  4 s up to 10 minutes, and keeps its own backlog file (`Application Support/<app>-location/backlog.json`, `src:
  'native'`).
- JS hands it the webhook, device id, URLs, home circle and places whenever they change (`configureWaker`,
  `setPlaces`, `setWatchedUntil`), and asks `tripActive()` so JS skips its own unwatched sends during a native trip.
  Why: both sides were running GPS and both were sending; the battery showed it.
- No debug event per routine trip point. Why: 409 extra events in one day.
- Region budget: the native circle counts toward the 20 (17 places + wake fence + native home = 19).

## Building and installing on a device

```bash
npx expo prebuild --platform ios     # regenerates ios/; then pod install and a full rebuild
xcodebuild -workspace ios/<App>.xcworkspace -scheme <App> -configuration Release \
  -destination generic/platform=iOS -allowProvisioningUpdates DEVELOPMENT_TEAM=<team id from config.yaml> build
xcrun devicectl list devices
xcrun devicectl device install app --device <devicectl id> <path>/<App>.app
```

- Don't pass `-sdk iphoneos` when the project has watch targets. Why: it breaks the watch targets' build.
- "No Accounts" from xcodebuild even when Xcode is signed in: open the workspace in Xcode, view the target's Signing &
  Capabilities once (Xcode creates the profile), then build again. It can also mean the Xcode account session expired.
- After provisioning profiles change, delete derived data and build clean. Why: an incremental build re-copied the new
  profile without re-signing and the watch refused the app ("A signed resource has been added, modified, or deleted").
  Verify with `codesign --verify --deep --strict <App>.app`.
- New devices: add them to the developer portal, then delete the app's old profiles in
  `~/Library/Developer/Xcode/UserData/Provisioning Profiles` so Xcode makes ones that include them.
- While someone is pairing a new iPhone, don't poll `devicectl device info`: each call restarts pairing and dismisses the
  Trust passcode screen.
- After a native install, the phone must be **opened once** before background location runs on the new build.

### A new phone, a locked phone, a phone that vanished

- Pair a new iPhone over a cable first. The Developer Mode switch appears in Settings only after Xcode has connected to
  the phone (open Devices and Simulators, or attempt an install). Why: the switch couldn't be found on two phones until
  Xcode's device window was opened.
- Keep the phone unlocked, awake and connected for the whole build and install. Why: one build failed when the phone
  rebooted into Developer Mode partway through, and an install timed out because the phone fell asleep.
- A locked phone refuses the install. Retry about every 15 s in the background until it's unlocked, and retry once on a
  timeout.
- "The developer disk image could not be mounted": first the phone is locked; if it's unlocked, the phone's iOS is
  newer than this Xcode supports. Why: two family phones failed with it, one locked, one ahead of the Mac's Xcode.
- devicectl installs over Wi-Fi to a paired phone, but Wi-Fi visibility lapses some time after the last cable
  connection. If `devicectl list devices` says "unavailable", opening Xcode can trigger rediscovery; otherwise ask for a
  cable at once. Why: rounds of "unavailable" and "locked" kept the owner waiting, and one phone showed up only after
  Xcode was opened.
- Check disk space first (`dev-loop.md`).

## Debugging on a device

- JS crash reason: `xcrun devicectl device process launch --console --terminate-existing --device <id> <bundle id>`
  prints the RCTFatal message. `expo-updates ErrorRecovery.crash` in a crash log means a JS fatal.
- Crash files: `xcrun devicectl device copy from --device <id> --domain-type systemCrashLogs ...`.
- A watch install error shows only as "Cannot install at this time"; read the iPhone's syslog for the real reason.

## Other iOS gotchas

- `NSAllowsLocalNetworking` + `NSLocalNetworkUsageDescription` for a plain-http home address.
- Background modes come from the expo-location plugin (`isIosBackgroundLocationEnabled`) and expo-notifications
  (`enableBackgroundRemoteNotifications` for silent pushes). Both are native: new runtime.
- Apple targets (widgets, watch, notification service extension) through `@bacons/apple-targets` change the runtime of
  both platforms (see `ota.md`).
- A WebView page's first `postMessage` can fire before the React Native bridge exists. Start from `onLoadEnd`.
- iOS 26 draws the React Native `Switch` at the top of a taller box than the app expects. Wrap it in a box the size of
  the native switch and center that box in the row. Why: every switch row looked off-center against its label.

## What an iOS app can't see

An app can read only the current audio output route, not Bluetooth or CarPlay connections. A car whose Bluetooth
becomes the default speaker shows up there even with nothing playing; wireless CarPlay units and Bluetooth devices
that show "Connected" in Settings often don't. For those, use a Shortcuts personal automation ("When CarPlay connects"
or "When <device> connects", Run Immediately) that runs an App Intent reporting to HA (the event side is in the
`ha-backend` skill, `mobile-app.md`). Prove the signal with one real connection before promising automation on it
(garage auto-open). Why: a car worked only because it took over audio; a motorcycle's CarPlay unit reported nothing,
and a request for "more Bluetooth discovery" was impossible on iOS.
- MapKit JS tokens are JWTs you sign with a Maps key and they expire. Note the expiry date and re-sign before it.
