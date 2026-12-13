# Weather from any NWS station

HA's NWS integration names its weather entity after its one station (`weather.nws_kxyz`), so switching stations
renames the entity everywhere. Instead, publish one weather entity that never changes name and feed it from a
script that reads NWS's public API for whatever station the apps picked.

## Shape

- `input_text.weather_station`: the picked station (ICAO id). Empty means the default station, set in the script.
- `sensor.weather_source` (command_line, every 10 minutes): `weather.py <station>` prints one JSON object: `state`
  (HA's condition), temperature, apparent temperature, humidity, dew point, wind, pressure, visibility, `observed`,
  the station's name and location, and the `hourly`, `twice_daily` and `daily` forecasts as HA forecast items.
- `weather.home` (template weather): relays the source, forecasts included, so `weather.get_forecasts` works for
  every app. Set the units explicitly (`°F`, `inHg`, `mph`, `mi`).
- An automation refreshes the source (`homeassistant.update_entity`) when the station changes, so the apps don't
  wait 10 minutes.
- The forecast attributes exceed the recorder's 16 KB; the recorder logs that once and keeps the state. Say so in
  the package comment.

## Script rules

- **Send a User-Agent.** NWS's API terms ask every client for one.
- **Look up the station's forecast grid once** (`/points/{lat},{lon}`) and cache it in `/config/.weather_points.json`.
- **Try each NWS request 3 times** (10 s timeout, 1 s then 2 s apart). Why: about one run in six hit "The handshake
  operation timed out", and one slow call blanked the weather on every screen until the next run.
- **Repeat the last good answer** for the same station while it's under 3 hours old, with the reason in `error`.
  Older or none: `{"state": null, "error": ...}`, and the sensor's `availability` turns it unavailable. Why: the
  owner kept seeing blank weather and pressing refresh.
- **Keep the points cache and the last-good file in separate files with separate constants.** Why: the script
  declared the same `CACHE` name for both; the last-good write clobbered the points cache, so every run re-fetched
  the grid lookup.
- **Map NWS icon codes to HA conditions** with the same table HA's own NWS integration uses (`skc` → sunny,
  `few`/`sct`/`bkn` → partlycloudy, `ovc` → cloudy, `tsra*` → lightning-rainy, and so on), and switch sunny to
  clear-night after dark.

## Fill empty readings from recent observations

**The station's latest report sometimes comes with null temperature** (and humidity, dew point, wind): the values
are empty and not yet quality-checked. Every screen lost the temperature for over an hour.

When any of temperature, dew point, humidity or wind speed is empty in `/stations/{id}/observations/latest`:

1. Fetch `/stations/{id}/observations?limit=12`.
2. For each empty field (also wind direction, heat index, wind chill), take the newest report that has it, **only
   if it is within 3 hours of the latest report**.
3. Record where the temperature came from (`temperature_from`: that report's timestamp).
4. Never fail on this path: on any error, use the latest report as it came.

Why 3 hours: older than that, a stale temperature is worse than an honest blank.

## Forecast details

- **Daily high and low cover midnight to midnight**: the warmest and coldest hourly values for each day the hourly
  forecast covers fully. Fall back to the forecaster's day/night pair only for the last partial day. Use the
  overnight hours (6 PM-6 AM) only for wording like "low tonight". Why: NWS pairs each day with the night after
  it, so the header's low came from early next morning and never appeared on that day's hourly chart.
- **Skip the post-midnight "Overnight" period** when building day rows if today's daytime period comes right after
  it. An evening "Tonight" still counts as today. Why: between midnight and 6 AM the week list showed two "Today"
  rows; daytime testing never caught it.
- **Key each cold night by its exact start time, not its date.** A period that starts between midnight and 9 AM
  ends at 9 AM that morning. Why: ending an "Overnight" period at 9 AM the next day kept last night listed as
  "Tonight" with tonight's low, and the owner saw a false freeze warning three times.
- **Every warning, pill and list reads the same lows**: the hourly series, plus the forecaster's overnight lows only
  past its end. Name a cold night by the morning it bottoms out, everywhere. Why: the freeze pill used a different
  source and named nights by the evening, so one night read "Tomorrow 38°" in one place and "Fri 39°" in another.
- Today's high when NWS has already dropped it: the warmest of the remaining hourly temperatures and the current
  reading.
- A freeze warning (or any other "what's coming" alert) reads `weather.home`, never a station-named entity.
- Freeze countdown pushes and quiet hours: see `alerts-and-timeline.md`.

## Rain maps (as of 2026)

Use ground radar. Either draw the Iowa Environmental Mesonet radar tiles over the app's map (public domain, a new
frame every 5 minutes), or add NWS's radar loop image for the local radar site as an HA Generic Camera any front
end can show. GOES satellite shows clouds, not rain, and satellite rainfall estimates arrive 4+ hours late. Avoid
RainViewer for new work: since early 2026 it is limited to low zoom, dropped its satellite layer, and is for
personal or educational use only. HA has no maintained US radar integration.

## Weather where the phone is

Home weather comes from HA. When a phone is away from home, its app may show weather for where it is, from a free
forecast service queried with the phone's own position, with the header naming the saved place or the city. This is
a device-side exception to "HA decides": only that phone knows where it is right now. Note it in a comment where the
code lives, and keep the home card on HA's data.
