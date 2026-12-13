# Android

## Release build

```bash
npx expo prebuild --platform android
echo "sdk.dir=$HOME/Library/Android/sdk" > android/local.properties   # prebuild wipes it
(cd android && ./gradlew assembleRelease)
ls -l android/app/build/outputs/apk/release/app-release.apk           # check the time stamp is now
```

- **`expo prebuild` regenerates `android/` and drops `local.properties`.** Gradle then fails, and inside a pipe the
  failure is silent. Why: an old APK went onto the phone twice and the owner had to say "not seeing the new version".
  Don't pipe the Gradle command, and check its exit code.
- **Install from the build output**, `android/app/build/outputs/apk/release/app-release.apk`, not from a copy in
  Downloads. Why: a chained `install && cp` failed while the phone was unplugged, the copy stayed old, and the old copy
  got installed later.
- **Verify the bundle before saying "installed":**

  ```bash
  unzip -p app-release.apk assets/index.android.bundle | grep -a -o "<a string from your change>"
  unzip -p app-release.apk assets/fingerprint          # the runtime this APK takes updates for
  ```

- **New images and a stale asset list**: the release build can ship a new JS bundle with a cached embedded asset
  manifest, so newly added images silently don't draw. Before a release build that adds or changes images:

  ```bash
  rm -rf android/app/build/generated/assets/createReleaseUpdatesResources android/app/build/intermediates/assets/release
  # after the build:
  unzip -p app-release.apk assets/app.manifest | grep <new-asset-name>
  ```

- R8 can run out of metaspace after `prebuild --clean`. Raise it in `~/.gradle/gradle.properties`
  (`org.gradle.jvmargs=-Xmx4g -XX:MaxMetaspaceSize=1g`), not in the generated project.
- `adb install -r app-release.apk` keeps the login and the background location permission.

## Wireless adb

Android 11+ "Wireless debugging" listens on a **random port that changes every time debugging restarts** (toggle,
reboot, Wi-Fi change). The pairing port is different again.

```bash
adb pair <phone-ip>:<pairing-port>     # once per computer, code from "Pair device with pairing code"
adb mdns services                       # lists _adb-tls-connect with the current port, when mDNS works
scripts/adb-wireless.sh <phone-ip>      # otherwise: scan for the port and connect
adb devices -l
```

- Don't reuse yesterday's port. Find it again (mDNS, the phone's Wireless debugging screen, or a port scan of
  30000-50000) and `adb connect <ip>:<port>`.
- If the computer can't reach the phone at all (ping and ARP fail) while other devices work, suspect the Wi-Fi: client
  isolation, or the two devices on different access points or bands that don't pass traffic between clients. Moving
  one of them to another access point made it work. Check the network before blaming adb. A data USB cable always
  works.
- `adb connect` fails with "host is down" while the phone is reachable: the access point may be dropping ARP
  broadcasts (Proxy ARP, multicast/broadcast control, Wi-Fi 7 MLO). It connects once the phone sends traffic to the
  computer first. Why: a phone on a Wi-Fi 7 access point connected only after it had contacted the computer, while a
  tablet on another access point worked.
- `adb tcpip 5555` over USB turns on wireless adb without a pairing code. It resets on reboot.
- During USB setup, keep the phone awake with `adb shell svc power stayon usb`, and turn it off again afterwards. Why:
  a family phone kept locking in the middle of sign-in.
- Pass `-s <serial>` when more than one device is attached.

## Optional native modules (keeping old installs on the runtime)

Android-only modules the JS can live without (tablet rotation, the tablet's screen/camera module, the location
service helper below) are loaded with `requireOptionalNativeModule` and left out of the fingerprint
(`fingerprint.config.js`, see `ota.md`). Installs from before the module keep taking JS updates; the JS checks for null.

## Background location on Android

- **A foreground service can't be started from the background.** expo-location (SDK 58) throws "Foreground service
  cannot be started when the application is in the background" from `startLocationUpdatesAsync` when the app isn't in
  front. A drive that began with the app closed got only fence and push points. Fix used: a tiny optional module that
  sets expo-location's "app is foregrounded" flag by reflection before each start, and log every failed start
  (`start-error` with the message) instead of swallowing it. Why: the swallowed error hid this for weeks.
- Show the "Sharing your location" foreground-service notification only while moving, watched or followed (like
  Life360 during a drive). Parked, Android still delivers the occasional background fix and fences still fire.
- `timeInterval` works on Android (it doesn't on iOS). The still pace's 3-minute check-in comes from it.
- Android geofence events can arrive minutes late. Also check each tracked fix against the places.
- Android fires an exit for every circle the phone is outside of when they're registered. With no known prior state,
  save it as the baseline and don't alert.
- Fused location at Balanced is fine for unwatched driving away from places (200 m / 60 s); switch to precise near a
  place.

## Notifications

- A channel's sound is fixed when the channel is created. A new sound needs a new channel id. Keep HA sending the old
  channel id until every Android phone has a build that creates the new one; a push to a channel the phone doesn't
  have is not shown at all.
- Silent (data-only) pushes: never put `channelId`, title or body on the Android copy. Why: `channelId` makes Expo send
  an FCM notification block, which Android shows as a blank alert when the app isn't running.
- `google-services.json` at the repo root, wired through `android.googleServicesFile` in `app.json`.

## WebViews and maps

- A WebView page that loads images from the plain-http HA address must use HA's own address as its `baseUrl`. Why:
  with a made-up https base, face photos broke on Android: mixed content plus Chrome's local-network-access block;
  `mixedContentMode='always'` alone didn't fix it.
- Google Maps on Android needs an API key. A Leaflet/MapLibre page in a WebView with free vector tiles avoids that.
- Headless Chrome screenshots of a WebGL map come out blank. Test map pages in a simulator's browser instead.
- `adb exec-out screencap -p > shot.png` to see what the phone shows.

## Other Android gotchas

- Text input inside an RN `Modal` sheet: listen for keyboard show/hide and pad the sheet by the keyboard height.
  `KeyboardAvoidingView` does nothing inside a Modal on Android. Why: a "paste calendar link" field sat behind the
  keyboard.
- Android's time format puts a narrow no-break space (U+202F) before AM/PM. To style the parts separately use
  `Intl.DateTimeFormat(...).formatToParts()`, or split on `/\s/u`; never on `" "`. Why: the idle clock printed "PM" at
  full size.
- The platform reverse geocoder needs location permission, which a wall panel doesn't have (see `location.md`, trips).

## Widgets

`react-native-android-widget` adds native code (new runtime) and its `app.json` options are part of both platforms'
fingerprints. Its entry point is the app's `index.ts`.
