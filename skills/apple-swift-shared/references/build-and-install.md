# Building and installing the Mac app without Xcode

## Package.swift

```swift
// swift-tools-version:5.10
import PackageDescription

let package = Package(
  name: "HomeMac",
  platforms: [.macOS(.v14)],
  targets: [
    .executableTarget(name: "HomeMac", exclude: ["Resources"])
  ]
)
```

`exclude: ["Resources"]` keeps SwiftPM from making a resource bundle; build.sh copies the folder into the .app
instead. The code loads files with `Bundle.main.url(forResource:withExtension:)`, which works in the Mac bundle and the
tvOS app alike.

## build.sh, step by step

`scripts/build.sh` is the template. What it does and why:

1. `swift build -c release`, then `--show-bin-path` to find the binary.
2. Rebuild `build/<App>.app` from scratch (`rm -rf` first) so a removed resource doesn't linger.
3. Copy the binary to `Contents/MacOS/<Exec>` and `Resources/*` to `Contents/Resources/`.
4. Pin the LC_UUID with `fixed-uuid.py` **before** codesign (codesign seals the binary; editing after breaks the
   signature).
5. Write `Info.plist` with a heredoc. Keys that mattered:
   - `CFBundleIdentifier` — the Keychain item, UserDefaults domain and notification permission hang off it. Changing it
     loses the saved login and asks for notifications again.
   - `NSLocalNetworkUsageDescription` — without it the Local Network prompt never appears and LAN requests fail.
   - `NSAppTransportSecurity` with `NSAllowsLocalNetworking` (HA on plain `http://` at home).
   - `NSMicrophoneUsageDescription` if the app talks through a doorbell.
   - `NSUserActivityTypes: [INSendMessageIntent]` for communication notifications (an alert with a person's photo).
   - `LSMinimumSystemVersion` matching Package.swift.
6. `codesign --force --deep -s "<identity>"`. Add `--entitlements` and copy `embedded.provisionprofile` only when a
   profile exists (communication notifications need one; let Xcode create it once for that bundle id and keep it in
   `signing/`). Without a profile the app still runs, alerts just lack the photo.
   Sign with a stable Apple Development identity, never ad hoc (`-s -`). Why: the Keychain's "Always Allow" grant is
   tied to the code signature, so ad-hoc builds asked for the Mac password on every rebuild, and the owner took it
   for a problem with their HA token.
7. `--install`: `pkill -x <Exec>`, replace `/Applications/<App>.app`, `open` it.

## The fixed UUID

macOS remembers the Local Network permission per main-executable UUID (Apple TN3179), and the linker writes a fresh
LC_UUID every build. Symptom: after each rebuild the app couldn't reach HA on the LAN and fell back to the cloud,
while System Settings still showed Local Network switched on. `scripts/fixed-uuid.py <binary> <uuid>` rewrites the
LC_UUID of a thin 64-bit Mach-O. Generate one UUID per app (`uuidgen`) and keep it in `config.yaml`; never reuse
another app's.

A universal (fat) binary has one LC_UUID per slice; the script refuses it. Build for the host architecture only,
which `swift build` does by default.

## Window or menu bar

The app started as a menu-bar item with a panel hanging under it and later became a normal window (drag, resize, Dock
icon, Cmd-Tab), at the owner's request: a free window like Apple's Home app. Either way:

- Closing the window hides it; the app keeps running so alerts, camera pop-ups and background features still work.
  Cmd-Q quits. (`isReleasedWhenClosed = false`, reopen from the Dock or status item.)
- `NSApp.setActivationPolicy(.regular)` for a Dock icon; `.accessory` for a pure menu-bar app.
- A "pinned" option sets `window.level = .floating` and
  `collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]`; unpinned goes back to `.normal`.
- Save the frame with `setFrameAutosaveName` so it reopens where it was.
- Drive the HAStore's `panelVisible` from occlusion, not from `isVisible`: a window behind others is visible but not
  seen.
- A standard menu-bar dropdown (`MenuBarExtra`, `NSMenu`) closes on any outside click. For a panel that stays up,
  show your own borderless floating window anchored under the status item, with a pin toggle, and compute its origin
  from the status item's screen `visibleFrame`, clamped to that frame. Why: the owner complained the tray vanished
  whenever they clicked away, and the first custom panel opened below the bottom edge of the screen.
- `Settings { EmptyView() }` plus `CommandGroup(replacing: .appSettings) {}` removes the empty Settings menu item when
  settings live inside the app's own UI.

## Notifications from HA events

The store's `pushes` subject feeds `UNUserNotificationCenter`:

- Request authorization at launch; log the result to the app's log file.
- Use the alert's own sound name if the bundle has it, else a default bundled sound, so the Mac plays the same sound as
  the phones.
- Attach a camera still by fetching `/api/camera_proxy/<entity>` through the store, writing it to a temp file, and
  adding a `UNNotificationAttachment`.
- Put the alert's in-app path (`/camera/<id>`) in `userInfo`; on click, show the window and navigate there.
- Ship an app icon (`CFBundleIconFile` plus an `.icns` in Resources). Without one, alerts show a blank square.

Expo pushes reach phones only, which is why the HA push script also fires the custom event the desktop subscribes to.

### When alerts never appear

Check in this order, and log each step to the app's log file:

1. The event arrived and `isForMe` passed.
2. `getNotificationSettings()` says authorized. Notifications can be off for the app with no prompt ever shown; open
   System Settings → Notifications → the app.
3. The error from `UNUserNotificationCenter.add(_:)`. Log it; never swallow it.
4. Restart the app after any permission change.
5. A blank square instead of the icon: no icon, or a stale icon cache. Re-register the bundle with `lsregister -f
   /Applications/<App>.app` and `killall NotificationCenter`.

Why: the event reached the Mac and matched the user, but notifications were switched off for the app and a swallowed
`add()` error hid it. Once they were on, alerts showed a blank square until the app had an icon and the cache was
refreshed.

## The build machine

- Check free space (`df -h ~`) before a full native rebuild. Why: two full rebuilds took the disk under 1 GB free.
- Safe to clear: old `~/Library/Developer/Xcode/iOS DeviceSupport` folders (keep the newest per device), this
  project's own build folders and DerivedData, and the npm cache. That freed about 57 GB.
- Never clear a cache a running process uses. A `uvx`-launched MCP server runs out of the uv cache; clearing it would
  have broken a server that had been up for days. Ask before deleting simulators or other projects' `node_modules`.
- macOS has no `timeout` command. Use `gtimeout` (coreutils) or a background job plus `kill`, and check the command
  actually ran before reporting its result. Why: an install was reported as "timed out, the device was unreachable"
  when it had never run: `timeout: command not found`.
