---
name: apple-swift-shared
description: This skill should be used when building or changing a native macOS Home Assistant app in SwiftUI (a menu-bar or floating desktop window built as a Swift package with a build.sh that installs to /Applications), or when sharing its Swift files with an Apple TV app. It covers the HAStore WebSocket connection, service calls, authenticated image loading, alert routing with isForMe, `#if os(macOS)` guards, the Platform.swift shim, moving view-free logic into `*Core.swift` or Shared.swift so tvOS compiles it, building both targets, xcodegen project.yml file sharing, the Material Design Icons font and theming. It also covers SwiftUI pitfalls on the Mac (hit testing, animations eating CPU, maps, desktop notifications, "lock this Mac"), a lit 3D floor plan in RealityKit or SceneKit, and preparing images and 3D models for dark screens.
---

# Native Mac app for Home Assistant, shared with tvOS

A SwiftUI Mac app that talks to Home Assistant over its WebSocket API, built as a plain Swift package (no Xcode
project), plus the way its non-UI files are compiled into an Apple TV app as well. The Apple TV's own screens, remote
handling, video and install steps are in the `appletv-app` skill; this skill covers only what the two share.

> **Mockups first.** Before building or restyling any screen here, make a mockup in Google Stitch or as a Claude Code
> artifact and get the owner's yes (`design-language` skill, `references/mockups-first.md`).

## Layout

```
mac/
  Package.swift              one executableTarget, `exclude: ["Resources"]`
  build.sh                   swift build → assemble .app → fixed UUID → codesign → --install
  fixed-uuid.py              pins the Mach-O LC_UUID (see rules)
  signing/                   optional provisioning profile + entitlements (git-ignored if personal)
  Sources/HomeMac/
    App.swift                NSApplicationDelegate, the window, alerts         (Mac only)
    HAStore.swift            WebSocket, states, service calls, HTTP helpers    (shared)
    Platform.swift           NSImage/UIImage typealias, device name           (shared)
    Theme.swift              color tokens, Icon (MDI font), card styles        (shared)
    Config.swift             entity ids, URLs, rooms                           (shared)
    Shared.swift             state words, colors, small helpers moved out of views (shared)
    FamilyCore.swift, CameraEventsCore.swift   data + logic moved out of views (shared)
    Cards.swift, Header.swift, Screens/...     views                           (Mac only)
    Resources/               font, glyph map, sounds, images (copied by build.sh)
tv/
  project.yml                xcodegen; lists the shared Mac files by path
```

Resources are excluded from SwiftPM and copied into `Contents/Resources` by build.sh, so `Bundle.main` finds them the
same way on the Mac and in the tvOS app bundle. SwiftPM's `Bundle.module` would not exist in the tvOS build.

## Rules

**Build and install**

- Always run through `build.sh --install`, never `swift run`. A bare binary has no bundle id or Info.plist, so
  notifications, the Keychain item, the microphone prompt and the Local Network prompt all misbehave.
- Pin the executable's LC_UUID before codesigning (`scripts/fixed-uuid.py`). macOS ties the Local Network permission to
  that UUID (Apple TN3179) and the linker makes a new one every build. Each rebuild was silently blocked from HA on the
  home network and fell back to Nabu Casa, while System Settings still showed the switch on.
- `pkill -x` the running app before replacing `/Applications/<App>.app`. The running copy keeps the old code until it
  quits, which looks exactly like the change didn't work.
- Put the signing identity and the bundle id in `config.yaml`, not in the script. A provisioning profile is only needed
  for entitlements like communication notifications (alerts with a person's photo). Without it, sign plainly and the
  alerts still work without the photo.

**Talking to Home Assistant (HAStore)** — full pattern in `references/hastore.md`

- Try the home URL first on every connect, even when the saved address is Nabu Casa. Use a 2.5 s check of
  `/manifest.json`; while on the cloud, re-check home every 30 s and move back. One missed 1.5 s check at launch once
  kept the Mac on the cloud all day and camera clips crawled, while HA answered at home in 3 ms.
- Set `maximumMessageSize` on the WebSocket task to 32 MB. History replies (a day of one-second GPS fixes) pass the
  1 MB default and the socket closes with no useful error.
- Batch `state_changed` events: stage them and publish about once a second while the window is visible, every 5 s while
  hidden. One SwiftUI rebuild per event kept the app at ~70% of a core with the fans spinning. Locks, covers, binary
  sensors, events and anything with a pending optimistic state go through at once, so taps and pop-ups feel instant.
- Tell the store when the window is covered (`NSWindow.didChangeOcclusionStateNotification`) and pause looping
  animations. A covered window kept redrawing at ~60% of a core.
- Load HA images through the store (`Authorization: Bearer`, `reloadIgnoringLocalCacheData`). `/api/camera_proxy` and
  Protect thumbnails need the header; a plain `AsyncImage(url:)` gets 401 and shows nothing.
- Show an optimistic "locking…/opening…" state per entity, clear it when HA reports the target state or after 60 s.
  Without the timeout a call that fails quietly would leave the door showing "Locking…" forever.
- Report every lock and garage move to an HA script with the device's name (`deviceName`). When the house asks "who
  opened the garage", every front end has an answer.
- Route desktop alerts with `isForMe(to)`: an empty `to` means everyone; otherwise match the signed-in HA user's
  `person.*` (by `user_id`) to its push helper. When the user can't be matched, show only alerts for everyone; anything
  else puts one person's private alerts on someone else's screen.
- Keep the token in the Keychain (service = bundle id), never in UserDefaults or a plist. Sign with a stable
  development identity: ad-hoc builds asked for the Mac password on every rebuild.
- Never clear the last good data on a failed or empty fetch; retry an empty reply quickly, and draw cached charts at
  once while fresh data loads. An empty forecast during a short HA dropout otherwise stayed on screen for 30 minutes.
- Act on the signed-in person leaving ("lock this Mac") only after a real `home` → `not_home` change that still holds
  60 s later. Every HA restart flips presence for half a second and locked the owner's laptop twice in one day.
  Details for both in `references/hastore.md`.

**Mac UI** — full list with fixes in `references/swiftui-pitfalls.md`

- `.allowsHitTesting(false)` on decorative layers and an explicit `.zIndex` on overlays. A clipped header photo
  swallowed every click, and slide-in screens slid out behind the home page.
- Run looping effects as Core Animation layer animations, not SwiftUI `repeatForever`. SwiftUI re-laid out the whole
  panel every frame at ~55% of a core.
- Open slide-outs on click, never hover, and let custom mouse handling pass the window's top ~44 pt drag strip through.
- Check `isFinite` before `Int(...)` of any ratio. A day with 0 miles crashed the app.

**3D plan and images**

- For a lit 3D floor plan (RealityKit, SceneKit, or the tablet's Three.js page), read `references/3d-floor-plan.md`
  first. Renderers silently drop lights past ~16 (RealityKit) and leaks through walls look random.
- For cutouts, large images drawn small, and photoreal product models, read `references/visual-assets.md`.

**Sharing with tvOS** — full pattern in `references/sharing-with-tvos.md`

- Compile the same files into both apps; never copy a file into `tv/`. A copy drifts the first time one side is
  edited, and the TV starts saying different words from the Mac.
- Keep platform differences in `Platform.swift`: `typealias PlatformImage = NSImage` / `UIImage`, `Image(platform:)`,
  `deviceName`. Everything else uses those names.
- Guard Mac-only code inside shared files with `#if os(macOS)`. Example: the custom-event subscriptions (desktop
  alerts, "lock this Mac") are Mac-only, because the TV signs in as a non-admin HA user that may not subscribe to them.
- When the TV needs logic that lives in a view file, move the view-free part into a `*Core.swift` or `Shared.swift`
  and leave the view where it is. Then follow the compile errors: each moved piece pulls its own helpers with it
  (see the list in `references/sharing-with-tvos.md`). Move them, don't duplicate them, and note in a comment where
  each one came from.
- After editing any shared file, build **both** the Mac app and the tvOS app. A passing Mac build says nothing about
  AppKit names, `Host`, or `NSImage` APIs that tvOS doesn't have.
- List each shared file by path in `tv/project.yml`, with resources under `buildPhase: resources`, and regenerate with
  `xcodegen`. Keep the generated `.xcodeproj` out of git: it is rebuilt from project.yml every time.

**Icons and theme**

- Use the phone's Material Design Icons font so icon names match across front ends. Register it at launch with
  `CTFontManagerRegisterFontsForURL(url, .process, nil)` and read the family name back from the font. The
  family name is not the file name, and a wrong `.font(.custom(...))` name falls back to the system font with no error,
  drawing boxes instead of icons. On tvOS also list the font in `UIAppFonts`.
- Look icons up by name from the phone's glyph map JSON, with a fallback code point, so a name the map lacks shows
  a visible placeholder glyph instead of an empty gap nobody notices.
- Mirror the phone's color tokens in one `Theme` struct and pass it through the environment (`\.t`). Views never
  hard-code colors, so a palette change is one edit and the TV and Mac follow it.

## Where logic lives

The apps display and control; Home Assistant decides. Before moving logic into Shared.swift, ask whether it is a fact
about the house (who's home, what Goodnight should do, a schedule) or a way of showing it (words, colors, layout).
Facts belong in HA as a template sensor or script that every front end reads. Shared Swift is for display rules, and
for the rare logic that must stay on a device. A plan computed separately in Swift, TypeScript and Kotlin drifts the
first time one of them is edited.

## Workflow: adding a feature the TV also shows

1. Build it in the Mac app first, with the logic in a view-free type.
2. Move that type into a `*Core.swift` (or Shared.swift for small helpers). Add the file to `tv/project.yml`.
3. `cd tv && xcodegen`, build tvOS; for each "cannot find X in scope", move X into a shared file too.
4. Build the Mac app (`./build.sh`), then the tvOS app. Both must pass before you call it done.
5. Install the Mac app (`./build.sh --install`) and the TV app (see the `appletv-app` skill).

## Debugging hooks worth adding

- A log file at `~/Library/Logs/<App>.log` for alerts (received, `isForMe` result, shown or not). Notification
  failures are otherwise invisible.
- One-shot test hooks read from UserDefaults and removed on use (`defaults write <bundle id> testOpenURL /family`,
  `testSnapshot 5`). The snapshot hook draws the window's views into a PNG, which still works when the display is asleep
  and screen captures come back black.
- Check the app through these hooks and its log, not by clicking the real desktop with synthetic clicks while the
  owner may be using it. If a click doesn't land where expected, stop and say so. Why: clicks meant for the panel
  landed in the owner's other windows and opened a stray browser tab.

## Files

- `references/hastore.md` — the store's connection, batching, commands, HTTP helpers and alert routing, with code.
- `references/sharing-with-tvos.md` — Platform.swift, guards, the Core-file pattern, project.yml.
- `references/build-and-install.md` — Package.swift, build.sh, Info.plist keys, signing, window vs menu bar,
  notifications that never appear, disk space and macOS shell gaps.
- `references/swiftui-pitfalls.md` — layering, hit testing, animation CPU, mouse and scrolling, maps, numbers.
- `references/3d-floor-plan.md` — tracing the layout, Blender models, light budgets, idle cost, RealityKit gotchas.
- `references/visual-assets.md` — cutouts on dark backgrounds, pre-scaled images, photoreal product models.
- `scripts/build.sh` — template build/install script (fill in names from `config.yaml`).
- `scripts/fixed-uuid.py` — pins LC_UUID so Local Network permission survives rebuilds.
