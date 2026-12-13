# Design conventions

These hold on every front end (phone, tablet, Mac, watch, widgets, the 3D plan's labels). Formatting may differ per
platform; facts and rules may not. How screens move, load and confirm actions is in `ui-behavior.md`.

## Numbers

- **Percentages are whole numbers, rounded up** (`Math.ceil`, Swift `rounded(.up)`). Any non-zero value shows as at
  least 1%. Never `0.05%` or `99.9%`. Why: asked for more than once, then a new meter shipped showing `0.05%`.
  - Uptime ("% up, last 24 h") rounds up too but caps at 99% below 100, so a day with an outage never reads 100%.
  - A chart axis that needs precision (a load chart scaled 0-1%) may show decimals; its meter and chips stay whole.
  - HA keeps the precise value; this is display only.
- Thermostat set points are whole degrees: round down when cooling, up when heating.

```ts
export const batteryPct = (level: number) => `${Math.ceil(level)}%`;
```

## Layout

- **Screen headers are left-aligned**, beside the back arrow: title, then one muted line under it (a period, a place).
  Never centered. Use one shared header component so no screen hand-writes its own. Why: headers were centered, the
  owner compared them with a car app's left-aligned headers, and every screen had to be redone.
- **No borders, outlines, hairline rims or dark backdrop discs** unless asked. Separate with fill, spacing and type.
  Wide soft shadows read as borders too. Rings that are content (a thermostat dial) are fine. Why: an outlined chip
  and a disc behind a dial got an angry "stop with the borders".
- Locks, garage doors, car parts and routines: every guarded action goes through one shared slide-to-confirm card
  that shows progress until HA reports the result. Optional Face ID per device. The one inline exception is the
  doorbell/camera screen. Details and timeouts in `ui-behavior.md`.
- Status as pills with a dot; compact cards; gradients over hard bars.
- House mode (day, night, sleep) is a status pill, never a turn in a rotating warnings row. Keep one shared filter for
  that row on every surface. Why: "Sleep" showed between real warnings as "1 of 3" on one front end, and the owner
  asked why sleep was a warning.
- Light and dark mode follow the system, with a per-person override in Settings.
- **Test at the narrowest phone in the house** (about 360 pt on budget Android) for every new row of chips, labels or
  presets, and allow a layout switch below about 400 pt. Why: labels were cut off ("Inside humi…") on a family phone,
  while the 411 pt emulator and the owner's 440 pt phone both looked fine.
- One side inset for every block on a screen. Put a chart's scale label above the plot, not in its own column. Why:
  mismatched widths were flagged twice.
- Stat rows: size each column to its widest item, first flush left, last flush right, even gaps between, text
  left-aligned in each column. Why: columns left-aligned in equal thirds made the block "float left", and
  right-aligning the last column was also rejected.
- Reusable detail views get an "embedded" mode (no background, no card fill, no max width) for use inside a column
  that already has a panel. Why: a forecast view kept its own lighter panel and a 600 pt cap inside a tinted column
  and read as a card inside a card, twice.
- A fill bar behind a row (a light's level) lives in an absolutely positioned layer spanning the whole row and is
  sized as a percentage of that layer. Why: sized against the padded content, 100% stopped 24-42 pt short and every
  level drew too narrow.
- A screen meant to fit without scrolling uses flex, not spacers with a fixed or minimum height. Test by swiping empty
  areas in the tallest state. Why: a spacer added ~36 px with no room to fill and the tablet's car screen scrolled
  8-12 px.
- Don't dim a container that holds an action button; keep the button outside the dimmed layer. In confirmations, name
  both sides ("Move from line A to line B?"). Why: a working button inside a 55%-opacity box was reported as broken,
  and a tap on the wrong line's button was reported as "the switch didn't work".
- Don't group a box as one accessible element when it holds a tappable control; group only the text. Why: the grouped
  box hid its button from screen readers and from UI automation in tests.
- Check a control's fill against its card in numbers before shipping, and fix it in the shared theme. Why: a chip
  `#2A2B2C` on a `#212223` card (about 3% lighter) vanished, and the owner asked why the button matched the
  background.
- Period pickers name the kind of period ("Monthly · Day") once the arrows step past the named ones, with the exact
  period ("October 2026") in the subtitle. Never fall back to a vague word. Why: "Earlier" on a monthly chart told the
  owner nothing, and the same fallback sat on five screens.
- Brand marks: the service's own logo (favicon or app icon), not a generic glyph. If its hairlines alias at 16-24 pt,
  redraw the same mark with thicker strokes at 2-3x and check it on light and dark. Why: a generic icon was rejected,
  then the official favicon looked aliased at card size.

## Mockups

A mockup comes before any new screen or restyle, in Google Stitch or as a Claude Code artifact, approved before
code (`design-language` skill, `references/mockups-first.md`). Rules learned making them here:

- Build them from the app's real components, theme tokens, simulator screenshots and camera stills, and check that
  every element fits its width. Why: the first idle-screen mockups invented new avatar and lock styles and squeezed a
  door row to one door ("why did you change the style?").
- Sample colors from reference screenshots by counting the most common pixels at full resolution, not by eye on a
  scaled image. Don't build live-data pipelines for a mockup. Why: spot checks on scaled shots got the colors wrong, and
  time went into rendering live HA data.
- When the owner picks one variant ("on C…"), change only that variant. When a component moves out of its card, give
  it explicit sizes. Why: garage doors collapsed to zero width once their card was removed.
- A hero picture of a real object (the house, the car): ask for the owner's photo or render first. If you must draw
  one, trace it from a photo, compare each render with the reference yourself, and change approach after two misses.
  Why: six guessed passes at a 3D house were rejected; the owner's own render was accepted at once.

## Status colors

Keep them in one theme module with light and dark values. The dark set that worked:

| Token | Dark | Light | Used for |
| --- | --- | --- | --- |
| `ok` | `#01D780` | `#1F7A45` | secure, home, charging, healthy |
| `warn` / `moving` | `#F2B33D` | `#A8560A` | moving, attention |
| `danger` / `alert` | `#FF3A3A` | `#B42318` | open, unlocked, failed |
| `accent` | `#3E6BE2` | | selection, links |

- Doors: green secure, yellow moving, red open or unlocked.
- Chart series colors are a separate, color-blind-checked set (blue, orange, aqua in a fixed order) and are never
  status colors.
- Battery: red at 20% or less, yellow at 50% or less, green above; green with a bolt while charging. One small battery
  drawing (an SVG string) used by the map pins, the Family rows and sensor rows, so they can't drift apart.

## Shared modules, not copies

When the same visual rule shows up on two screens, it's one module, and other front ends mirror it with a comment
pointing back. Example: the Family list's colors.

```ts
/** The Family list's colors: the same on phone, tablet, Mac and TV. */
export const PICKED_ROW = '#2F6BE0';   // the picked row is solid blue (no grey, no glow)
export const HOME_GREEN = '#01D780';
export const MOVING_BLUE = '#5B9CFF';

export type PlaceStatus = { shared: boolean; offline: boolean; moving: boolean; home: boolean; picked?: boolean };

/** The where-they-are square's icon/text color: green home, blue moving, white elsewhere, dim when not sharing. */
export function placeTint({ shared, offline, moving, home, picked }: PlaceStatus): string {
  if (picked) return '#FFFFFF';
  if (!shared || offline) return 'rgba(255,255,255,0.4)';
  if (moving) return MOVING_BLUE;
  return home ? HOME_GREEN : '#FFFFFF';
}

/** The square's fill: its tint, faintly (0.18, or 0.08 when not sharing). */
export function placeFill(s: PlaceStatus): string {
  if (s.picked) return 'rgba(255,255,255,0.22)';
  const a = !s.shared || s.offline ? 0.08 : 0.18;
  const tint = placeTint(s);
  if (tint.startsWith('rgba')) return `rgba(255,255,255,${a})`;
  const n = parseInt(tint.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

/** The "Home · 9h" line: green home, blue moving, else the screen's muted text (null). */
export function subColor({ moving, home, picked }: PlaceStatus): string | null {
  if (picked) return 'rgba(255,255,255,0.9)';
  if (moving) return MOVING_BLUE;
  return home ? HOME_GREEN : null;
}
```

Why one module: the TV got a grey highlight, the owner asked for solid blue, and then asked for the same change "on
other surfaces". With one module per front end that was a few lines each, not a hunt.

## Maps

- iPhone: Apple Maps through MapKit JS in a WebView (needs a signed token that expires). Android: MapLibre/Leaflet with
  free vector tiles. A satellite toggle with imagery + labels.
- Render a new basemap in a browser in both themes and at street zoom before shipping. As of late 2026: CARTO's free
  tiles return "API KEY REQUIRED" watermarks; Esri's dark gray style has no points of interest and caps its zoom;
  OpenFreeMap's dark style has no POI label layers (copy them from its light style and recolor). Why: in turn, the
  owner saw no businesses, then no street names, then no POIs in dark mode.
- iOS ignores `user-scalable=no` in a WebView. Cancel `gesturestart` and `gesturechange` on the document. Keep embedded
  maps out of scroll views, or make them a still picture. Why: after a pinch the trip map stopped panning, and a map
  inside a scroll view was dragged away by page scrolls.
- People's faces as pins with their place and time under them ("Home · 3h") and a battery badge.
- Pins glide along a path between updates (pace = remaining path / average update spacing, capped at 2 minutes; jump
  after 6 minutes of silence or more than 20 km), and never move slower than the person's reported speed. Why: iOS
  delivers fixes in batches; a fixed short animation per fix made pins surge, and a slow glide crawled at a few mph
  while the badge read 34 mph.
- Tune pin motion on a side-by-side replay page (old vs new) fed by recorded tracker history: a watched drive, batched
  background fixes and sparse passive fixes. Why: it showed both the surge and the crawl without waiting for a real
  drive.
