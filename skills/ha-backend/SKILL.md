---
name: ha-backend
description: This skill should be used when building or changing the Home Assistant side of a custom front end (phone, tablet, Mac, watch, widget or TV app): deciding whether logic belongs in HA or the app, writing YAML packages, template sensors, command_line sensors, shell_commands or custom_templates, creating automations through the config API, reading the recorder database, talking to HA's websocket or REST API over SSH, or registering a phone through the mobile_app integration. It also covers house-specific backends that were built this way: UniFi network guard and failover, locks and presence sensors, energy and utility meters, NWS weather, calendars, remote access and Goodnight/house modes. Use it too when the user says "back up Home Assistant", "restore a backup", "Google Drive backup", "clean up Home Assistant", "remove unused add-ons" or "HA is bloated".
---

# Home Assistant decides, the apps display and control

A house with several front ends (phone/tablet app, desktop tray app, watch, widgets, TV) on one Home Assistant
needs one place where the facts live. Anything worked out inside an app has to be written once per front end,
drifts between them, and needs an app release to change. So the backend is HA, and the apps are views.

## The rule

1. **HA decides and acts.** Rules, schedules, timers, thresholds, "who's home", "what happens next" and every
   automation run in HA, as automations, helpers or template sensors. If two front ends would need the same
   computed value, HA publishes it as an entity and the apps read it.
   Why: an app that re-derived the house-mode schedule from sun times (Night 75 minutes before sunset, Sleep after
   9 PM) had to be edited in every app whenever the automation changed.
2. **Apps display and control.** They read states and attributes, format them (labels, colors, layout, units,
   rounding) and call HA actions. Formatting may differ per platform. Facts and rules may not.
3. **Exceptions only for what needs the device itself**: background GPS, geofences computed on the phone, Face ID
   and slide-to-confirm, haptics, widget timelines, "is this phone plugged in". Write a comment next to that code
   saying why it lives there. Why: without the comment the next person "fixes" it by moving it, or copies the
   pattern for something that should be in HA.
4. **No hand-copied HA config in app code.** Don't mirror automation tables, times or entity lists HA already
   knows. If an app needs one, publish it from HA (for example a room schedule as `sensor.room_schedule` with a
   `rooms` attribute, built from a `custom_templates` macro). Why: a copied table is wrong the day someone edits
   the automation, and nothing tells you.

Before adding a feature, ask: is this a fact about the house (HA) or a way of showing it (app)? Thresholds,
"low battery is 30%", "the next tier starts in 412 gal", "which calendars are shared" are facts. Colors, "412 gal"
vs "0.4 kgal", which card it sits on, are presentation.

Three cases that look like app work and aren't:

- **Alert thresholds are helpers, and the apps color by the same number.** Why: apps showed a battery red at 20%
  while HA alerted only under 10%, so the owner saw red and nobody was told.
- **A source only the home LAN can reach** (a local controller API) is fetched by HA (command_line or rest sensor)
  and published. Why: an irrigation chart read from the controller at home and rebuilt from HA history away
  differed, and app-written caches went stale whenever nobody opened the screen at home.
- **A display choice that must match everywhere** (a unit like Wh/mi vs mi/kWh) is an `input_select`. Why: as a
  per-device setting, two screens showed the same number in different units (see `references/patterns.md`).

Put the user's own entity ids in `config.yaml` (see `templates/config.example.yaml`), never in the skill or in
app constants that duplicate HA.

## Where HA-side files live

- **YAML packages, `custom_templates` macros and the Python scripts they run** live in the app repo under
  `homeassistant/`, mirroring `/config` (`homeassistant/packages/x.yaml` = `/config/packages/x.yaml`). HA is the
  live copy; update the repo copy in the same change. Why: otherwise the only copy of a sensor's logic is on one
  box, and a restore from an old backup silently loses it.
- Load packages with `homeassistant: packages: !include_dir_named packages` in `configuration.yaml`.
- **Automations, scripts and helpers made in the UI or through the config API stay in HA's own storage.** Record
  why each is set up the way it is in its `description`. Why: storage objects have no comments, and the
  description is the only place the next editor will look.
- Each package starts with a comment block: what it publishes, the shape of every attribute, who reads it, and
  the date and request that started it. Why: the apps' authors read the package to learn the contract.

## Changing HA YAML

Follow this order every time:

1. **Back up the file on HA first**: `cp /config/packages/x.yaml /config/packages/x.yaml.bak-YYYYMMDD-tag`.
   Keep the suffix after `.yaml`, never `x.bak.yaml`. Why: `!include_dir_named` loads every `*.yaml` in the
   folder, so a backup ending in `.yaml` loads as a second package with duplicate entities.
2. Edit, then copy the same file into the repo's `homeassistant/` folder.
3. **Run a config check**: `ha core check` (SSH add-on). Why: a reload with a broken package drops every entity
   in it until fixed, and a restart with broken YAML can leave HA in safe mode.
4. **Use the matching reload, not a restart:**

   | Changed | Reload |
   |---|---|
   | `template:` in a package | `template.reload` |
   | a `custom_templates/*.jinja` macro | `homeassistant.reload_custom_templates`, then `template.reload` |
   | `homeassistant: customize:` | `homeassistant.reload_core_config`, then update the entity |
   | `command_line:` | `command_line.reload` |
   | `input_text:` / `input_boolean:` / `input_number:` in YAML | that domain's `.reload` |
   | `rest_command:` | `rest_command.reload` |
   | `shell_command:`, a new integration domain, `configuration.yaml` includes | restart |

5. **Restart only with the owner's OK.** Why: a restart drops every phone's websocket, stops add-ons that have no
   watchdog, and has crashed a third-party add-on that only failed at startup (it then needed a replacement fork).
   Say what needs the restart and wait.

## Automations through the config API

`POST /api/config/automation/config/<id>` **silently replaces** whatever automation has that id.

- **Never invent an id.** Read `/config/automations.yaml`, generate one from the current epoch in milliseconds,
  and confirm it is unused. Why: a made-up "round" id belonged to a live blueprint automation and replaced it
  until it was restored from that day's backup.
- Back up `/config/automations.yaml` before the save. Restoring otherwise means unpacking a full HA backup
  (`/backup/*.tar` → `homeassistant.tar.gz` → `data/automations.yaml`).
- Put the reason in `description`.

## Working on a live house

- **Before replacing or removing a device, search everything that references it, swap, then search again.** HA
  skips missing entities silently. Why: a bedtime scene kept targeting a removed light, so its replacement stayed
  on every night. Checklist in `references/devices-and-integrations.md`.
- **Create a new enable helper and turn it on before adding it as a condition.** Why: helpers start off, and a new
  "motion lights" switch would have silently disabled six automations.
- **A new alert goes only to the person who asked.** Why: charging alerts went to the whole family, and the owner
  had to say "only me" twice.
- **Say when you forced a test condition, and confirm it's back.** Why: a freeze line raised to 55° for a
  screenshot showed the owner "Lows under 55°".
- **Test on scratch ids, render templates instead of firing fake events.** Why: a one-row test import overwrote
  the first hour of three years of cost history; a fake doorbell event would write a false timeline entry.
- **A fix that stops data loss ships with a backfill** (see `references/patterns.md`).

## Diagnose before explaining

When something failed, read the evidence first: the entity's history, the automation trace, the HA log, the
debug events the apps fire. Never state a guessed cause as fact; if you must say something first, label it
unverified. Why: a confident wrong cause ("the app wasn't opened after the reinstall") cost the owner's trust and
sent them after the wrong fix; the real cause was in the app's debug events.

Evidence that settled real cases:

- **The logbook context.** A `user_id` means a person did it in an app; no context means it came from outside HA
  (the device, its own app, a wall switch). Why: a run blamed on a connection blip was the owner changing a
  setting, and a thermostat "off" came from its own app.
- **HA's log of what was actually requested.** Why: "the switch didn't work" was a tap on the other line's button.
- **The other sensors in the room**, before changing an automation. Why: a flapping garage light was a spider web
  on the camera lens.
- **Timestamps per leg** (trigger → decision → command → device confirms) before proposing a speedup. Why: 5 of
  8 seconds in a face unlock were the lock vendor's cloud.
- A dry run that only reached the "already done" branch tested nothing. Say so and run it once for real with the
  owner's OK.

When the owner asks "why", give the diagnosis and stop. Mention unrelated problems you notice and ask before
fixing them.

## Patterns that worked

Details, YAML and numbers are in `references/patterns.md`. In short:

- **Trigger-based template sensors publish computed lists as attributes.** State is a count or a timestamp;
  attributes carry the list the apps render. Trigger-based ones restore their attributes across restarts, so they
  can keep their own log (a generator's last 60 status changes) past the recorder's ~10 days.
- **command_line sensors run Python scripts** that print one JSON object. Each network call gets 3 tries; a failed
  run repeats the last good answer (up to a few hours old) with the reason in `error`. Why: one slow upstream call
  blanked the weather on every screen for 10 minutes.
- **Scripts that run a shell job**: `shell_command` with `response_variable` for JSON back, or, to avoid a restart,
  a request hand-off (`input_text` + a command_line sensor refreshed with `homeassistant.update_entity`).
- **16 KB attribute limit**: the recorder drops attributes over 16 KB. Split per person, or fetch big things on
  demand. The live state still has them; history does not.
- **Recorder SQLite, read-only**, for history beyond what the REST history API gives cheaply:
  `file:/config/home-assistant_v2.db?mode=ro`. See `scripts/recorder_query.py`.
- **Websocket from a stdlib helper over SSH** with `SUPERVISOR_TOKEN`: `scripts/ha_ws.py`.
- **REST inside the SSH add-on**: `http://supervisor/core/api` with `Authorization: Bearer $SUPERVISOR_TOKEN`.
- **Scripts running inside Core** (command_line, shell_command) cannot use Core's own `SUPERVISOR_TOKEN` on the
  websocket: the Supervisor proxy refuses it. Use a long-lived token kept in `secrets.yaml` and read at run time,
  against `ws://localhost:8123/api/websocket`. Never print it.

## The phone's channel: mobile_app

A custom app registers with HA's `mobile_app` integration exactly like the Companion app: `POST
/api/mobile_app/registrations` returns a `webhook_id`, and from then on the phone talks through
`POST /api/webhook/<webhook_id>` with no auth header: `update_location`, `register_sensor` /
`update_sensor_states` (for example a `binary_sensor` for "charging"), and `fire_event` for things only the phone
sees (geofence crossings, missed-point backlogs). **A 410 means the registration was deleted in HA**: forget it and
register again on the next run. Full payloads, the home-first send order and the gotchas are in
`references/mobile-app.md`. The app side (background tasks, permissions) belongs to the `expo-phone-tablet` skill.

## Running the helpers

Both scripts are stdlib-only Python and run inside the Advanced SSH & Web Terminal add-on (which has `python3`,
`SUPERVISOR_TOKEN` and `/config`). From a laptop, pipe them over SSH without copying:

```bash
ssh <ha-ssh> python3 - '{"type":"get_config"}' < scripts/ha_ws.py
ssh <ha-ssh> python3 - states sensor.example_temperature --hours 6 < scripts/recorder_query.py
```

`ha_ws.py` takes one or more JSON messages (ids are added for you) and prints each result. Use it for things REST
lacks: `config/entity_registry/list`, `recorder/import_statistics`, `recorder/statistics_during_period`, labels,
dashboards, HACS (`hacs/repositories/list`).

## References

Load only the one the task needs.

| File | Covers |
|---|---|
| `references/patterns.md` | template sensors, Jinja gotchas, command_line, request hand-off, shell_command, 16 KB and big lists, recorder schema, backfilling, chart downsampling, apps that edit HA objects, websocket/REST auth, webhook triggers, statistics import |
| `references/automations.md` | enable helpers, room-empty and occupancy rules, motion lights, "outside dark", cloud commands that fail or hang, scenes |
| `references/alerts-and-timeline.md` | who gets an alert, thresholds, appliance status alerts, quiet hours, announcements, alert text, the house timeline, per-person read/unread |
| `references/devices-and-integrations.md` | replacing and cleaning up devices, duplicate integrations, offline vs low, batteries, hung cloud integrations, who changed it, ecobee, TVs and Cast, Govee, HomeKit, Tuya, irrigation |
| `references/mobile-app.md` | registration, update_location, sensors, fire_event, 410, home-first sends, backlog |
| `references/network.md` | UniFi new-device guard, internet failover on real HTTPS checks, line plans and latency alerts, per-line speed tests, finding an unknown device |
| `references/locks-and-presence.md` | entity-id takeover, Aqara U200 over Matter, who-unlocked limits, Matter commissioning, FP2/FP300/FP400, auto-unlock, arrive/leave alerts, what feeds a person, zones, trips |
| `references/energy-and-utilities.md` | Entergy, WaterSmart tiers and cost statistics, Green Button history, gas via RTL-SDR + rtlamr, Generac log, period queries |
| `references/weather.md` | NWS station script, filling empty readings, last-good answer, daily highs/lows and night periods, rain maps |
| `references/calendars.md` | label-driven calendar list, Remote Calendar feeds, shared calendars, avatars |
| `references/backups.md` | automatic off-machine backups (Google Drive Backup add-on), protecting and watching them, restoring, what a backup doesn't cover |
| `references/trimming-home-assistant.md` | the last step: removing add-ons, cards, integrations and automations the new front end made unnecessary, slowly |
| `references/remote-access.md` | Nabu Casa fallback, local-only kiosk users, add-on cleanup, closing port forwards |
| `references/house-modes.md` | Day/Night/Sleep modes, Goodnight (lock, garages, lights with a skip list, TVs) |
