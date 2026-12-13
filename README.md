# Home Assistant apps kit

Claude Code skills for building your own Home Assistant front ends on **iOS, Android, macOS and Apple TV** — and the
Home Assistant side that makes them simple. Distilled from building one: every rule carries the failure that taught
it.

## Skills

| Skill | Use it for |
|---|---|
| `ha-backend` | The foundation: HA decides, apps display. Packages, template sensors, scripts, the mobile_app channel, recorder and websocket access, safe YAML changes. References for network, locks & presence, energy, weather, calendars, remote access, house modes. |
| `expo-phone-tablet` | The Expo / React Native app for iPhone, Android phones and an Android kiosk tablet: OTA and runtime fingerprints, background location, push, charging status, design conventions. |
| `watch-widgets` | Apple Watch and iOS widgets / App Intents alongside the Expo app. |
| `apple-swift-shared` | A native macOS menu-bar app in SwiftUI whose code is shared with the Apple TV app. |
| `appletv-app` | The tvOS app: remote and focus, live HLS cameras, picture in picture, keeping the screen on, pages and layouts, installing and testing. |
| `cameras-protect` | UniFi Protect cameras: low-latency live video, events and clips, playback clocks, talk-back, package checks. |
| `server-services` | Companion services on a home server: face recognition, package detection, a go2rtc relay, server health. |
| `tesla` | A Tesla and its Wall Connector: local "home" detection, charging display, software updates from the apps. |
| `verify-on-device` | Checking each surface for real before saying it works. |

Start with `ha-backend`; it sets the rule the others build on.

## Install

```bash
# in Claude Code
/plugin marketplace add distinctperspective/home-assistant-apps-kit
/plugin install home-assistant-apps
```

Then copy `templates/CLAUDE.md` into your project and `templates/config.example.yaml` to `config.local.yaml`
(git-ignored) with your own entity ids.

## Contributing

Read `docs/STYLE.md`. Run `scripts/install-hooks.sh` once: a pre-commit check blocks anything identifying or secret
(IPs, tokens, emails, VINs, device ids, and the words in your own git-ignored `.scrub-denylist`).
