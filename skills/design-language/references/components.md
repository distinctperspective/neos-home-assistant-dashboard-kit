# Components: the recurring pieces and how each looks

Every component here exists once per codebase (one in the Expo app, one in the shared Swift files the Mac and TV
compile) and is imported, not redrawn. "Source" names the file in the original project generically, so you can find
its counterpart in yours. Values come from `tokens.md`.

## Screen header

- **Anatomy:** back chevron (`chevron-left`, 30 pt, in a 44 x 44 target, nudged -6 pt left), then the title and one
  muted line under it, left-aligned; an optional 44 x 44 action at the right.
- **Sizes:** phone title 21/500, sub 14; tablet and Mac 24/500, sub 14; history screens put the period in the sub line
  ("Monthly · Day" / "October 2026").
- **Never** centered, never an X. Why: centered headers were all redone after comparing with the car app.
- **Source:** the phone's shared area parts module (`ScreenHeader`), the period picker (`PeriodHeader`), the tablet's
  night module (`ScreenTitle`, `BackArrow`).

## Flat menu row (the car app's Menu)

- **Anatomy:** a 30 pt icon column (Material icon, 24 pt, muted or the row's status color), a title (17-18/500) and
  one muted line (14-15), a chevron or a value at the right. No card, no outline. 1 pt `cardBorder` hairline between
  rows, or none and a 2 pt `card` rule between groups.
- **Sizes:** phone min height 64-76, side inset 26; tablet/Mac menu row radius 10, `selected` fill on the current one,
  icon in text color when current and muted otherwise; TV row 70 tall, title 24/600, sub 21.
- **Profile header above the menu:** a 76 pt round photo, name 24/500, role line 16 muted, then a connection line in
  status color (green "Home network", yellow "via cloud relay").
- **Lit rows:** a room's row fills from the left with its lights' colors at 20% as wide as the level (see gradients
  in `tokens.md`). Put the fill in an absolutely positioned layer spanning the whole row, sized in percent of that
  layer; sized against the padded content, 100% stopped short.
- **Source:** the phone's settings screen and `PlainRow`, the tablet's `MenuRow`, the Mac's night menu.

## Status pill with dot / icon

- **Anatomy:** capsule, 11 x 5 padding, a 14 pt icon (or a 7-9 pt dot) and a 13/700 label, both in the status color,
  on the status's dark fill (`okBg`, `warnBg`, `alertBg`). An active pill (its sheet open) gets a 1 pt stroke in its
  own color; that is the only stroked pill.
- **Flash:** something urgent (a door left open) pulses opacity 1 → 0.35 over 700 ms; off when reduce-motion is on.
- **House mode is a pill, never a turn in the warnings ticker.** Why: "Sleep" showed as "1 of 3" between real
  warnings and the owner asked why sleep was a warning.
- **Source:** the phone's status pills module; the Mac's status pills.

## Warnings ticker (one row, rotating)

- **Anatomy:** the alert's icon (24 pt) in its color, its label (18/500) in the same color ("color the labels too"),
  then "1 of 3" (15 muted, tabular) and a chevron. Row height 64; the idle-screen ("plain") version is 30 tall, 16 pt
  text, no count or arrow, and steps by sideways swipe.
- **Motion:** every 10 s ("they aren't lingering long enough") the old one slides up and out (240 ms) as the next
  rises in (320 ms); touching holds it. A tap anywhere opens the full Alerts list.
- **Nothing to show:** no row at all. The Alerts screen's empty state is a 40 pt green `check-circle-outline` over
  "Nothing needs attention" in muted 16.
- **Source:** the phone's status pills module (`AlertTicker`); the Mac's night Home "1 of 3" pill; the TV band's
  rotating warnings.

## House label on a hairline (the car app's callouts)

- **Anatomy:** a value line (18/500, ALL CAPS, tabular, in the **status color**) over a name line (10.5/500, tracking
  1, `#B4B5B6`), no pill and no icon; a 1 pt white-at-0.5 line runs from the label to the thing on the photo and also
  down the words' left side, so each label hangs on one line. Text has a black 0.8 / radius 5 shadow over the photo.
  Box 40 pt tall, 220 wide; `flip` right-aligns words left of the line near the picture's right edge.
- **Thermostat variant:** "72° · COOL TO 70°" (temperature white, the rest in heat/cool/off color), then "INSIDE ·
  45% HUMIDITY", then the hold line ("HOLD UNTIL 10:00 PM"). No ring, no arrows on Home: it can't be adjusted there.
- **Wi-Fi variant:** a 30 pt icon above the value; a tap cross-fades to a QR code for the guest network (name and
  password from HA helpers), back after a minute or a tap. Wider touch box.
- **Motion:** labels rise into their own clipped box after the house settles (delay ~650 ms, then each 85 ms later,
  340-490 ms ease-out cubic) and drop out before it moves (130-230 ms ease-in, staggered), all within 300 ms, so the
  photo never moves with labels on it.
- **Source:** the tablet's night Home (`Callout`, `Reveal`), the Mac's night Home (`Callout`, `HouseLabelReveal`).

## Hero number

- **Anatomy:** one big thin value (84/200, tracking -2 to -3, tabular) with the conditions and today's range beside
  it (or under it when narrow). Used for outside temperature and the thermostat set point.
- **Stat figures:** label 17/500 muted over value 36/600 (28 small) with the unit at 22 (18); a `sub` line 15 muted.
  One shared module holds these sizes and the `Big`, `Tile`, `Figure` components; screens don't set their own.
- **Two tiles over a chart** (the car app's Charge Stats): "Total charged" / "Total spent"; the chosen tile is filled,
  the chart follows it.
- **Source:** the phone's car stats module (`STAT`, `Big`, `Tile`, `Figure`), the weather and thermostat screens.

## Charge bar with moving beam

- **Anatomy:** a capsule track (white 0.12) with the fill in the battery color, a 2 pt white-0.7 tick at the charge
  limit (draggable on the phone, 50-100%, haptic tick per step; letting go asks to confirm), optional status text
  inside the bar at the left ("Charging · 11 kW") and a small line under it ("Full in 20m").
- **Motion:** fills from empty when shown (1.1 s ease-out), slides on change (0.8 s). While charging, a soft white
  band sweeps across the fill every 1.6 s (ease-in-out). On the TV the beam is 170 pt with a 44 pt solid core,
  blurred 1.5, added with a plus-lighter blend so it brightens the green instead of washing it out ("the charge sweep
  is not visible enough"), and the fill glows in its own color.
- **Sizes:** phone 28 tall (slim version on the Home card with no label); TV 16.
- **Source:** the phone's `ChargeBar`, the TV's `ChargeBarTV`, the Mac's car screen. See the `tesla` skill for what
  feeds it.

## Rolling clock

- **Anatomy:** "1:22" with no leading zero and no AM/PM by default (an optional tiny AM/PM at 0.26 of the size,
  muted). Each character is its own view keyed by its place from the right, so only digits that change move.
- **Motion:** the old digit slides up and fades while the new comes up from below, 0.7 s ease-out. The colon flashes
  like a bedside clock: on 0.5 s, fade 0.12 s to 0.15, hold 0.26 s, back up 0.12 s; lifted by 0.08 of the size because
  the font's colon sits low beside big digits. With seconds (the camera page), colons are steady and the seconds roll
  in 50 ms; a slow roll every second was "too distracting".
- **Sizes:** tablet idle 168/300, tracking -5; TV semibold, sized to its band. Pick one weight per build: the source
  has 300 on the tablet and semibold on the TV.
- **Source:** the phone/tablet `RollingClock`, the TV's `RollingClock`.

## Slide-to-confirm card (guarded actions)

- **Anatomy:** a bottom sheet in the page's own `bg` (flat, not a lighter sheet), top radius 16, 26 pt side inset,
  grabber, title 22/500 with a muted line, the content, then the slider: a full capsule track (`chipBg`) with a 52 pt
  white knob in 6 pt padding, the label centered in 16/700 white fading out as the knob passes 60%. Then "Cancel" as
  plain text.
- **States:** working holds the knob at the end with a spinner until HA reports the device moving; done fills the
  track green (350 ms) and the knob becomes a check. Early release springs back.
- **Behavior and timeouts** are in `expo-phone-tablet/references/ui-behavior.md`. Every lock, door, garage, car part
  and routine goes through this one card on every surface (the TV asks with Select instead of a slide).
- **Source:** the phone's `ConfirmSheet` and `SlideToConfirm`.

## Last Charge card (the car app's)

- **Anatomy:** "Last Charge" (20/600) with the date and time under it (14 muted); the place with its kind pin (22 pt);
  the price as the big number (40/600, tabular); "18.4 kWh @ $0.14/kWh" under it (15 muted, or "No bill" for charging
  that bills nothing); at the right the charger it was on (the wall charger or the public charger, 90 x 130 cutout);
  under it all one full-width "Details" button (46 tall, radius 8, `fill`) that opens Charge Stats on that charge.
  Nothing else: "give only the detail button".
- **Source:** the tablet's car screen (`LastCharge`), the Mac's car screen, the phone's charge stats.

## Floating map card

- **Anatomy:** the map fills the screen; the list floats over its left side, never docked ("that family card should be
  floating not docked"). Width `clamp(320, 30% of the screen, 460)`.
  - **Tablet:** `rgba(22,23,24,0.94)`, radius 16, `NM.edge` from the left, `NM.cardV` (50) top and bottom; panes slide
    sideways inside it (list → person → trip).
  - **TV:** frosted: `.ultraThinMaterial` under a black 0.38 wash, radius 24, 60 pt margins, dark color scheme forced,
    shadow black 0.35 / 18 / y 6. The map is display only (`.disabled(true)`); focusable, it took the remote.
  - **Phone:** a bottom sheet over the map that drags between a peek strip and full height (spring damping 22,
    stiffness 220), grabber 54 x 5.
- **Person row in it:** 50 pt face (dimmed 0.45 when away), name 17/500 with a small battery after it, the "Home · 9h"
  line in its status color; at the right a 58 pt square (radius 6) with the place icon (18) and a caps word (11/500),
  tinted by status. Picked row: solid `#2F6BE0`, radius 8. Min height 76.
- **Map controls:** 48 pt squares, radius 6, filled `#161718` with a 26 pt light icon; the "my location" one inverted
  (light fill, dark icon).
- **Source:** the phone's people sheet and family screen, the tablet's family screen, the TV's family page, the shared
  family-row color module.

## Map pins and avatars

- **Person pin:** a 40 pt circle with the photo (or initials, 16/700 white on `#3a3d44`), a 3 pt ring: grey
  `#8a8f98` away, green `#4fd18b` home; shadow 0 2 8 black 0.45. Under it a small badge (radius 9, 10/600) with the
  place and time ("Home · 3h", green text when home); while moving a blue `#208AEF` speed badge instead. Battery badge
  at the top right (radius 7, 9/700, `#1f2329` fill, the battery drawing, a whole percent).
- **Trip markers (the car app's trip planner):** start = a 28 pt navy `#28325F` disc with a white ring and a blue
  `#3E6AE1` middle; end = a grey `#8E8E93` `map-marker`, red `#E8453C` with a white bolt **only** at a public fast
  charger; the route line in blue. Between start and end in a list, two 4 pt `#48484A` dots, evenly spaced, and each
  stop in a `fill` box (radius 8) with "Left at 3:12 PM" (13 muted) over the place (15/500).
- **Charge-location pins:** home = blue house, public charger = red bolt, elsewhere = grey plug; the kind's color with
  its sign in white.
- **Motion:** pins glide along the path between fixes (rules in `expo-phone-tablet/references/design.md`).
- **Source:** the phone's map HTML builders, the tablet's car trip parts, the Mac's family trips.

## Timeline rail

- **Anatomy:** newest on top, grouped by day under the day's name; one vertical 1.5 pt `#45464C` line through every
  marker (cut above the first and below the last); each marker is the person's face (34 pt phone, 40 pt TV) with a
  2 pt ring in the kind's color, or a solid dot in the kind's color (16 pt on the TV, with a `bg` edge on the phone);
  title (TV 24/600) and message (21 muted), the time at the right (muted, tabular). No rules between rows.
- **Motion:** a new event slides in at the top and the oldest fades out; on the idle screen the newest pulses and the
  bottom fades out.
- **Filters:** a row of buttons by kind, "All" clears them; kept on the device.
- **Source:** the phone's timeline screen and `Timeline` component, the TV's info band, the Mac header timeline.

## Quick actions

- **Phone Home:** four buttons under the house photo, 78 pt tall, icon stack 40 pt tall with optical per-icon sizes
  (`tokens.md`), the name under it; each person picks their own by long-press. Locks and doors open the confirm card.
- **Tablet/Mac night Home:** a row of round tiles under the car or house, the icon over its name (the mockup's
  "quick"), status colors on the icon.
- **TV:** tiles that fill the row, 18 pt apart: icon 96 pt in its status color, name 30/600 white, status 24/500 in
  status color (animated when it changes), radius 22, white 0.06 fill, 0.16 and scaled 1.04 when focused (spring 0.3 /
  0.8). A hint line above ("Select to use · swipe up to close", 18 muted). Shown by swipe down, hidden by swipe up,
  auto-hidden after a minute.
- **Source:** the phone's Home (`QuickSlot`), the Mac's night quick buttons, the TV's quick actions row.

## Camera tiles and LIVE / NOT LIVE / PLAYBACK pills

- **Camera name:** white 13/700 (15 large) with a soft text shadow on a black 0 → 0.75 scrim at the bottom of the
  tile. No hard bar.
- **Big view pill (TV, top right; the camera stamps its own time top left):** filled capsule, 20 x 10 padding,
  24/heavy, tracking 1.5, white text. LIVE: `#E5383B` with a 14 pt white dot that breathes (opacity 0.45-1.0, cosine
  over 1.6 s) and a clock beside it. PLAYBACK: `#3D7BF2` with a play triangle and a running clip clock. NOT LIVE ·
  LOADING: grey `#5A5F68` at 0.92 with a spinner, until the player actually plays, so a still is never taken for live.
- **Tile badge:** small LIVE (15/heavy, 9 pt dot, 10 x 5 padding) or a 30 pt grey circle with a spinner.
- **Phone:** a small LIVE/SNAPSHOT badge (11/700) bottom right, lifted when something overlays the bottom edge, hidden
  while the video is zoomed.
- **Player panel under the big view (the car app's dashcam player):** the time at the left, the red action at the
  right, then a full-width grey button.
- **Source:** the TV's live player and camera page, the phone's camera views, the Mac camera modal.

## Charts

- **Thin stacked bars (the car app's):** oldest on the left, rounded tops, 2 pt between parts, the biggest bar's value
  top left; a finger (or hover) reads one bar: the others dim and a thin line runs down to it, with a readout box
  (`readout` fill, radius 8). Sideways drag reads, vertical still scrolls.
- **Tick bar:** a period's money split into 40 ticks, 4 pt apart, 30 tall, radius 2; every part with money in it gets
  at least one; a key under it (9 pt dot, name, value muted).
- **Line/area:** 1.6 pt line, series color fading 0.28 → 0 under it; a flat 1 pt hairline when there's no data, plus
  a sentence ("No graph data for the last 7 days yet."), never a fake line.
- **Period menu:** drops from the button like the car app's Month / Year / Custom; rows 40 tall, the chosen one
  `#505052`.

## Buttons

- **Night button:** 44 tall, pill (radius 22), `fill`, white 15/500 text, optional 18 pt icon, no outline.
- **Phone outlined button (the car app's):** 60 tall, 1.5 pt `#3F3F42` stroke, radius 6, 22 pt icon, 17/500; the
  owner asked for it ("doesnt look like a tesla style button"). Toggle buttons: filled when on, outlined when off.
  These are the only outlines allowed on the phone; the night surfaces draw the same buttons filled.
- **Details / secondary:** 46 tall, radius 8, `fill`, 16/500.

## Empty, loading, offline

- **Lay out at final size from the first frame** (title, axes, a spinner), never add a card when its fetch returns;
  rules in `expo-phone-tablet/references/ui-behavior.md`.
- **Empty:** a 40 pt muted (or green, if empty is good) icon over one muted sentence that says what's missing and why
  ("No data. The sign-in in Home Assistant may have expired."). Never a blank card.
- **Unknown values:** an em dash `—`, not `0` and not blank, with the unit hidden.
- **Offline:** muted text and the word "Offline"; the row at 0.5 opacity. An offline lock is never shown as "open".
- **Loading over video:** the grey NOT LIVE pill; on a person, "Finding the place…".
