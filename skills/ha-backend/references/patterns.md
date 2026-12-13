# Backend patterns

The building blocks every HA-side feature in this kit uses. Each one is here because the obvious version failed.

## Trigger-based template sensors that publish lists

Use a trigger-based `template:` sensor when the apps need a computed list. State is a count or a timestamp;
the list goes in an attribute.

```yaml
template:
  - triggers:
      - trigger: time_pattern
        minutes: "/1"
      - trigger: homeassistant
        event: start
    actions:
      - variables:
          was: "{{ (this.attributes.trackers if this is defined and this.attributes is defined and this.attributes.trackers is defined else []) | list }}"
          phones: >-
            {% set ns = namespace(out=[]) %}
            {% for t in states.device_tracker if t.entity_id.startswith('device_tracker.phone_') %}
              {% set level = t.attributes.battery_level %}
              {% if level is number and (level <= 30 or (t.entity_id in was and level < 35)) %}
                {% set ns.out = ns.out + [{'tracker': t.entity_id, 'level': level | int}] %}
              {% endif %}
            {% endfor %}
            {{ ns.out }}
    sensor:
      - name: "Phone battery low"
        unique_id: phone_battery_low
        state: "{{ phones | count }}"
        attributes:
          phones: "{{ phones }}"
          trackers: "{{ phones | map(attribute='tracker') | list }}"
```

- **Trigger-based sensors restore their attributes across restarts**; state-based ones re-render from scratch.
  Use them for anything that keeps its own history (a generator's last 60 status changes, a 7-day timeline, "when
  each person last arrived or left"). Why: the recorder keeps about 10 days, which was one or two weekly generator
  exercises.
- **Hysteresis with `this.attributes`**: low at 30%, stays low until 35%. Why: a phone hovering at 30% would
  otherwise alert on every reading.
- **A `time_pattern` backstop** when the inputs can't be a state trigger (a wildcard over `states.device_tracker`,
  `label_entities()`, which doesn't re-render on its own).
- **Skip `unknown` / `unavailable` transitions** (`not_from: [unknown, unavailable]`). Why: a restart made every
  person "arrive home" and every flaky sensor "change".
- **A seed event to repair or backfill** (`trigger: event`, `event_type: x_seed`) that replaces the attribute with
  the event's data. Load old data once from the recorder with a script, fire the seed, done.
- **Keep the rules in a `custom_templates` macro** when more than one sensor needs them, and call it with
  `{% from 'x.jinja' import room_schedule %}`. A macro returns a string; return JSON and `| from_json` it.
- State is limited to 255 characters. Anything bigger is an attribute.

Jinja gotchas that cost time:

- **`this` may be missing in the trigger's `actions` variables**; it is reliable in the sensor's own `state` and
  `attributes` templates. Render the `this` guard once to check it sees the old value, or put merge logic in a
  `custom_templates` macro called from the state and attribute templates. Why: a 7-day freeze merge written in the
  action variables silently kept only one side.
- In Jinja test inputs write `none`, not `null`. Why: a test failed on `null` and looked like a logic bug.
- `| capitalize` lowercases everything after the first letter. Build capitals into the text instead. Why: an alert
  read "Tomorrow night (wednesday)".

## The 16 KB attribute limit

The recorder does not store attributes over 16 KB (it logs a warning once per entity). The live state still has
them, so the apps see them, but history, restarts of state-based sensors and anything reading the database don't.

- Split by person: one `sensor.trips_<person>` each. Why: five people's 14 days of trips didn't fit in one.
- Fetch big things on demand: the app asks for one route through a script; a command_line sensor publishes only
  that one.
- Forecast-heavy sensors (hourly + daily forecasts) will exceed it. That's fine if nothing needs their history;
  say so in the package comment so nobody "fixes" the warning.

**Big lists cost bandwidth even under 16 KB.** HA pushes the whole attribute to every subscribed client on every
change. Keep a short list (24 h, 60 items) for always-on clients and a separate long one (7 days) only for the
screens that need it. The long sensor copies entries from the short one, so the rules for what goes on the list
live in one place; backfill the long one from the recorder once. Why: a week of timeline was about 110 KB, resent
about 50 times a day to a wall tablet and a desktop app that only showed the last day.

## command_line sensors running Python

```yaml
command_line:
  - sensor:
      name: "Weather source"
      unique_id: weather_source
      command: "python3 /config/scripts/weather.py {{ states('input_text.weather_station') | replace(' ', '') }}"
      command_timeout: 120   # longer than all retries put together
      scan_interval: 600
      value_template: "{{ value_json.state }}"
      availability: "{{ value_json.state is not none }}"
      json_attributes: [temperature, humidity, hourly, daily, updated, error]
```

- The script prints exactly one JSON object: `state` plus the attributes. Anything else on stdout breaks
  `value_json`.
- **Retry each upstream call 3 times** with a short sleep (1 s, 2 s). Why: about one NWS call in six hit a TLS
  handshake timeout; a single failure blanked the weather until the next 10-minute run.
- **Repeat the last good answer on failure**, for the same inputs, while it is younger than a limit (3 h for
  weather), with the reason in `error`. Older or none: print `{"state": null, "error": "..."}` so the sensor goes
  unavailable honestly.
- **Keep each cache in its own file with its own constant.** Why: one script defined the same `CACHE` name twice;
  the last-good file overwrote the lookup cache and every run re-fetched the lookup.
- **Save logins between runs** (cookie jar + CSRF token in `/config/.x_session`), re-login only on 401/403. Why: a
  UniFi gateway rate-limits logins (429), and a sensor polling every few seconds made the network sensor go
  unavailable.
- Write files atomically (`tmp` + `os.replace`). Several runs can overlap.
- Data that must outlive the recorder goes in `/config/.<name>.json`, owned by the script.
- **Templated arguments**: strip them in the template (`regex_replace('[^a-z0-9 ]', '')`) and validate again in
  Python. The command line is built from helper values anyone with access can set.
- `command_line.reload` picks up changes without a restart.
- **Test a script the way HA runs it**: `homeassistant.update_entity` on the sensor, then read its state. Why: the
  SSH add-on lacks Python libraries Core has, so a script failed in the add-on shell and worked in HA.
- **Read settings from the helper's current state**, with a saved copy as fallback, never from recorder history.
  Why: a script took the electric rate from the recorder; the 10-day purge deleted it and every cost went blank.
- **A guard or safety sensor keeps its last good list through one failed check** (see `network.md`).

## Running a job on request

Two ways to let an app start a backend job:

**`shell_command`** with a response:

```yaml
shell_command:
  energy_period: "python3 /config/scripts/energy.py --period {{ period }} --offset {{ offset }}"
```

Call it from a script with `response_variable` and return `stdout` parsed as JSON. Gotchas:

- `shell_command` loads only at start. **Adding or changing one needs a restart.** Plan for it, or use the
  hand-off below.
- A templated `shell_command` is not run through a shell: no pipes, redirects or `&&`. Arguments are safe from
  injection but validate them anyway, in the calling script and again in Python.
- It times out after 60 seconds.

**Request hand-off** (no restart needed):

1. A script writes `"<arg> <unix time>"` into `input_text.x_request`.
2. It calls `homeassistant.update_entity` on a command_line sensor whose `scan_interval` is a year (`31536000`),
   so it only runs when asked. Its command reads the `input_text`.
3. The script empties the `input_text` again.
4. The Python side ignores requests older than 90 s. Why: the start-up run and late refreshes would otherwise
   repeat an old request.

For progress on a long job, fire events from the script (`x_progress` with a step name) and let a trigger-based
template sensor follow them. The apps start the script with `script.turn_on` (returns at once) and watch that
sensor.

## Reading the recorder database

For history the REST API gives slowly or not at all (events, months of attributes, statistics), open the SQLite
database read-only:

```python
c = sqlite3.connect("file:/config/home-assistant_v2.db?mode=ro", uri=True, timeout=20)
```

- `mode=ro` never takes a write lock, so HA keeps recording. `timeout` waits out HA's own commits.
- Schema (HA 2023.4+): `states(metadata_id, state, attributes_id, last_updated_ts)` →
  `states_meta(metadata_id, entity_id)`, `state_attributes(attributes_id, shared_attrs JSON)`;
  `events(event_type_id, data_id, time_fired_ts)` → `event_types(event_type)`, `event_data(shared_data JSON)`;
  `statistics` (hourly) and `statistics_short_term` (5 min) → `statistics_meta(id, statistic_id, source)`.
  All times are Unix seconds (`*_ts`).
- The recorder keeps about 10 days by default. Long-term statistics stay; states and events don't.
- An entity's last state before the database even has it: `/config/.storage/core.restore_state`.
- Device and entity registries for mapping a mobile_app device to its tracker:
  `/config/.storage/core.device_registry` / `core.entity_registry` (read only; never edit `.storage` while HA
  runs).

`scripts/recorder_query.py` has the states and events queries.

## Backfilling

**A fix that stops lost events or readings ships with a backfill** of the gap, in the same change. Skip anything
already present, run it twice to prove the second run adds nothing, commit the one-off script, and say what can't
be recovered. Why: the owner had to ask "no backfill?" after a garage fix; seven missed opens were in state
history, alerts nobody received were not.

- **`/api/history` skips attribute-only changes by default.** Ask for every change
  (`significant_changes_only=false`, full attributes, no `minimal_response`) in 6-hour chunks (~10 s each). Why: the
  default returned 37 readings for a day of per-minute values.
- Don't scan a large recorder database (~1.4 GB) for attribute history from a shell on the HA box. Why: a
  read-only scan sat waiting on disk for over 10 minutes.
- If you kill a remote job with `pkill -f <pattern>`, make sure the pattern can't match your own SSH command. Why:
  it killed its own session.

## Charts over long ranges

When HA groups minute data into slots, plot each slot's **highest** minute for metrics whose header shows a peak
(CPU, memory, temperature, throughput) and the **lowest** for metrics whose header shows a low (Wi-Fi experience).
The header's value then appears on the graph. Why: averages drew a 96% CPU peak as 52%, and a daily speed test of
about 1,100 Mbps as 83.

## Apps that edit HA objects

- **Read the whole record and write back every field**, including ones this app's editor doesn't show. Why: saving
  a place on the desktop app threw away per-person choices made on the phone.
- **Keep the previous object before a save, rename or delete** (in a log or a debug event) so it can be restored.
  Why: a desktop editor crashed mid-edit and deleted two zones, and an existing place was renamed when a new one
  was meant; only noted coordinates saved them.
- **New records start with a sensible default for who gets alerts** (everyone), and the UI flags an empty list as
  "nobody gets these". Why: places added on the phone alerted nobody while their toggles looked on.
- **A display choice every surface must share** (an efficiency unit, Wh/mi vs mi/kWh) is an `input_select`: every
  surface reads it, any can switch it, and the owner is told it changes everyone's screens. HA keeps storing in one
  unit. Why: as a per-device setting, the desktop showed Wh/mi while the phone showed mi/kWh.
- **Values a screen shows but app code must not hold** (a guest Wi-Fi password for a join QR code) live in
  `input_text` helpers in password mode, read at run time. Decode a generated QR image before saying it works.

## Talking to HA from scripts

| Where the code runs | URL | Token |
|---|---|---|
| SSH add-on, REST | `http://supervisor/core/api/...` | `$SUPERVISOR_TOKEN` |
| SSH add-on, websocket | `ws://supervisor/core/websocket` | `$SUPERVISOR_TOKEN` |
| Inside Core (command_line, shell_command) | `ws://localhost:8123/api/websocket`, `http://localhost:8123/api/...` | long-lived token from `secrets.yaml` |

Core's own `SUPERVISOR_TOKEN` is refused by the Supervisor's websocket proxy, so scripts that run inside Core need
a long-lived token. The owner creates it in their profile (an API client can't mint one); store it in
`secrets.yaml`, read it at run time with a regex, never print or log it.

Websocket calls worth knowing: `recorder/import_statistics` (returns at once; 32k rows took about 30 s to land, so
wait before deciding it failed),
`recorder/statistics_during_period`, `config/entity_registry/list`, `config/label_registry/list`,
`lovelace/dashboards/list`, `hacs/repositories/list`.

## Webhook triggers for local bridges

A helper process (for example one listening to the Matter server for a lock's events) can post into HA through a
webhook trigger on a template sensor:

```yaml
template:
  - trigger:
      - trigger: webhook
        webhook_id: !secret lock_events_webhook
        allowed_methods: [POST]
        local_only: true
```

Keep the id in `secrets.yaml`. Keep the bridge alive with a command_line "watchdog" sensor every minute that
starts it when `pgrep` finds none, and put a version marker in its command line (`bridge.py v2`) so a changed
script replaces the old copy. Have the bridge write why its connection last ended to a file.

## External statistics for the Energy dashboard

HA's Energy preferences won't take a fixed price on an external statistic. Compute the cost yourself and write it
as its own external statistic (`yourdomain:water_cost`) with `recorder/import_statistics`, then select it as the
source's cost. Re-importing the same hours overwrites them, so a script can recompute a whole billing cycle each
run.

**Test an import on a throwaway statistic id, never the live one.** Why: a one-row "is it saving?" test on the real
cost statistic overwrote the first hour of three years of history, because the full import simply hadn't landed
yet.
