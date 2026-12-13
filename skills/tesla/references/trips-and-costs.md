# Trips, mileage and charging costs

Tesla's API has no trip history (checked 2026-12: Fleet API vehicle endpoints, charging endpoints and Fleet
Telemetry). Work trips out from what HA's recorder already holds. That costs no API calls.

## Trip log

A `command_line` sensor runs a Python script every 5 minutes (the same pace as the car's readings while driving).
Each run is one read of HA's SQLite database, under a second.

Inputs, all from the recorder: `sensor.car_odometer`, `sensor.car_battery_range`, `sensor.car_charge_energy_added`,
`device_tracker.car_location` (lat/lon attributes), `binary_sensor.car_user_present`, `binary_sensor.car_status`.

How a trip is cut, and the numbers that worked:

| Constant | Value | Why |
|---|---|---|
| `MIN_RISE` | 0.1 mi | An odometer rise this big between readings counts as driving. |
| `MIN_MILES` | 0.3 mi | Below this is odometer rounding, not a drive. |
| `GAP` | 720 s | No rise for this long ends a trip; the same window as `car_parked`'s "driving". |
| `MAX_SIT` | 2 h | Two moves this far apart are always two trips. |
| `POLL` | 400 s | A reading this close before the first rise is the trip's start; else start half a poll earlier (the car was asleep and the drive began before HA's first reading). |
| `SCORE_MIN_MILES` | 2 mi | No efficiency grade under this: one 5-minute range reading swings the figure too far. |

- **Split on "driver got out".** A `user_present` "off" reading between two moves splits them however short the
  stop. Without one, `GAP` splits, unless the car stayed online and kept reporting someone in it the whole time
  (waiting in the car is one trip), up to `MAX_SIT`. Trust a "present" reading only while `binary_sensor.car_status`
  is online. Why: a stale "present" from a sleeping car merged two drives into one.
- **Energy:** rated range dropped × kWh per rated mile. Measure that factor from the car's own charges (energy added
  ÷ range gained; 0.24 in the source setup) and keep it in the store for when the recorder has no
  charge. `null` when range didn't drop.
- **Cost:** kWh × what charging cost per kWh over the last 60 days (home rate plus what Tesla billed at
  Superchargers), or the home rate when there was no charging. Runs a little low: it leaves out charging losses.
- **Speed:** `avg_mph` = miles ÷ time. For `max_mph`, take two odometer readings about 10 s apart on each poll while
  driving and use the change between them. Why: from five-minute readings alone a 63 mph trip showed a top speed of
  37 mph.
- **Places:** name each end by the HA zone it's in (or near), nearest wins. Re-name all saved trips on every run, so
  a new zone names old trips too. Outside zones leave the name empty and let the app geocode it (HA has no
  geocoder); the rules for that are below.
- **Grade:** score = EPA combined Wh/mi for your model ÷ trip Wh/mi, as a percent (look the rating up on
  fueleconomy.gov). Green/yellow/red cutoffs in Wh/mi live in two `input_number` helpers (start at 300 and 340), so
  the family can move them from the app and the whole log re-grades on the next run. A 279 Wh/mi drive graded yellow
  under fixed cutoffs and looked wrong.
- **Keep trips yourself.** The recorder keeps about 10 days, so save finished trips to a JSON file in `/config/`.
  Trips older than the recorder at setup can't be recovered.
- **Two sensors.** The recorder drops attributes over 16 KB. Publish trips as compact arrays (about 150 bytes a row,
  80 trips) in one sensor and routes as encoded polylines (precision 5, about 110 bytes each) in another.
- **Efficiency unit.** One `input_select` (`Wh/mi` / `mi/kWh`) for the whole house; a tap on any efficiency figure in
  any app flips it, and every app follows. Mixed units across screens were confusing.

## Naming and drawing trips in the app

Zones and places the household saved in HA always win over anything looked up.

- **Name a stop by the nearest point of interest that has a category,** within about 100 m. Use uncategorized
  listings only as a fallback. Why: a gas station stop was named after an uncategorized listing 27 m away.
- **Never geocode placeholder labels** ("Other", "Unknown"). When geocoding a name, reject results outside the region
  the name states, and cache good results with a size cap. Why: "Other" was geocoded to a shop in another state.
- **Draw the route from directions, not by joining fixes.** Ask for directions for the whole trip, pick the
  alternative closest to the recorded fixes, and add a fix as a waypoint only if it's more than about 350 m off that
  route. Why: forcing a reading just off the highway in as a waypoint drew a loop.

## Mileage and cost per mile

A trigger-based template sensor runs `recorder.get_statistics` (period `day`, type `change`, last 400 days) for
`sensor.car_odometer` and `sensor.wall_connector_energy` every hour at :15 (hourly statistics are compiled a few
minutes past the hour), at start and on template reload, then adds up days, Monday-start weeks and calendar months.

- Count a week or month as full only if records cover it from its first day and it's over; a partial first month and
  the current one would drag averages down.
- Home kWh is what the Wall Connector delivered, so charging losses and what the parked car draws (Sentry) count:
  that's the real cost.
- If the recorder can't answer (at startup), keep the last values (`this.attributes`) instead of
  publishing empty ones.

### Home charging from before HA

The Wall Connector keeps a lifetime energy counter. Subtract what HA has recorded to get home charging from before HA
was set up.

- Convert wall energy to battery energy with a ratio measured from your own overlapping data (wall kWh vs the car's
  energy added for the same charges). Why: an assumed 11% loss was wrong; the car's own data showed about 20%.
- Price it at HA's home rate, not the car app's. Why: the car app priced home charging at a rate the owner knew was
  wrong.

## Supercharger sessions (the one place to call the Fleet API directly)

HA's integration doesn't read Supercharger history. `GET /api/1/dx/charging/history` does (needs the
`vehicle_charging_cmds` scope, which HA's sign-in has). Each paid session has kWh and what Tesla billed (charging plus
congestion/idle fees).

- Every 6 hours: a stop shows up within a few hours, and each run is one or two requests (`pageSize=50`, stop at 20
  pages). Fleet API calls are billed to the developer account; this is a few cents a month at most.
- Borrow HA's access token from `core.config_entries`; never refresh it (see `software-update.md`).
- Keep only sessions with this car's VIN: the account can carry sessions from another car.
- Cache the last good answer in `/config/`; on failure print it again with an `error` field, so the sensor doesn't go
  empty when Tesla is unreachable.
- Other public chargers aren't in either source. Say so in the UI next to the totals.
