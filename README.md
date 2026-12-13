# NEOs Home Assistant Dashboard Kit

**Build your own native apps for Home Assistant: 100% custom dashboards on every screen you own.** An iPhone and
Android app, an Android wall tablet, a macOS menu-bar app, an Apple TV app, an Apple Watch app and widgets — each one a
real app, written for your house, looking exactly the way you want.

⭐ **If this helps you, please hit the Star at the top of this page.** It's free, and it helps other people find the project.

☕ **If this helps you, please feel free to donate: [buymeacoffee.com/distinctperspective](https://buymeacoffee.com/distinctperspective)**

<a href="https://buymeacoffee.com/distinctperspective"><img src="docs/buymeacoffee-qr.png" width="140" alt="QR code for buymeacoffee.com/distinctperspective"></a>

## What this is, and what it is not

**This is not a Home Assistant plugin.** It isn't an add-on, an integration, a HACS card, a theme or a Lovelace
layout, and it doesn't set up or restyle dashboards inside Home Assistant. Nothing here goes into Home Assistant's
dashboard editor.

**This builds separate, native apps** that you own completely:

| | Home Assistant's dashboards and card packs | What this kit builds |
|---|---|---|
| What you get | Pages inside Home Assistant's web interface | Your own apps: iOS, Android, macOS, tvOS, watchOS |
| How far you can customize | Cards, themes and layouts within the dashboard system | Everything: every screen, control, animation and gesture is your code |
| Where it runs | In a browser or the Home Assistant app | Installed natively on each device, with widgets, a watch app, background location, push alerts, Siri Remote control |
| Who writes it | You arrange cards | Claude Code writes the apps with you, step by step, for your house |
| Home Assistant's role | Hosts the pages | Stays the brain: every fact, rule and sign-in lives there; the apps display and control |

So the kit is a set of **Claude Code skills**, not software you run. It's what Claude Code needs to know to build
*your* apps against *your* Home Assistant: the architecture, the order of operations, and above all the gotchas.
Every rule in it carries the failure that taught it, because those are what save you a week. You bring a running Home
Assistant, the developer accounts and a Mac; you end up with apps that exist nowhere else.

> **Use at your own risk.** This kit helps an AI agent read and change a live smart home, including locks, garage
> doors and alarms. Read [Safety and liability](#safety-and-liability) before you start.

---

## Why I made this

I love Home Assistant. Nothing else lets you connect this much of a house and make it your own.

But year after year, the part I looked at every day got worse. The dashboards and the companion app felt more
bloated, slower and less reliable with every release. The customization I loved never went quite far enough, and the
further I pushed it, the more fragile it got: one more add-on, one more custom card, one more update that broke
something I had finished months ago. It got out of hand.

So I reined it all in. I stopped decorating someone else's interface and made my own apps. Home Assistant went back to
what it does best, being the brain of the house. My apps became its face: on my phone, the tablet on the wall, my Mac,
the TV and my watch. They're fast, they look and work exactly the way I want, and they only change when I change them.

When I showed people what I had been building, they asked me to help with theirs, or to write apps for their homes.
I've done that. But I don't want to give you a fish. I want to teach you how to fish.

Every house is different, so an app written for mine won't fit yours. What does carry over is everything I learned
getting there: what works, what breaks, and why. This kit is all of it, written down so that your Claude Code can
build for your house what I built for mine and for my customers'.

You can do this now.

— NEO

## Contents

- [What this is, and what it is not](#what-this-is-and-what-it-is-not)
- [Why I made this](#why-i-made-this)
- [Screenshots](#screenshots)
- [How it works](#how-it-works)
- [Principles](#principles)
- [What you can build](#what-you-can-build)
- [What you need](#what-you-need)
- [Getting started](#getting-started)
- [Mockups before anything is built](#mockups-before-anything-is-built)
- [Back up first](#back-up-first)
- [Keep your work in git and GitHub (recommended)](#keep-your-work-in-git-and-github-recommended)
- [The last step: trim the bloat](#the-last-step-trim-the-bloat)
- [The skills](#the-skills)
- [What it was built and tested on](#what-it-was-built-and-tested-on)
- [Limitations](#limitations)
- [Security](#security)
- [Privacy](#privacy)
- [Costs](#costs)
- [Safety and liability](#safety-and-liability)
- [Troubleshooting](#troubleshooting)
- [Updating the kit](#updating-the-kit)
- [Contributing](#contributing)
- [Support this project](#support-this-project)
- [License and acknowledgments](#license-and-acknowledgments)

---

## Screenshots

From the setup this kit came from, in demo mode (names, places, routes, calendars, providers and device names are stand-ins). [All 36 →](docs/screenshots/README.md)

<img src="docs/screenshots/apple-tv/01-home.jpg" width="100%" alt="Apple TV: six cameras over the status band">

<img src="docs/screenshots/iphone/02-family.jpg" width="24%" alt="iPhone: family map"> <img src="docs/screenshots/iphone/04-car.jpg" width="24%" alt="iPhone: car"> <img src="docs/screenshots/iphone/10-network.jpg" width="24%" alt="iPhone: internet"> <img src="docs/screenshots/iphone/09-energy.jpg" width="24%" alt="iPhone: energy">

<img src="docs/screenshots/android-tablet/01-home.jpg" width="49%" alt="Android wall tablet: the house"> <img src="docs/screenshots/mac/01-home.jpg" width="49%" alt="Mac app: home">

<img src="docs/screenshots/apple-tv/07-family.jpg" width="49%" alt="Apple TV: family map"> <img src="docs/screenshots/apple-tv/05-camera-events.jpg" width="49%" alt="Apple TV: camera events">

## How it works

```
                 ┌──────────────────────────────────────────────┐
                 │               Home Assistant                 │
                 │  decides: rules, schedules, who's home,      │
                 │  alerts, computed values published as        │
                 │  entities (template sensors, scripts)        │
                 └───────▲───────────────▲──────────────▲───────┘
           websocket +   │               │ mobile_app   │ MCP (ha-mcp)
           services      │               │ webhooks     │
   ┌──────────────┬──────┴───────┬───────┴──────┐   ┌───┴──────────────┐
   │ Phone/tablet │  Mac app     │  Apple TV    │   │   Claude Code    │
   │ (Expo)       │  (SwiftUI)   │  (SwiftUI)   │   │  + these skills  │
   │ watch/widgets│              │              │   │  builds & changes│
   └──────────────┴──────────────┴──────────────┘   │  all of the left │
        apps display and control; formatting only    └──────────────────┘
                 ▲
   go2rtc relay, face/package service on a home server (optional)
```

1. **Home Assistant decides, the apps display.** Every fact and rule lives in Home Assistant once, published as an
   entity. The apps only format states and call services, so five front ends never disagree and most changes need no
   app update. This one rule shapes everything else in the kit.
2. **Claude Code connects to Home Assistant through MCP** ([ha-mcp](https://github.com/homeassistant-ai/ha-mcp)), so
   it can read the house and make careful changes directly.
3. **The `start-here` skill inventories your house** and tells you which features you can build now, what the others
   need, and where to begin.
4. **Each surface has its own skill** with the conventions and pitfalls for that platform. They share code where the
   platforms allow (the Mac and Apple TV apps compile the same Swift files).

## Principles

The kit is opinionated about three things, because they're what kept five apps working as one:

1. **Home Assistant is the source of truth.** Every fact and rule lives in HA (template sensors, helpers, scripts,
   automations), described with its why. The apps only display and control. A rule written in an app is a rule
   written five times.
2. **Home Assistant is the identity and role provider.** People sign in to the apps with their own HA accounts
   (HA's OAuth login); admin, member and kiosk come from HA's users and people. No separate user database, no app
   passwords. Kiosk screens get a local-only, non-admin HA user.
3. **Drift stays near zero.** Drift is any difference between surfaces you didn't choose: a feature on the phone
   but not the Mac, a different colour or threshold, an entity id that changed in one app. A feature may be missing
   from a surface only **on purpose** (the TV has no keyboard) or **by role** (admin-only, from HA's user roles), and
   the reason is written in a feature matrix (`templates/FEATURES.md`). Shared code where platforms allow (Mac and
   Apple TV compile the same Swift; phone and tablet are one Expo app), one entity list per codebase, every change
   rolled to every surface, and a drift check that lists unexplained gaps and stale or out-of-step entity ids. A
   feature that's on several surfaces also **looks** the same on all of them: same colours, icons, words, order and
   states. Only the layout adapts to the screen (stacked on a small phone, a single item on a watch, larger on a TV),
   checked by comparing screenshots side by side.

And one way of working: **every house is different**, so the kit researches yours and builds with you one confirmed
step at a time, instead of handing you a fixed app.

## What you can build

Depending on what your house has (the inventory tells you):

| Feature | Surfaces | Needs in Home Assistant |
|---|---|---|
| Your own phone and tablet app | iPhone, Android | anything (lights at least) |
| Mac menu-bar panel | macOS | anything |
| Watch app and home-screen widgets | watchOS, iOS | anything |
| Apple TV dashboard: cameras, status band, quick actions, family map | tvOS | a camera |
| Live cameras about 2 s behind real time | all | cameras; a go2rtc relay for low latency |
| Camera events with clips and a running clock | all | UniFi Protect |
| Talk through the doorbell | phone, tablet | UniFi Protect doorbell + go2rtc |
| Who's at the door, package checks | alerts on all | cameras + a machine that runs containers |
| Face unlock at the front door (read the photo warning first) | door, alerts on all | the above + a lock + phone GPS presence |
| Garage opens as you drive home | door, alerts on all | a garage cover, a driveway camera, phone GPS, the car's Bluetooth |
| Locks and garage doors, always confirmed | all | a lock or garage cover |
| Goodnight routine with a preview | all | lights + a lock or garage |
| Family map, trips, phone battery and charging | all | people; the app's own background GPS |
| Thermostat, room temperatures and humidity | all | a climate entity |
| Weather from any NWS station | all | a weather entity (US) |
| Energy, water and gas cards | all | Energy dashboard sources |
| Tesla: charging, picture by state, updates from the apps | all | Tesla Fleet / Teslemetry / Tessie |
| Network status, new-device guard, internet failover | all | UniFi Network |
| Room presence | all | occupancy sensors |
| Home server health | all | TrueNAS / Proxmox / Unraid / Synology integration |

## What you need

**Minimum**

- **Automatic Home Assistant backups to Google Drive, and a fresh one taken before you start.** This is the first
  thing to set up and it is required: it's the starting copy you can recover to if anything goes wrong. See
  [Back up first](#back-up-first).
- **Home Assistant 2026.12.1 or newer** (for the HA-MCP integration). Home Assistant OS or Supervised is easiest:
  add-ons (SSH, ha-mcp app, go2rtc) need the Supervisor. Container and Core installs work through the uvx/Docker
  ha-mcp and a token, with more manual steps.
- **Claude Code** with a plan that can run long agentic sessions.
- **A Mac** for anything Apple (Xcode is macOS-only). Linux works for the Android app and Home Assistant work.
- **Admin access to your Home Assistant**, through a dedicated local-only account for the MCP server.

**Per surface**

| Surface | You also need |
|---|---|
| iPhone app, watch, widgets | The official Expo plugin for Claude Code, Apple Developer Program membership, Xcode, an Expo account (EAS Build / Update) |
| Android phone or tablet | The official Expo plugin for Claude Code, Android Studio (or EAS Build), a device with developer mode and wireless debugging |
| Mac app | Xcode command-line tools; signing identity for a stable install |
| Apple TV app | Xcode, xcodegen (`brew install xcodegen`), an Apple TV on the same network, Developer Program membership |
| Cameras about 2 s behind | a go2rtc relay (add-on or container) |
| Faces, packages, relay on a server | a machine that runs containers (TrueNAS SCALE, Docker host); a vision API key for package checks |
| Tesla | the Tesla Fleet integration set up in Home Assistant (developer account and key pairing) |

**Accounts and tools only you can set up.** Claude can write all the code and guide each step, but native apps
reach your devices through accounts in your name. Before building a surface, set up its prerequisites
([checklist](skills/start-here/references/prerequisites.md)): an Apple Developer Program membership, Xcode with the
iOS / watchOS / tvOS simulators, developer mode and pairing on each device, an Expo account for EAS, Android Studio
with developer options and wireless debugging on Android devices, and a Firebase project for Android push.

**Not supported:** Windows as the development machine (the scripts are POSIX shell and the Apple tooling is macOS-only),
Google TV / Android TV apps, and HomeKit as the data source.

## Getting started

1. **Set up backups to Google Drive and take a fresh one. Do this first.** Install the Home Assistant Google Drive
   Backup add-on, sign in to Google, set it to back up every day, take a full backup now, and check that it shows
   up in your Drive. That is your starting copy: whatever happens while you build, you can go back to it. See
   [Back up first](#back-up-first).
2. **Install the plugin in Claude Code**
   ```text
   /plugin marketplace add distinctperspective/neos-home-assistant-dashboard-kit
   /plugin install neos-home-assistant-dashboard
   ```
   For the phone, tablet, watch and widgets, also install Expo's official plugin. Expo is what the iPhone and
   Android apps are written with, and its plugin gives Claude the current Expo and EAS skills this kit builds on:
   ```text
   /plugin install expo@claude-plugins-official
   ```
3. **Connect Claude Code to Home Assistant with MCP.** Follow
   [`skills/start-here/references/mcp-setup.md`](skills/start-here/references/mcp-setup.md): install HA-MCP, make a
   local-only admin account for it, then
   ```bash
   claude mcp add --transport http -s user home-assistant "http://<ha-ip>:<port>/private_<secret>"
   ```
   Use the home-network address, not a public hostname, and never commit the URL: it is a password.
4. **Set up the prerequisites** for the surfaces you want
   ([checklist](skills/start-here/references/prerequisites.md)).
5. **Ask Claude: "What can I build with my Home Assistant?"** The `start-here` skill inventories the house (read
   only), writes `~/.ha-dashboard-kit/report.md` and a draft `~/.ha-dashboard-kit/config.local.yaml`, and walks you through the
   results.
6. **Copy [`templates/CLAUDE.md`](templates/CLAUDE.md) into your app project** and edit it. It holds the working rules
   the skills assume (Home Assistant decides, verify on the device, never press real controls to test). Recommended:
   put that project in git with a private GitHub repository ([why](#keep-your-work-in-git-and-github-recommended)).
7. **Pick a feature and build it together.** Claude researches your integrations, proposes what Home Assistant will
   publish, **shows you a mockup of every screen first** (in Google Stitch or as a Claude Code artifact) and waits
   for your OK, builds HA first, then each surface, verifies each one,
   and runs the drift check. Start with `ha-backend` conventions, then the phone app, then cameras and the rest.
8. **Last of all, trim Home Assistant.** See [The last step: trim the bloat](#the-last-step-trim-the-bloat).

No MCP? `start-here` has a fallback that collects the same inventory over SSH or a websocket token.

## Mockups before anything is built

The skills hold Claude to one design rule: nothing you can see gets built until you have looked at a mockup and
approved it. Mockups are made in one of two tools:

- **[Google Stitch](https://stitch.google.com)**: best for a new screen or a new look from a blank page. In my
  experience it does best at mobile design, Android especially. Use it
  yourself in the browser and hand Claude the design, which is how I used it, or connect it to Claude Code through
  its MCP server ([setup](https://stitch.google.com/docs/mcp/setup)) so Claude can drive it.
- **Claude Code artifacts**: a private page Claude publishes for you, drawn with your app's real colors and
  components. Nothing to set up.

It saves the most expensive loop in this kind of project: building a screen, installing it on five devices, and
then finding out it wasn't what you pictured.

Details: [`skills/design-language/references/mockups-first.md`](skills/design-language/references/mockups-first.md).

## Back up first

The very first thing to do, before the plugin, before MCP, before any change, is to set up automatic backups to
Google Drive and take a fresh one. That backup is your starting copy: a known-good house you can recover to.

I use the **Home Assistant Google Drive Backup** add-on: a backup every day, the last few kept in Home Assistant, two
months of them in Google Drive.

This is not optional. My Home Assistant has crashed for no reason I could find at least four or five times, and every
time that backup saved me: restore, and the whole house was back, automations and all. Building your own front end
makes Home Assistant more important, because every app you make depends on it.

- Keep the backups **off the machine**. A copy on the same disk dies with it.
- Set a **backup password** and keep it outside Home Assistant. A backup contains every token and password in your
  house.
- **Restore one** before you need to, so you know it works and how long it takes.
- Take a fresh one by hand before upgrades and before removing anything.

Details: [`skills/ha-backend/references/backups.md`](skills/ha-backend/references/backups.md).

## Keep your work in git and GitHub (recommended)

This isn't required, but it's a best practice worth starting on day one: keep your project in a git repository with
a private copy on GitHub.

- You can undo any change, and see exactly what changed between "it worked" and "it's broken".
- Every commit records what you built and why, so you can keep track of your projects months later.
- GitHub is a second copy of your code. A Home Assistant backup doesn't include your apps.
- Claude Code works with git directly: ask it to commit when a feature works on your device, and to use a branch
  for anything risky.

Keep the repository **private** and never commit tokens, passwords or the MCP URL.

Details: [`skills/start-here/references/version-control.md`](skills/start-here/references/version-control.md).

## The last step: trim the bloat

Once your new front ends are built and everything is working, the **last** thing to do (not the first) is to slowly
chip away at what Home Assistant no longer needs:

- dashboard cards, themes and extra dashboards, now that your apps are the front end;
- add-ons and community-store extras that Claude has replaced with something built for your house;
- integrations for things you no longer have, or that came in twice;
- automations, scenes and helpers nothing uses any more.

Home Assistant doesn't have to carry any of it now. Every piece you remove is one less thing to update and one less
thing that can break on the next release.

Do it slowly: a fresh backup first, one removal at a time, disable before you delete, and give it a normal day before
the next one. Doing it first is a mistake, because until your apps cover a screen, the old dashboard is the only way
to use it, and you can't tell what's truly unused until the new setup is real.

Details: [`skills/ha-backend/references/trimming-home-assistant.md`](skills/ha-backend/references/trimming-home-assistant.md).

## The skills

| Skill | What it covers |
|---|---|
| [`start-here`](skills/start-here/SKILL.md) | MCP setup, read-only inventory, the "what you can build" report, a drafted config, prerequisites, the step-by-step tailoring loop, HA sign-in and roles, drift control and the drift check. |
| [`ha-backend`](skills/ha-backend/SKILL.md) | The foundation: where logic lives, safe YAML changes (backup → check → reload), template sensors, command-line scripts, the mobile_app channel, websocket and recorder helpers. References: network, locks and presence, energy and utilities, weather, calendars, remote access, house modes. |
| [`expo-phone-tablet`](skills/expo-phone-tablet/SKILL.md) | The Expo app: OTA updates and runtime fingerprints, background location as a Life360 replacement, the battery budget for tracking and how to measure it, push, charging status, the kiosk tablet, design conventions; iOS and Android notes. |
| [`watch-widgets`](skills/watch-widgets/SKILL.md) | Watch app and widgets next to Expo: targets, sharing sign-in, timelines, guarded controls, testing. |
| [`apple-swift-shared`](skills/apple-swift-shared/SKILL.md) | The macOS app in SwiftUI and how to split code so the Apple TV app compiles the same files. |
| [`appletv-app`](skills/appletv-app/SKILL.md) | tvOS: remote and focus, live HLS cameras, picture in picture, keeping the screen on, pages and layouts, installing on a real Apple TV, simulator testing. |
| [`cameras-protect`](skills/cameras-protect/SKILL.md) | UniFi Protect: low-latency live video, events and clips, a correct playback clock, talk-back, package checks. |
| [`server-services`](skills/server-services/SKILL.md) | Services on a home server: face recognition and a step-by-step face-unlock setup, package detection, the go2rtc relay, server health. |
| [`garage-auto-open`](skills/garage-auto-open/SKILL.md) | Opening the garage as someone drives home: the ways to detect an arrival compared, the combination that worked, the automation, safety rules, testing without driving. |
| [`tesla`](skills/tesla/SKILL.md) | A Tesla and its Wall Connector: local "home" detection, charging display, software updates from the apps. |
| [`design-language`](skills/design-language/SKILL.md) | The look on every surface, after the Tesla app (phone and iPad): tokens and hex values, gradients (the dusky horizon glow), type, panels, components and what may differ per surface. |
| [`verify-on-device`](skills/verify-on-device/SKILL.md) | Checking every surface for real before calling something done. |

## What it was built and tested on

Distilled from one real household setup built over several months (late 2026). Versions at the time of writing:

| Piece | Version |
|---|---|
| Home Assistant Core / HA OS | 2026.12.2 / 18.4 (in a VM on TrueNAS SCALE 24.10) |
| ha-mcp | 9.5.0 |
| Expo SDK / React Native / Expo Router | 58 / 0.88 / 58 |
| macOS / Xcode / Swift | 26.4 / 26.6 / 6.3 |
| iOS / tvOS SDKs | 26.5 / 26.5 |
| Devices | recent iPhones (Pro Max sizes), a OnePlus Android phone, a Google Pixel Tablet as the wall kiosk, Apple TV 4K (3rd generation), Apple silicon Macs |
| Cameras | UniFi Protect (doorbell + five cameras), go2rtc relay on the home server |
| Car | Tesla via the Tesla Fleet integration, Tesla Wall Connector |

Other hardware and versions should work where the platform is the same, but **only the above was tested**. The
skills say "check this" where something came from documentation rather than a working setup.

## Limitations

- **One house's experience.** The skills generalize what worked here; your integrations, devices and network will
  differ. The inventory adapts the plan to your house, but expect to adjust.
- **The AI does the building.** Quality depends on the model, your plan, and how carefully you review its work.
  The skills reduce mistakes; they don't remove them.
- **Fast-moving platforms.** Expo, Home Assistant, ha-mcp and Apple's SDKs change every few months. The skills tell
  Claude to read current docs before using an API, but specific steps can go stale.
- **Apple distribution.** Building for iPhone, Watch and Apple TV means a paid Apple Developer account. Apps are for
  your own household (development, TestFlight or ad hoc), not the App Store.
- **Background location** depends on iOS and Android rules that change, and on each person keeping location set to
  "Always". Phones report less when they're asleep or in Low Power mode.
- **Phone charging status** updates when the phone sends a location or the app is open; neither OS wakes an app on
  plug-in.
- **Face recognition can be fooled by a photo.** The matching has no live-face check. It is fine for naming people in
  alerts; for a lock it needs a second fact a photo can't supply (the person's phone at home) or a door reader that
  does its own live-face check. UniFi Access Face Unlock has one at its Secure and Most Secure settings; UniFi
  Protect's face recognition on cameras has none documented. Neither was tested here: test yours with a photo.
- **Garage auto-open** was tuned on one driver, one car and one driveway. The distances and time windows are that
  house's; measure your own.
- **Low-latency cameras** need a relay; Home Assistant's own stream runs about 10 seconds behind.
- **US-centric pieces:** the weather script uses the US National Weather Service; some utility integrations are
  regional.
- **No Windows** development, no Android TV, no HomeKit.

## Security

- **The MCP URL is a password.** Anyone with it can control your house. Keep it in Claude Code's user config
  (`-s user`), never in a repository, chat, screenshot or issue.
- **Local network only.** Don't port-forward the MCP server, Home Assistant, the relay or any service. If you need
  access away from home, use Nabu Casa or a reverse proxy with sign-in. A network scan flagged an open MCP port in the
  setup this kit came from; closing it was the fix.
- **Dedicated, least-privilege accounts.** A local-only admin just for MCP; a non-admin, local-only user for kiosk
  screens like the Apple TV. Never your own login.
- **Automatic unlocking and opening are the riskiest things here.** Face unlock and garage auto-open let the house
  open itself. Each needs several fresh, independent facts, a per-person switch that is off by default, an alert to
  the household every time, and your own test (including holding a photo up to the door camera). Read
  `server-services` → `face-unlock-setup.md` and the `garage-auto-open` skill before turning either on.
- **Read-only first.** Use ha-mcp's `/readonly` URL for inventories and exploration.
- **Secrets stay out of code.** Tokens and passwords go in git-ignored files (`TVSecrets.swift`, `secrets.env`,
  `secrets.yaml`) or the OS keychain. The apps' sample code never embeds them.
- **Back up before changing.** Every Home Assistant file change is backed up first, checked, then reloaded. Restarts
  only with your OK.
- **Keep things updated:** Home Assistant, ha-mcp, add-ons, camera firmware and the apps.
- See [`SECURITY.md`](SECURITY.md) for reporting problems.

## Privacy

- The inventory lists your people, devices and places. It's written to `~/.ha-dashboard-kit/` (mode 700), outside every
  repository, and nothing in the kit sends it anywhere.
- When you use Claude Code, what Claude reads from your Home Assistant is sent to Anthropic as part of the
  conversation, under your plan's data terms. Use the read-only MCP URL when you only need to look.
- Family location stays in your Home Assistant (no Life360 or other cloud). Face recognition runs on your own
  server. Package checks send a camera snapshot to a vision API (Gemini) only after a delivery visit.
- This repository is scrubbed: a pre-commit check blocks IPs, tokens, keys, emails, VINs, MAC addresses, device ids
  and the words in your own git-ignored `.scrub-denylist`.

## Costs

| Item | Cost |
|---|---|
| Claude Code | your Anthropic plan; long build sessions use a lot of tokens |
| Apple Developer Program | yearly membership, needed for iPhone, Watch and Apple TV installs |
| Expo EAS | free tier covers small builds and updates; heavier use is paid |
| Nabu Casa | optional subscription for remote access |
| Tesla Fleet API | billed per call (wake, commands, some data); the skills avoid needless calls |
| Vision API for package checks | per image; the skills only call it after a delivery visit |
| Hardware | whatever you already have; a home server only for the optional services |

## Safety and liability

**This kit is provided "as is", without warranty of any kind. You use it entirely at your own risk.**

- It helps an AI agent change a live home: locks, garage doors, alarms, climate, lights, network equipment. Mistakes
  can lock people out, leave doors open, disable security, or cause property damage. **You are responsible for
  every change made to your home and devices.**
- Review what Claude proposes before approving it, especially anything that moves, unlocks or disables something.
- The skills tell Claude never to press real controls to test and to confirm actions on locks and garage doors, but
  instructions can be ignored or misapplied. Keep physical keys and manual overrides working.
- Don't rely on anything built with this kit for life safety (smoke, CO, medical, security monitoring). Use certified
  devices and services for that.
- Location, camera and presence features process personal data about the people in your home. Get their consent and
  follow the laws where you live.
- The authors and contributors aren't liable for any damage, loss, injury or claim arising from use of this kit or
  anything built with it. See [`LICENSE`](LICENSE).

Not affiliated with or endorsed by Home Assistant / Nabu Casa, Anthropic, Apple, Google, Expo, Ubiquiti, Tesla,
iXsystems or any other company named here. Product names are trademarks of their owners.

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| Home Assistant won't start, or broke after an upgrade | Restore the last backup first, then look for the cause on the working system (`ha-backend` → `backups.md`). |
| MCP calls time out | The client uses an address that no longer routes (often a public hostname after a port forward was closed). Test with `nc -z <host> <port>`; switch to the LAN address. |
| The app uses too much battery | Count a day of location updates per phone and compare with how many moved it (`expo-phone-tablet` → `tracking-and-battery.md`). |
| The garage didn't open on arrival | Read the automation's trace for the condition that failed; it is usually a stale phone fix or car-Bluetooth report (`garage-auto-open` → `automation.md`). |
| Face unlock greeted someone but didn't unlock | Their phone hadn't been marked home yet, or the lock was asleep (`server-services` → `face-unlock-setup.md`, step 8). |
| A phone "doesn't have" a new feature | OTA updates apply on the next app restart. Check which update the phone started on before debugging. |
| Every OTA update rejected by installed apps | The runtime fingerprint changed (often from editing the root `.gitignore`). See `expo-phone-tablet` → `references/ota.md`. |
| Apple TV remote stops working on a page | Something focusable (a map) took focus. Make it `.disabled(true)` and `.focusable(false)`. |
| Apple TV screen saver still starts | `isIdleTimerDisabled` isn't enough; loop a tiny silent video (`appletv-app`). |
| Camera shows a still, not video | The player isn't playing; check the NOT LIVE indicator and the relay (`cameras-protect`). |
| Weather shows no temperature | The station's latest report can be empty; fill from its recent reports (`ha-backend` → `weather.md`). |
| A reload made entities unavailable | Normal for a few seconds; check again before blaming the change. |

## Updating the kit

```text
/plugin marketplace update neos-home-assistant-dashboard-kit
```

Changes are listed in [`CHANGELOG.md`](CHANGELOG.md). Skills are versioned with the plugin
(`.claude-plugin/plugin.json`).

## Contributing

Read [`docs/STYLE.md`](docs/STYLE.md). Every rule needs its why; nothing identifying or secret goes in. Run
`scripts/install-hooks.sh` once so the pre-commit scrub check runs, and put the words specific to your own house
(names, places, device names) in `.scrub-denylist` — it's git-ignored, so the list itself never leaves your machine.

## Support this project

This kit is free. Two ways to say thanks:

**⭐ Star the project.** Hit the Star button at the top of this page. It costs nothing, and stars are how other
Home Assistant users find it.

**☕ Donate, if you'd like to:**

**[buymeacoffee.com/distinctperspective](https://buymeacoffee.com/distinctperspective)**

<a href="https://buymeacoffee.com/distinctperspective"><img src="docs/buymeacoffee-qr.png" width="180" alt="QR code for buymeacoffee.com/distinctperspective"></a>

Donations go toward developer accounts, test devices and the time spent testing on real hardware.

## License and acknowledgments

[MIT](LICENSE) — free to use and change, no warranty, no liability.

Built on [Home Assistant](https://www.home-assistant.io), [ha-mcp](https://github.com/homeassistant-ai/ha-mcp),
[Expo](https://expo.dev), [go2rtc](https://github.com/AlexxIT/go2rtc), and Claude Code.
