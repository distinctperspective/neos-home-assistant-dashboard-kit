# Changelog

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
