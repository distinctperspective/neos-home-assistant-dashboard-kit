---
name: design-language
description: This skill should be used when building or restyling any screen, card, row, chart or control on any surface of a Home Assistant front end (phone, Android tablet, macOS app, Apple TV, watch, widgets), so it matches the kit's car-app-inspired dark design language with no look drift between surfaces. It holds the actual color tokens, gradients, type scale, spacing, icon set and the recurring components (status rows, house labels on hairlines, hero numbers, charge bar, rolling clock, slide-to-confirm, timeline rail, live pills). Use it for requests like "add a new screen", "make this look like the Tesla app", "match the tablet's style on the TV", "what colors do we use", "restyle the settings", "why does this look off next to the phone" or "build the idle screen". It also enforces mockups first: every new screen or restyle is mocked up in Google Stitch or a Claude Code artifact and approved before any code. Use it when the user says "mock it up", "show me options", "design this screen" or "use Stitch".
---

# Design language: one dark, quiet look on every surface

The apps were redesigned after the Tesla app (phone and iPad): its near-black ground, flat rows, plain titles, big
thin numbers and small caps labels, with the colors sampled from screenshots. The same tokens and components then
went to the phone, the Android tablet's night layout, the Mac app, the Apple TV and the widgets, so someone who learns
one surface recognises every other. This skill is the look; how screens behave (loading, gestures, confirms) is in
the `expo-phone-tablet` skill's `references/ui-behavior.md`, and the cross-surface rules are in the `start-here`
skill's `references/drift.md`.

Read `references/tokens.md` before choosing any color, size or radius. Don't invent a new value when a token exists.

## When to use

- Any new screen, card, row, sheet, chart or control, on any surface.
- Restyling an existing screen, or bringing one surface in line with another.
- "Make it look like the Tesla app", "Tesla style", "like the tablet", "like the desktop".
- Mockups: build them from these tokens and components, not new ones (see the mockup rules in
  `expo-phone-tablet/references/design.md`).

## The principles (each with the failure that set it)

1. **Dark first, on a near-black ground (`#161718`), not pure black or blue-black.** The earlier palette was a
   blue-black (`#0E1116`) with a purple-to-black night sky; set beside the car app it read as a different product and
   the owner asked to "get rid of this purple black bg and do the tesla colors". Light mode still exists on the phone
   (follow the system, per-person override), but every design decision is made in dark first.
2. **Content sits on the background, not in boxed cards.** Sections are a plain title over rows, straight on the
   ground. Why: the boxed card style "looks like old screen"; on the TV the owner said "all of those don't need
   cards. follow the tablet / desktop app style". Use a fill only for a thing that floats (a card over a map, a sheet)
   or a tinted column beside a list.
3. **Plain section titles, flat rows, hairlines.** Title in the text color at 18 pt medium; rows 64-76 pt tall with an
   icon column, a title and one muted line; a 1 pt `#2C2C2C` rule (or a 2 pt card-colored one between groups). Why:
   that is the car app's Menu, and every screen built that way reads as one app.
4. **No borders, outlines, rims or backdrop discs** unless asked. Separate with fill, spacing and type. Why: an
   outlined chip and a dark disc behind a dial drew "STOP IT WITH THE BORDERS"; wide soft shadows beside the house
   "read as a border" too. Exceptions that were asked for: rings that are content (a thermostat ring, a face's status
   ring), and the phone's outlined buttons copied from the car app (see `references/components.md`). The night
   surfaces (tablet, Mac, TV) draw those same buttons filled.
5. **Big thin numbers for the one value that matters.** The hero value (outside temperature, set point) is 84 pt at
   weight 200 with negative tracking; stat values are 36 pt semibold under a 17 pt muted label; numbers use tabular
   digits so they don't jitter. Why: measured off the car app's Charge Stats after "card fonts sizes don't match ours
   app wide"; one shared set of sizes (`STAT`) stopped screens drifting.
6. **Small caps labels under values.** Names on the house and stat names are ALL CAPS, 10.5 pt medium, tracking 1,
   `#B4B5B6`, under a value in its status color ("97%" over "POWERWALL" in the car app). Why: the owner asked to "use
   colors for the status ... better than icons and the pills", so the value's color carries the state, not a badge.
7. **Status colors mean one thing each.** Green `#01D780` secure/home/ok/charging; yellow `#F2B33D` moving/attention;
   red `#FF3A3A` open/unlocked/failed; blue `#3E6BE2` accent, selection, cooling. Never use a status color for
   decoration and never a chart series color for status. Watch the one overload: a **door** moving is yellow, a
   **person** moving is blue `#5B9CFF`.
8. **No grey highlights. The picked row is solid blue `#2F6BE0`, no glow.** Why: on the TV the owner said "why does
   the highlighted row have to be grey", then "STOP THE GREY", then "roll out to other surfaces". It lives in one
   shared module per codebase so the change reached every surface in a few lines.
9. **Gradients give depth, not decoration.** The dusky horizon glow behind Home, a darker shade down the menu's left
   edge, scrims that fade a photo into the page, a soft bottom fade under a camera name, a series color fading to
   nothing under a line chart. Never a hard black bar under text on a picture. Why: "no hard black bar" on camera
   tiles, "softer gradient", "a 100px fade on bottom"; each gradient in `tokens.md` was asked for to solve a seam.
10. **Whole percentages, rounded up; whole set points.** Never `0.05%` or `99.9%`. Why: asked twice, then a new meter
    shipped with decimals. Rules in `expo-phone-tablet/references/design.md`.
11. **Headers sit at the left, beside a back chevron, never centered, never an X.** Title, then one muted line under
    it. Why: every screen was centered until the owner compared it with the car app's left-aligned "Charge Stats /
    Last 31 Days" and every screen was redone. Use the one shared header component.
12. **System fonts only; weight does the work.** San Francisco on Apple, Roboto on Android. 200 for heroes, 300 for
    the big clock, 500 for titles and rows, 600 for stat values, 700/heavy for tiny pill labels. Why: the car app
    uses one family; a second face would be the first thing that looks "not like the app".
13. **One icon set everywhere: Material Design Icons**, by the same names on every surface. Why: the same thing must
    have the same icon on the phone and the TV. Size icons optically, not by number (`tokens.md`).
14. **Motion says what changed.** Labels rise into place after a move and drop out before the next; clock digits roll
    only when they change; a charging bar has a moving beam; a new event slides in at the top of a rail. Respect the
    system's reduce-motion setting. Why: each was asked for to make a state change visible from across the room.
15. **Nothing floats over a camera picture unless asked.** Camera name on a soft scrim and the LIVE pill are the
    asked-for exceptions. Why: overlays hid the thing the camera was there to show.

## Workflow for a new screen or component

0. **Mockup first, approved, before any code.** Make it in Google Stitch or as a Claude Code artifact and wait for
   the owner's explicit yes (`references/mockups-first.md`). This step is not optional. Why: screens built straight
   from a description were rebuilt over and over, each round costing a build and an install on every surface.
1. Find the closest existing component in `references/components.md` and reuse it, adding a variant prop if the
   layout must differ. Don't rewrite a control that exists (drift rule 5 in `start-here/references/drift.md`).
2. Take every color, radius, spacing and size from `references/tokens.md`. If a value is missing, add a token to the
   one theme module of that codebase, with its meaning, then use it.
3. Lay it out on the background with a plain title; add a fill only if the element floats.
4. Check the status colors against principle 7 and the numbers against principle 10.
5. Check contrast in numbers: a control's fill against its card (a 3% difference vanished; see `design.md`).
6. Build it on every surface that shows the feature, then compare screenshots side by side
   (`references/per-surface.md`). Two surfaces defining the same token doesn't make them match; only the screenshots
   do.

## References

| File | Read it when |
| --- | --- |
| `references/mockups-first.md` | **Before building or restyling anything visible**: the mockup gate, Stitch or an artifact, what a mockup must show |
| `references/tokens.md` | Choosing any color, gradient, opacity, radius, spacing, font size or icon |
| `references/components.md` | Building a row, pill, label, hero number, charge bar, clock, sheet, map card, pin, rail, ticker, tile, live pill or empty state |
| `references/inspirations.md` | Asked to make something "like the Tesla app" (or Starlink, or another reference), or deciding where a pattern came from |
| `references/per-surface.md` | Taking a design to the tablet, Mac, TV, watch or widgets: what may change and what may not |

Related skills: `expo-phone-tablet` (`references/design.md` for numbers, layout rules, status table and mockups;
`references/ui-behavior.md` for loading and confirms), `start-here` (`references/drift.md`), `appletv-app` (remote
focus and 10-ft layout), `watch-widgets` (widget look and feel), `apple-swift-shared` (`references/visual-assets.md`
for images and cutouts on dark backgrounds), `tesla` (the car's own card and charge line).
