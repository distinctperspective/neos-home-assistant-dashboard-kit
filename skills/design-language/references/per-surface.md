# Per surface: one design, five screens

The same tokens and components go to every surface. Only what the screen forces may change. This file is the look
side of the drift rules in `start-here/references/drift.md`; read that for the feature matrix and the per-change
routine.

## What may change, what may not

| Must be the same everywhere | May change to fit the screen |
| --- | --- |
| Token values and what each color means (green home/secure, yellow door moving, blue person moving / picked, red open) | Sizes, density, number of columns |
| Icons for the same thing (Material Design Icons by the same name) | Stacked vs side by side; a list instead of a photo when labels would collide |
| Words, units and rounding ("72°", "80%", "Home · 9h", "NOT LIVE · LOADING") | How much shows at once |
| Order of items and which one is highlighted, and the highlight itself (solid blue, no grey) | Input: touch, pointer and hover, remote focus, crown |
| States and how they show (loading, not live, charging beam, offline at 0.5, em dash for unknown) | Navigation: stack, menu + screen, pages |
| The confirm step before locks, doors, garages, car parts and routines | Slide on touch screens, Select on the TV |
| Gradients and the background (horizon glow, stars after sunset) | Light mode (phone and widgets only) |

## Phone (Expo, iOS and Android)

- **Theme:** light and dark, following the system with a per-person override (Light / Dark / System) saved on the
  device and applied through the platform's color-scheme setter, so every component that reads the scheme follows
  without extra wiring. Apply the saved choice once at startup so the first frame is right.
- **Layout:** one column, 26 pt side inset, the shared left header, sheets from the bottom, detail screens sliding in
  from the right. Home is the house photo, quick buttons, the warnings ticker and one row per area.
- **Allowed differences:** outlined buttons and toggle buttons (the car app's phone style); a bottom sheet instead of
  a floating card over the map; the light row switch colors (see `tokens.md`, prefer green/grey for new builds).
- **Narrowest phone first:** test every new row of chips or labels at ~360 pt (rule in `design.md`).

## Android tablet (night layout and idle)

- **Theme:** dark only, the night palette `N` and margins `NM` (`tokens.md`). Every tablet screen imports them.
- **Layout:** the 300 pt menu on the left with its shade, the screen beside it. Home is the stage: one shared house
  photo that glides to each screen's spot (or blurs and dims behind screens that don't show it); labels fold away
  before it moves. Lists and figures on the left, the detail in a tinted column on the right.
- **Night sky:** the same horizon glow and stars as the Mac and TV, blue in day mode with the daytime house photo,
  mauve otherwise. The idle screen uses Home's own sky so going idle doesn't change colors ("use same colors in idle
  as home so it's not switching").
- **Idle:** big rolling clock where the car app puts the car's name, faces at the top right, the house, quick
  controls, the plain ticker. A first touch only wakes (`expo-phone-tablet/references/tablet-kiosk.md`).
- **House rules written at the top of the night module** (each asked for more than once): no borders; ALL CAPS labels
  and values on the house; whole percents and set points; headers at the left with a chevron, never an X; 50 pt top
  margin; 50 pt above and below standalone cards; nothing over a camera picture unless asked; HA decides.

## macOS app (SwiftUI)

- **Theme:** the car palette (`Theme.tesla` in the source) for Home and the menu screens; the night screens carry
  small per-screen palettes that use the same values (`#212223` panel, `#2E2F30` button, `white 0.07` selected).
  Collect them into one theme file in a new build so they can't drift.
- **Layout:** the same menu + screen as the tablet, `NightMargin` = `NM`. A two-column screen stacks when the window
  is narrow. The house labels and margins are shared numbers with the tablet.
- **Pointer:** hover may highlight a row (`selected` fill) and read a chart bar; it must not add borders. Buttons dim
  to 0.7 on press with no macOS bezel (a `Plain` button style).
- **Frosted surfaces:** modals and the 3D plan's floating chips use `.ultraThinMaterial` (radius 20, capsules); that
  is the Mac's equivalent of the tablet's tinted fills.
- **Shared with the TV:** the theme, the sky, the words for states (`describe`, `weatherWords`), status colors and the
  family row colors live in files both apps compile (`apple-swift-shared`). Change them once, build both.

## Apple TV (10-ft UI)

- **Theme:** dark only, the same sky behind every page ("is there a better gradient we can do on the bg?" was
  answered with the shared night sky, not a new one).
- **Type:** about 1.4-1.7x the tablet's: section headings 28/500, row titles 24/600, sub lines and times 21, tile
  names 30/600, tile icons 96 ("the icons need to be larger"), LIVE pill 24/heavy. Read it from across the room.
- **No cards on the info band:** headings in white straight on the sky, rows under them, the same as the tablet and
  Mac ("all of those don't need cards"). A list beside the house photo becomes plain rows when the photo's labels
  would run into each other at TV size.
- **Focus:** the focused tile goes from white 0.06 to 0.16 and scales 1.04 (spring); a picked list row is solid blue,
  never grey, never scaled inside a scroll view (its corners clip). Maps and other big views are display only
  (`.disabled(true)`), or they take the remote. Remote rules are in the `appletv-app` skill.
- **Safe area:** pages are full screen (`.ignoresSafeArea()` on the page and on any animating container); keep text
  and floating cards 60 pt in from the edges yourself.
- **Floating card:** frosted (`.ultraThinMaterial` + black 0.38, radius 24) over the full-screen map.
- **Live video:** the LIVE / PLAYBACK / NOT LIVE pills top right, never over the camera's own time stamp.

## Watch and widgets

- **Theme:** dynamic light/dark colors from the app's tokens (`UIColor { traits in ... }`), never a fixed background;
  widgets follow the phone's appearance. Brand logos stay full color on tinted home screens (`watch-widgets`).
- **Density:** fewer items, the same words, colors and icons as the app. Summarize the way the TV band does: all the
  doors on one status line, then a row only for each one that isn't shut and locked. Write any item a small surface
  leaves out in the feature matrix ("watch: shows the picked person only").
- **Drift seen in the source:** the widgets and the watch still carry the earlier blue-black palette (`#0E1116`
  ground, `#5FD38D` green, `#FF7A7A` red) after the apps moved to the car palette, and the watch defines its own
  colors. In a new build, generate the widget/watch color file from the same token list as the app, or keep one Swift
  token file the widget and watch targets both include.

## Checking a change across surfaces

1. List the surfaces that show the thing (the feature matrix), and change each one in the same piece of work.
2. Take a screenshot of each, in the same state (same data, night or day), and put them side by side in one image.
3. Check, in order: colors and their meanings, icons, words and rounding, order and highlight, states. Then check that
   only layout differs.
4. Check against the car-app reference screenshot if the screen was built from one.
5. Anything that differs on purpose goes in the feature matrix's notes with the reason.
