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

## The 16 KB attribute limit

The recorder does not store attributes over 16 KB (it logs a warning once per entity). The live state still has
them, so the apps see them, but history, restarts of state-based sensors and anything reading the database don't.

- Split by person: one `sensor.trips_<person>` each. Why: five people's 14 days of trips didn't fit in one.
- Fetch big things on demand: the app asks for one route through a script; a command_line sensor publishes only
  that one.
- Forecast-heavy sensors (hourly + daily forecasts) will exceed it. That's fine if nothing needs their history;
  say so in the package comment so nobody "fixes" the warning.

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

## Talking to HA from scripts

| Where the code runs | URL | Token |
|---|---|---|
| SSH add-on, REST | `http://supervisor/core/api/...` | `$SUPERVISOR_TOKEN` |
| SSH add-on, websocket | `ws://supervisor/core/websocket` | `$SUPERVISOR_TOKEN` |
| Inside Core (command_line, shell_command) | `ws://localhost:8123/api/websocket`, `http://localhost:8123/api/...` | long-lived token from `secrets.yaml` |

Core's own `SUPERVISOR_TOKEN` is refused by the Supervisor's websocket proxy, so scripts that run inside Core need
a long-lived token. The owner creates it in their profile (an API client can't mint one); store it in
`secrets.yaml`, read it at run time with a regex, never print or log it.

Websocket calls worth knowing: `recorder/import_statistics` (returns at once; 32k rows took about 30 s to land),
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
