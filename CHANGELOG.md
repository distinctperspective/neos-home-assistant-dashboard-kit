# Changelog

## 0.9.0 — 2026-12-13

- The official Expo plugin for Claude Code (`expo@claude-plugins-official`) is now a stated requirement for the
  phone, tablet, watch and widgets, with how it and this kit divide the work. Tested next to version 1.13.9.

## 0.8.3 — 2026-12-13

- Fixed the `apple-swift-shared` skill's header, which didn't parse (its description ran over three lines), so the
  skill loaded with no name or description. Added author and marketplace details.

## 0.8.2 — 2026-12-13

- Corrected: Stitch was used in the source project, in the browser. Only its MCP connection is untested. Using
  Stitch in the browser and handing Claude the design is now a documented third route.

## 0.8.1 — 2026-12-13

- Stitch setup now follows Google's own setup page: API key or OAuth, the exact Claude Code command, the MCP tools,
  and a design system made from the kit's tokens before any screen is generated.

## 0.8.0 — 2026-12-13

- **Mockups first, enforced.** Nothing visible is built until a mockup made in Google Stitch or as a Claude Code
  artifact has been approved: `design-language/references/mockups-first.md`, a gate in every surface skill, the
  tailoring loop, the project template and the README.
- Backups: how to announce them (one status sensor with its own clock, only the add-on's scheduled backups, admin
  only, a warning on every surface) and how to test that safely.
- Version control: never stash or reset over uncommitted work unasked.

## 0.7.0 — 2026-12-13

A pass over the source project's change log (435 app-update messages, the git history, and the notes on 86 Home
Assistant automations and scripts) for lessons the kit had missed.

- Automations: an `off` condition is false while a sensor is unavailable, three ways through a must-pass gate,
  grace periods anchored to one light, `for:` timers and unavailable, one owner per light per mode, hung cloud calls
  and automation modes, turning off an unavailable light, `continue_on_error` in routines, a dusk and dawn rule.
- Presence and locks: mmWave zone dwell, radar lag, the single arrive/leave judge and its send-anyway timeout,
  reading how a lock was operated.
- Alerts: empty recipient lists, the timeline event before mutes, forecast warnings once per episode, a camera
  picture on a push, the failover alert after the switch.
- Members can't fire events (use scripts), event entities and the doorbell ring event, doorbell screen texts,
  street-facing cameras, pending updates in the apps, weather where the phone is.
- Backups are now the first setup step and a requirement: `ha-backend/references/backups.md`, a "Back up first"
  README section, the prerequisites checklist, the `start-here` skill and a setup check in the inventory.
- Git and GitHub recommended (not required): `start-here/references/version-control.md` and a README section.
- Trimming: `ha-backend/references/trimming-home-assistant.md` and "The last step: trim the bloat" in the README:
  remove what the new front end made unnecessary, last and slowly.
- Corrected stale numbers: face-result wait (20 s), door timeouts (lock 15 s, garage 30 s), car reconnect timings,
  the unlock score for 5+ frames, Goodnight's include label, and a removed "just got up" rule.

## 0.6.2 — 2026-12-13

- README: a "Support this project" section with the donation link and QR code, and "Why I made this".

## 0.6.1 — 2026-12-13

- The photo warning now names what has a live-face check and what doesn't: UniFi Access Face Unlock (Secure or Most
  Secure) does; UniFi Protect's camera face recognition has none documented.

## 0.6.0 — 2026-12-13

- New skill `garage-auto-open`: the ways to detect an arrival compared, the four-signal combination that worked, the
  automation, safety rules, and a table for "it didn't open".
- `server-services`: `face-unlock-setup.md`, a step-by-step path from a doorbell camera to face unlock, with a
  warning that a photo fools face matching unless the camera does its own live-face check, and a photo test to run
  with the owner.
- `expo-phone-tablet`: `tracking-and-battery.md`, the battery budget for location tracking: what costs power, where
  to spend it, the savings that backfired, and a command that counts a day of updates per phone.
- README: the two automatic-opening features, their limits and the photo warning under Limitations and Security.
- Fixed a broken row in the `expo-phone-tablet` skill's reference table.

## 0.5.1 — 2026-12-13

- README opens with what the kit is and is not: it builds your own native apps with fully custom dashboards; it is not
  a Home Assistant plugin, add-on, integration or card pack.

## 0.5.0 — 2026-12-13

- Renamed to **NEOs Home Assistant Dashboard Kit**: repository `neos-home-assistant-dashboard-kit`, plugin
  `neos-home-assistant-dashboard`. The inventory now writes to `~/.ha-dashboard-kit/`. If you installed under the old
  name, remove the old marketplace and add the new one.

## 0.4.1 — 2026-12-13

- 36 screenshots (Apple TV, iPhone, Android wall tablet, Mac, Apple Watch) in `docs/screenshots/`, taken in demo mode
  and audited before commit: text read by OCR and checked like any other file, every map looked at by eye.
- `scripts/scrub-check.sh` now reads the text inside images.

## 0.4.0 — 2026-12-13

- New `design-language` skill: the visual language across surfaces, after the Tesla app — color tokens, gradients,
  type scale, panels, components, per-surface rules and the drift already found between surfaces.
- `expo-phone-tablet`: demo mode for shareable screenshots, and the ways it leaked or broke things.

## 0.3.0 — 2026-12-13

- Lessons learned baked in: the full build history (about 3,000 owner messages over six weeks) was mined for
  everything that went wrong or was corrected, giving 355 lessons. After merging duplicates and dropping trivia, about
  330 rules went into the skills, each with the failure behind it. Where a later fix contradicted earlier advice, the
  later one won.
- `templates/CLAUDE.md` grew a full "How to work" section: answering questions before building, scope, facts and
  causes, working with people at a device, and more.
- New references: `ha-backend` automations, alerts and timeline, devices and integrations; `expo-phone-tablet` dev
  loop and UI behavior; `cameras-protect` setup and health; `apple-swift-shared` 3D floor plan and visual assets.
- `verify-on-device`: safe faking of states, testing unwatched behavior, not driving a device someone is using.
- `start-here`: MCP timeouts vs. Home Assistant being down; restarts drop the MCP session.

## 0.2.0 — 2026-12-13

- New `start-here` skill: connect Claude Code with ha-mcp (home-network address, dedicated local-only account,
  read-only URL for exploring), inventory a running Home Assistant, report what can be built, draft a config.
  Script fallback (`collect.sh` over SSH or a token, `analyze.py`) tested against a live Home Assistant 2026.12.2.
- `start-here` also covers: tailoring the build to each house step by step (`tailor-plan.md`), Home Assistant as
  sign-in and role provider (`identity-and-roles.md`), keeping surfaces in step — feature drift as well as code drift,
  with a feature matrix (`templates/FEATURES.md`) where every gap needs a reason or a role, plus look drift (same
  feature, same look everywhere; only layout adapts to the screen, checked side by side) (`drift.md` +
  `drift_check.py`, tried on a real four-surface project), and the accounts and simulators each person sets up (`prerequisites.md`).
- README rewritten: how it works, requirements, getting started, versions tested, limitations, security, privacy,
  costs, safety and liability, troubleshooting. Added LICENSE (MIT), SECURITY.md, this changelog.
- `tesla`: the update-install script now matches the working one (`stop` with a templated error message).

## 0.1.0 — 2026-12-13

- First release: `ha-backend`, `expo-phone-tablet`, `watch-widgets`, `apple-swift-shared`, `appletv-app`,
  `cameras-protect`, `server-services`, `tesla`, `verify-on-device`; style guide, CLAUDE.md template, example config,
  pre-commit scrub check.
