---
name: start-here
description: This skill should be used first, when someone wants to build their own apps or screens on top of a Home Assistant they already run — "what can I build with my Home Assistant", "set up the kit", "connect Claude to my Home Assistant", "inventory my house". It connects Claude Code to Home Assistant through the ha-mcp server, takes a read-only inventory of integrations, devices and entities, and reports which of this kit's features the house can support now, what each other feature is missing, and where to start.
---

# Start here: connect, inventory, recommend, tailor

Every house is different, so the kit doesn't hand out a fixed app. It connects to the house, learns what's there,
and builds for it one confirmed step at a time. Four steps, in order; don't build anything until the person has seen
the report and picked what they want.

Three principles run through every step and every skill:

- **Home Assistant is the source of truth.** Facts and rules live in HA as entities, helpers and scripts; the apps
  display and control. (`ha-backend`)
- **Home Assistant is the sign-in and the source of roles.** Each person signs in with their own HA account; admin,
  member and kiosk come from HA. No app user database. (`references/identity-and-roles.md`)
- **Drift stays near zero.** Shared code where platforms allow, one entity list per codebase, every change rolled to
  every surface that shows it, and a drift check. (`references/drift.md`)

## First: a backup they can recover to

Before the plugin's first change, before MCP setup if they haven't done it, ask whether Home Assistant backs up
automatically to Google Drive (or another place off the machine), and when the last backup was. If not:

1. Have them install the Home Assistant Google Drive Backup add-on, sign in to Google and set it to daily.
2. Have them take a full backup now and confirm it appears in their Drive.
3. Note its date. That is the starting copy: the state to return to if anything in this project goes wrong.

Don't start building until that exists. Once MCP is connected, check it yourself (`sensor.backup_state`, or list
backups) at the start of each session that changes Home Assistant. Details: `ha-backend` skill,
`references/backups.md`.

Also recommend, without requiring it, that the project lives in git with a private GitHub repository
(`references/version-control.md`).

## 1. Connect Claude Code to Home Assistant (MCP)

The MCP server is what makes everything else easy: Claude reads and changes Home Assistant directly instead of
through SSH scripts. Use **ha-mcp** (github.com/homeassistant-ai/ha-mcp). Read `references/mcp-setup.md` for the steps;
the short version:

- Home Assistant 2026.12.1 or newer: install the **HA-MCP** integration from Settings → Marketplace, restart, add the
  **HA-MCP Server** entry. On HA OS / Supervised, the ha-mcp **app (add-on)** is the alternative. Run only one.
- Have it act as a **dedicated admin account, local access only**, not the person's own login.
- Turn on **Local network** access and leave remote access off unless they need Claude away from home.
- Add it to Claude Code at user scope with the **home-network address**:
  `claude mcp add --transport http -s user home-assistant http://<ha-ip>:<port>/private_<secret>`.
  Not a public hostname: when the router's port forward was closed (rightly — an open MCP port was flagged as a
  security risk), every MCP call through the public name timed out while the server ran fine at home.
- For the inventory, prefer the **read-only** URL (`.../private_<secret>/readonly`): nothing in step 2 should be
  able to change the house.
- The URL is a password. Never print it, paste it into chat, or commit it.

Verify before going on: call `ha_get_overview` with `fields=["system_info"]`. If calls time out, check the address
the client uses before blaming the server (`nc -z <host> <port>` from the same machine), and check HA's REST API
before calling HA down. A restart of HA drops the MCP session; reconnect with `/mcp` (`references/mcp-setup.md`).

No MCP possible (Container/Core installs without the integration, or the person declines)? Use the fallback in
step 2.

## 2. Inventory (read only)

With MCP, gather these (small responses first; projections keep them cheap):

| Need | Tool call |
|---|---|
| Version, install type, location, time zone | `ha_get_overview(fields=["system_info"])` |
| Entity counts per domain | `ha_get_overview(fields=["domain_stats"])` |
| Integrations | `ha_get_integration(limit=200)` (page with `offset`) |
| Floors and areas | `ha_list_floors_areas(area_fields=["area_id","name","floor_id"])` |
| Specific kinds (cameras, locks, garage covers, climate, people, trackers, weather, calendars, media players) | `ha_search` with a domain filter, or `ha_get_overview(domains=[...], detail_level="standard")` |
| Apps (add-ons) | `ha_get_app(source="installed")` (HA OS / Supervised only) |
| Energy dashboard | `ha_manage_energy_prefs` (get) |
| HACS repositories | `ha_get_hacs_info` |

Without MCP: `scripts/collect.sh ssh <ssh-target>` (through the Advanced SSH & Web Terminal add-on) or
`HA_TOKEN=... scripts/collect.sh url ws://<ha>:8123/api/websocket`, then `python3 scripts/analyze.py`. It writes
the same report.

Keep everything gathered **out of any repository**: it lists devices, people and places. The scripts write to
`~/.ha-dashboard-kit/` (mode 700).

## 3. Report: what you can build

Match the inventory against `references/catalog.json` (features, the kit skill that builds each, and what each
needs). `scripts/analyze.py` does this for the script path; with MCP, apply the same rules yourself. Write
`~/.ha-dashboard-kit/report.md` and show it:

1. **Ready now:** features whose needs are all met, each with the skill to use and the entities it would use
   (counts and two or three example ids, not full lists).
2. **One step away:** features missing one thing, with that thing ("add the UniFi Protect integration for event
   playback").
3. **Not yet:** the rest, one line each.
4. **Before building:** setup gaps that affect several features (no SSH add-on for YAML packages, no recorder
   history, no mobile_app devices yet, HA older than a skill needs).
5. **Suggested order:** usually `ha-backend` conventions first, then the phone app with the house's most-used
   controls, then cameras, then the other surfaces.

Then draft `~/.ha-dashboard-kit/config.local.yaml` from what was found (`templates/config.example.yaml` is the shape):
people, the front-door lock, garage covers, thermostat, a mode helper if one exists, weather, cameras (prefer each
camera's high-resolution entity). Mark guesses with `# check`.

## 4. Tailor and build, one feature at a time

Ask which features they want. Before the first native app, walk them through `references/prerequisites.md`: each
person sets up their own Apple developer account, Android developer options, simulators and device pairing; Claude
can guide but can't sign up for them.

If they want the phone, tablet, watch or widgets, check the official Expo plugin is installed
(`/plugin install expo@claude-plugins-official`) and ask for it if not: those apps are written with Expo, and its
plugin holds the current Expo and EAS skills this kit relies on.

Every visible thing is mocked up and approved before it is built, in Google Stitch or as a Claude Code artifact
(`design-language` skill, `references/mockups-first.md`). Hold to that even when the person is in a hurry.

Then follow `references/tailor-plan.md` for each feature: look at the real entities, research the integrations
involved (current docs, installed versions), decide what HA publishes, propose and wait, build HA first, build each
surface with its skill, verify every surface, run `scripts/drift_check.py`, and record what was learned. Never press
real controls while exploring (`verify-on-device`).
