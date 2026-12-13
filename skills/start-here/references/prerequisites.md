# What each person sets up themselves

The kit and Claude can write every line of code, but native apps only reach your devices through accounts and tools
in your name. Set these up before building a surface; Claude can walk you through each, but can't do the sign-ups.

## Everyone

- [ ] **Backups to Google Drive, first.** The Home Assistant Google Drive Backup add-on installed and signed in,
      set to daily, a full backup taken today and visible in your Drive. Required before anything else: it's the
      starting copy you recover to (`ha-backend` skill, `references/backups.md`).
- [ ] **Home Assistant** 2026.12.1+ with admin access, ideally HA OS or Supervised.
- [ ] **ha-mcp** connected to Claude Code on the home-network address (`mcp-setup.md`).
- [ ] **Claude Code** installed; this plugin installed.
- [ ] **Git and a private GitHub repository** for your project. Recommended, not required: it's how you undo
      changes and keep track of what you built (`version-control.md`). Never commit secrets.
- [ ] **A way to see mockups before anything is built**: Claude Code artifacts (nothing to set up), or Google Stitch
      with its MCP server connected (`design-language` skill, `references/mockups-first.md`).
- [ ] **A dedicated HA account** for MCP (local-only admin) and one per kiosk screen (local-only, non-admin).

## Apple (iPhone, Watch, widgets, Mac, Apple TV)

- [ ] **A Mac** with the current **Xcode** from the App Store, opened once to install components.
- [ ] **Apple Developer Program** membership (paid, yearly) in your name or your family's. Needed to install on
      iPhone, Watch and Apple TV beyond a few days, for push notifications, app groups (widgets) and TestFlight.
- [ ] Your **Team ID** (developer account → Membership) for signing; keep it out of shared repositories.
- [ ] **Simulators:** Xcode → Settings → Components: the iOS, watchOS and tvOS simulator runtimes that match your
      devices. Create an iPhone, an Apple Watch paired to it, and an Apple TV 4K simulator.
- [ ] **Devices in developer mode:** iPhone and Watch: Settings → Privacy & Security → Developer Mode. Apple TV: pair
      it in Xcode (Window → Devices and Simulators) or with `xcrun devicectl manage pair` while the TV shows
      Settings → Remotes and Devices → Remote App and Devices.
- [ ] **xcodegen** (`brew install xcodegen`) for the Apple TV project.
- [ ] **Push:** an APNs key from the developer account (one key works for all your apps; store it safely).

## Expo (the phone and tablet app)

- [ ] **The official Expo plugin for Claude Code**, installed next to this kit. Required for the phone and tablet
      app: it carries Expo's own up-to-date skills (EAS Update, EAS Build and store submission, Expo Router,
      development builds, native modules, SDK upgrades).
      ```text
      /plugin install expo@claude-plugins-official
      ```
      For one project only: `claude plugin install expo@claude-plugins-official --scope project`.
- [ ] **Node.js** (current LTS) and the Expo CLI via `npx expo`.
- [ ] An **Expo account** and **EAS** (`npx eas-cli@latest login`) for cloud builds and over-the-air updates. Free
      tier for small use.
- [ ] A **development build** on each device (not Expo Go: background location, widgets and push need native code).

## Android (phone, wall tablet)

- [ ] **Android Studio** with the SDK, platform tools (`adb`) and an emulator image, or build in the cloud with EAS.
- [ ] **Developer options** on each device (tap Build number 7 times), then **USB debugging** and **Wireless
      debugging**. The wireless port changes every time debugging restarts.
- [ ] Play Store publishing isn't needed: install your own builds directly (APK) or through an internal test track.
- [ ] **Firebase project** with Cloud Messaging for push to Android (its config file stays out of shared repos).

## Optional pieces

- [ ] A **home server** that runs containers (TrueNAS SCALE, Docker host) for the go2rtc relay, faces and packages.
- [ ] A **vision API key** (e.g. Gemini) for package checks.
- [ ] **Tesla developer account** and the Tesla Fleet integration in HA for the car features.
- [ ] **Nabu Casa** if you want the apps to work away from home.

Once a surface's boxes are ticked, tell Claude "set up the <surface> app" and it will take it from there with that
surface's skill.
