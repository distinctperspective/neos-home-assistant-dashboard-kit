---
name: appletv-app
description: This skill should be used when building or changing a native tvOS (Apple TV) app that shows Home Assistant — live cameras, a house status band, quick actions, a family map — driven by the Siri Remote. It covers project setup with xcodegen, sharing Swift code with a macOS app, remote navigation and focus, live HLS video, picture in picture, keeping the screen awake, installing on a real Apple TV with devicectl, and testing in the tvOS simulator.
---

# Apple TV app for Home Assistant

A SwiftUI tvOS app that turns a TV into a house dashboard: cameras live, status underneath, swipe between pages, act with
confirmation. Display only: every fact comes from Home Assistant (see the `ha-backend` skill); the TV formats and calls
services.

> **Mockups first.** Before building or restyling any screen here, make a mockup in Google Stitch or as a Claude Code
> artifact and get the owner's yes (`design-language` skill, `references/mockups-first.md`).

## Project

- Generate the Xcode project with **xcodegen** from `tv/project.yml`; never hand-edit the `.xcodeproj` (git-ignore it).
  Run `xcodegen` after adding any file.
- **Share the Mac app's Swift files by path** (`- path: ../mac/Sources/App/HAStore.swift` in `sources`) instead of
  copying them. Keep view-free logic in shared files and guard Mac-only code with `#if os(macOS)`. After editing a
  shared file, build both apps. See the `apple-swift-shared` skill for how to split code so it compiles on both.
- Secrets (HA long-lived token for a dedicated, **non-admin, local-only** HA user; relay password) go in a git-ignored
  `TVSecrets.swift`. Why non-admin: the TV only displays and calls a few services; a token on a living-room box
  shouldn't be able to change HA. Why local-only: the TV never leaves home; with remote access allowed it fell back to
  the cloud URL and failed sign-in ("didn't accept the token").
- Skip admin-only websocket subscriptions on tvOS (`#if os(macOS)`), or HA logs errors on every connect.
- Retry sign-in every 10 s while signed out: a TV boots before the network and nobody will press anything.
- Info.plist via xcodegen `info.properties`: `UIUserInterfaceStyle: Dark`, `UIAppFonts` for an icon font,
  `UIBackgroundModes: [audio]` (picture in picture), `NSAppTransportSecurity` local networking + arbitrary loads
  (plain-HTTP HA and relay on the LAN).

## Remote navigation (the part that bites)

Read `references/remote-and-focus.md` before touching input. The essentials:

- Make the whole page **one `Button` with a style that draws nothing**, and put `.onMoveCommand`, `.onExitCommand`,
  `.onPlayPauseCommand` on it. Why: a plain `.focusable()` view gets moves but Select (click) never arrives.
- Keep everything else **unfocusable**. A SwiftUI `Map` is focusable on tvOS and silently takes the remote: up/down
  stopped working on the family page until the map got `.disabled(true)` + `.focusable(false)`.
- Pages: left/right moves through pages and wraps; nothing advances on its own (a TV someone is watching shouldn't
  change under them). Back returns to the home page; on the home page pass `nil` to `onExitCommand` so Back leaves the
  app as tvOS expects. Decide what Back does **at press time** inside the closure: a value computed in `body` goes
  stale when state that the pager doesn't observe changes (a clip starting in a child view).
- Up/down are **contextual**: on the camera grid, down raises a row of quick actions; on a camera page, down raises its
  events; on the family page, up/down pick a person. Swipe **down to go down** into a row and **up to come back** — the
  first version had it the other way and felt reversed.
- While a row is up, left/right move within the row instead of paging. Auto-hide a raised row after 60 s without a
  press (but never while a confirmation alert is open).
- Anything that acts on the house (garage, lock, a "goodnight" routine) asks first with `.alert`, naming the action
  ("Unlock the Front Door?"), with the dangerous choice marked `.destructive`.

## Live video

Use the `cameras-protect` skill for camera sources, relays and Protect events. TV-specific rules:

- tvOS has no web view, so no WebRTC: play **HLS** with `AVPlayer` in a `UIViewRepresentable` whose `layerClass` is
  `AVPlayerLayer`.
- Never hide the player layer: tvOS won't play a hidden one. Draw the camera's still **over** the video and fade it
  out when `timeControlStatus == .playing`.
- Show a clear **NOT LIVE · LOADING** state until the player is really playing (and when it stalls), a **LIVE** pill
  when it is, and **PLAYBACK** with a running clock on a recorded clip. A still was mistaken for live video.
- Only the page on screen plays: each page builds its own players. Expect a second or two of loading after every page
  change; keeping every stream open all the time is the alternative and costs bandwidth.
- Picture in picture: Play/Pause on a full-screen camera calls `AVPictureInPictureController` on that player's layer;
  needs `UIBackgroundModes: audio` and an `AVAudioSession` of `.playback` with `.mixWithOthers`. Keep the controller's
  owner alive while PiP is active and skip tearing down the player in `dismantleUIView` then. The tvOS **simulator does
  not support PiP**: test on the TV.

## Keeping the screen on

`UIApplication.shared.isIdleTimerDisabled = true` alone did **not** stop the Apple TV screen saver. Loop a tiny silent
black video (64 px, muted `AVQueuePlayer` + `AVPlayerLooper`, alpha 0.02, 4×4 pt) somewhere on screen; tvOS treats
playing video as activity. Re-apply on scene activation.

## Layout and look

- Pages are full screen: `.ignoresSafeArea()` on each page **and** on any container that animates between them. A
  sliding container clipped to the safe area cut every page's edges off.
- Page transitions: slide in from the side the remote moved toward (`.asymmetric` move + opacity, the outgoing page
  scaled to 0.94), spring ~0.55 s. Keep the slide direction in state set **before** changing the page.
- Text that changes animates (`.contentTransition(.numericText())`); a rolling clock rolls only the digits that
  change; seconds roll fast (50 ms) or they're distracting.
- Lists on a TV need a **steady order**. Sorting by "most recent report" reshuffled every few seconds and the
  highlighted row slid away. Key the selection to an **id**, not an index, and scroll to it after layout settles
  (scroll once, then again after any resize animation).
- Highlight the picked row with a **solid accent fill**, no glow and no grey. Don't scale the picked row inside a
  scroll view; the scroll edges clip its rounded corners. Fade the scroll's ends with a gradient `.mask`.
- A floating card over a map reads best frosted: `.ultraThinMaterial` + ~38% black, rounded 24, with margins all round.

More: `references/pages-and-layouts.md` (the page set that worked: camera grid + status band, family map with last
trip, per-camera pages with events).

## Build, install, test

Run the scripts in `scripts/` (read them first; they take the device id and paths as arguments):

- `scripts/sim-run.sh` — build for the simulator, install, launch with test arguments, screenshot.
- `scripts/tv-install.sh` — Release build signed with your team, install and launch on the paired Apple TV.

Pairing a real Apple TV the first time: put the TV in Settings → Remotes and Devices → Remote App and Devices, then
`xcrun devicectl manage pair --device <id>`; it prompts for the PIN the TV shows (run it in the background and feed the
PIN through a FIFO if your shell can't answer prompts). If signing fails with "No Accounts", open the project in Xcode
once and pick the team under Signing & Capabilities. Several devices can share a name; use the id that
`devicectl list devices` shows as connected.

Testing without a remote — see `references/simulator-testing.md`:

- Launch arguments become `UserDefaults` (`-tvPage 3`), so add test switches for anything a remote would trigger:
  open a page, raise a row, fake charging, play an event, step through pages.
- The simulator **does** accept remote presses as keyboard arrows via AppleScript
  (`key code 125/126/123/124` = down/up/left/right) — bring the Simulator app to the front before **each** press or
  they're dropped silently. Always confirm a press landed in the screenshot before concluding anything.
- Relaunching with `simctl launch --terminate-running-process` and screenshotting right away can catch the Apple TV
  home screen mid-launch; that is not a crash. Check `launchctl list` in the simulator before calling it one.
