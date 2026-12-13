# Pages that worked on a TV

Order: **camera grid (home)** → front cameras big + the rest small → each camera full screen → **family** → around
again. The house-photo idle screen was tried first and replaced by the camera grid as home: on a TV you look at the
cameras, and the status fits under them.

## Home: six cameras + status band

- Two rows of three at 16:9 (`w = (width - gap*4) / 3`, `h = w * 9/16`, gap 14 pt), rounded 18, whole picture (fit)
  so nothing is cropped. Use each camera's lighter stream for tiles.
- Under them a band with four columns, **no cards** (titles in white, content on the background):
  - **Right now:** rolling clock with seconds and a small AM/PM, house mode with its icon and color, weather (show the
    condition even when the temperature is missing — a weather station's report sometimes has none, and requiring
    both blanked the whole line), a climate ticker (thermostat set point pill + each room's temperature and humidity
    rolling every 4 s), family faces (green ring at home, dimmed away).
  - **House:** front door, garages, inside temperature / set point, lights on, generator — icon, name, colored value.
  - **Car:** picture chosen by state (charging / driving / parked), percent + range, charge bar with limit tick;
    while charging, kW · A on the percent line and kWh added on the status line — **no extra rows**.
  - **Latest:** the last three household events on a rail with colored dots or faces. Hide one person's own reminders
    (sent to only them, like "charge your phone") but keep alerts about the house that happen to go to one person
    (car charging).
- Swipe down: the second camera row slides up and away (keep the first row drawn above it with `zIndex` so it slides
  *under*, not across), the band moves up, a row of quick actions rises from the bottom (garage 1, garage 2, front door,
  goodnight) with big icons (~96 pt) and live state. Swipe up reverses it.

## Front two big + four small

The two cameras people check most (doorbell, driveway) large on one side, the other four 2×2 on the other.

## One camera

- Full screen, whole picture, name bottom-left, LIVE / NOT LIVE / PLAYBACK pill top-right with the current time (so
  the camera's own burned-in stamp can be turned off), a faint hint "Swipe down: events · Play/Pause: picture in
  picture".
- Swipe down: a row of that camera's recent events (detections only, newest first) with stills, kind icon and time;
  left/right pick, Select plays the clip full screen and tucks the row away; Back returns to live. One row, so live is
  always one press away.

## Family

- Full-screen map, a frosted card floating over its left side (width ~680 at 1080p-points, 60 pt margins). Center the
  map on the picked person within the open area with `.safeAreaPadding(.leading, cardWidth + margin)`.
- The card: title + "3 home · 1 away", a **scrolling** list in a steady order (by name, not-sharing last) with faces,
  battery (green with a bolt while charging), "Home · 9h" (green when home, blue when moving), and a square showing
  where they are tinted by status (green home, blue moving, white elsewhere, dim not sharing). Picked row solid blue.
- Under the list: the picked person's **last trip** — "Grocery store → Home", when, how long, how far — and a small map of the
  route. Trip ends that aren't saved places get Apple's business name or "Near <street>"; a nearest-business search was
  tried and named the wrong shop, so it was dropped.
- Faces on the map: draw the picked person last, and hide anyone within ~60 m of them (everyone at home stacks; the
  map doesn't keep the last annotation on top reliably).
