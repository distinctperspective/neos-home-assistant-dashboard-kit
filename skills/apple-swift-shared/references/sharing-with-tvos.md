# Sharing the Mac app's Swift with an Apple TV app

The TV app is its own xcodegen project, but a handful of its sources are the Mac package's files, referenced by path.
One edit changes both apps. The TV's screens, remote handling, video and install are in the `appletv-app` skill.

## Platform.swift

```swift
#if os(macOS)
import AppKit
typealias PlatformImage = NSImage
@MainActor var deviceName: String { (Host.current().localizedName ?? "Mac") + " · Mac app" }
#else
import UIKit
typealias PlatformImage = UIImage
extension UIImage {
  convenience init?(contentsOf url: URL) { self.init(contentsOfFile: url.path) }   // NSImage has this; UIImage doesn't
}
@MainActor var deviceName: String { UIDevice.current.name + " · Apple TV app" }
#endif

import SwiftUI
extension Image {
  init(platform img: PlatformImage) {
    #if os(macOS)
    self.init(nsImage: img)
    #else
    self.init(uiImage: img)
    #endif
  }
}
```

Every shared file says `PlatformImage` and `Image(platform:)`; none imports AppKit or UIKit itself.

## Guards inside shared files

Use `#if os(macOS)` for code that only makes sense on the Mac, inside the shared file, rather than splitting the
file. Examples that needed it:

- Subscriptions to admin-only or Mac-only custom events (desktop alerts, "lock this Mac"). The TV signs in as a
  non-admin, local-only HA user, and a refused subscription must not fail sign-in.
- The log file path (`~/Library/Logs/...` on the Mac, the temporary directory on tvOS: `homeDirectoryForCurrentUser`
  doesn't exist there).
- `#if os(tvOS)` in the URL picker: always the home URL, because the TV's user is refused by the cloud. A slow first
  answer after launch otherwise fell back to the cloud and showed "didn't accept that token".

Watch for APIs that are platform-only in subtle ways: `INSendMessageIntent.setImage(_:forParameterNamed:)` exists on
iOS but not macOS, `Host` is macOS-only, `NSWorkspace` and `NSApp` are AppKit.

## The Core-file pattern

Views stay in their own files. Data types and logic the TV needs move to a view-free file that both targets compile:

| Shared file | What moved there | Pulled along with it |
| --- | --- | --- |
| `Shared.swift` | state words and tones (`describe`, `tone`), weather words and icon names, generator status, lights-on count, Goodnight's status (read from HA's sensor) and the call to HA's script | `HAStore.lights(of:)` (Goodnight needs it), `parseISODate`, `String.nilIfEmpty` |
| `FamilyCore.swift` | `Person`, a person's freshest GPS fix, time at the current place, travel mode (walk/drive/fly), `SpotName` (reverse-geocoded spot names) | `shortDuration`, `parseISODate` (for "since"), `nilIfEmpty` (SpotName's city line) |
| `CameraEventsCore.swift` | Protect event parsing, the event store, clip download, the delivery-event rule | `isForMe` (alert names on events), `parseISODate` |
| `Config.swift` | URLs, entity ids, rooms | `Room` |
| `Theme.swift` | color tokens, `Icon`, `MDI`, `card()`, `Plain` button style, `ago` / `duration` | `resourceURL`, `PlatformImage` |

The rule that made this work: when the TV build says "cannot find X in scope", **move** X into a shared file (or the
Core file it belongs with), delete the original, and leave a one-line comment saying where it came from
("moved from Screens/CalendarScreen.swift"). Duplicating X in the TV target compiles today and drifts next week.

Keep the moved code free of view types where possible. Types like `Color` are fine (SwiftUI is on both); `NSColor`,
`NSView`, window or menu code is not.

For the Protect clip download inside `CameraEventsCore` (why clips are downloaded before playing), see the
`cameras-protect` skill.

## project.yml

```yaml
name: HomeTV
options:
  bundleIdPrefix: com.example
  deploymentTarget:
    tvOS: "17.0"
targets:
  HomeTV:
    type: application
    platform: tvOS
    sources:
      - path: Sources
      - path: ../mac/Sources/HomeMac/Platform.swift
      - path: ../mac/Sources/HomeMac/HAStore.swift
      - path: ../mac/Sources/HomeMac/Theme.swift
      - path: ../mac/Sources/HomeMac/Config.swift
      - path: ../mac/Sources/HomeMac/Shared.swift
      - path: ../mac/Sources/HomeMac/FamilyCore.swift
      - path: ../mac/Sources/HomeMac/CameraEventsCore.swift
      - path: ../mac/Sources/HomeMac/Resources/MaterialCommunityIcons.ttf
        buildPhase: resources
      - path: ../mac/Sources/HomeMac/Resources/mdi-glyphmap.json
        buildPhase: resources
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: com.example.home.tv
        DEVELOPMENT_TEAM: <from config.yaml>
        CODE_SIGN_STYLE: Automatic
    info:
      path: Info.plist
      properties:
        UIAppFonts: [MaterialCommunityIcons.ttf]
        NSAppTransportSecurity: { NSAllowsLocalNetworking: true }
```

- List files one by one. Pointing `sources` at the whole Mac folder pulls in AppKit views and the build fails in
  dozens of places.
- Resources the shared code loads by name (font, glyph map, photos) must be listed too, under
  `buildPhase: resources`, or `Bundle.main.url(forResource:)` returns nil on the TV only.
- Git-ignore `*.xcodeproj` and `Info.plist` in `tv/` (both generated) and any secrets file.
- After adding or removing a shared file: `cd tv && xcodegen`, then build.

## Build both, every time

```sh
cd mac && ./build.sh
cd ../tv && xcodegen && xcodebuild -project HomeTV.xcodeproj -scheme HomeTV \
  -destination "generic/platform=tvOS Simulator" -derivedDataPath build build
```

Do this after any edit to a shared file, even one that looks Mac-only. The tvOS compiler is the only check that the
guards and the moved helpers are right.
