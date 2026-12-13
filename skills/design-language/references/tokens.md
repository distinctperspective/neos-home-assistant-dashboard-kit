# Tokens: the actual values

Every value here is copied from the source apps (phone theme module, the tablet's night palette, the Mac's theme and
night screens, the TV views). Keep them in **one theme module per codebase** (a `theme.ts`, a `Theme.swift`) and name
them by meaning. A screen that needs a new value adds a token; it doesn't type a hex.

## Core palette (dark: the car-app palette)

Sampled from car-app screenshots by counting the most common pixels at full resolution (spot checks on scaled shots
got the colors wrong).

| Token | Dark | Light | Meaning |
| --- | --- | --- | --- |
| `bg` | `#161718` | `#F4F5F7` | The page. Near-black, not pure black, not blue-black. |
| `card` | `#212223` | `#FFFFFF` | A panel that floats, a row group's 2 pt divider, a face placeholder |
| `cardBorder` / `hair` | `#2C2C2C` | `#E1E5EA` | 1 pt hairline between rows, a chart's baseline. Never an outline. |
| `text` | `#F3F3F3` | `#12161C` | Titles and values |
| `muted` | `#8A8B8B` | `#5B6472` | The line under a title, labels, units, times |
| `caps` | `#B4B5B6` | - | ALL CAPS names under values (night surfaces, dark only) |
| `accent` | `#3E6BE2` | `#2F5FB3` | Links, selection, cooling, inside temperature |
| `span` | `#5B86F0` | `#2F5FB3` | A several-day calendar event's bracket and line |
| `ok` | `#01D780` | `#1F7A45` | Secure, home, healthy, charging, switch on |
| `okBg` | `#0F2A1E` | `#E2F4E9` | A pill's fill behind ok text |
| `warn` / `moving` | `#F2B33D` | `#A8560A` / `#8A6100` | Attention; a door moving; thermostat off |
| `warnBg` / `movingBg` | `#2A2214` | `#FFF1E0` / `#FFF6D6` | Pill fills |
| `danger` / `alert` | `#FF3A3A` | `#B42318` | Open, unlocked, failed, low battery |
| `alertBg` | `#2E1719` | `#FDECEA` | Pill fill behind alert text |
| `heat` | `#FF9F5A` | - | Heating (night surfaces) |
| `lightOn` | `#FFD59A` (phone) / `#F2C14E` (night "warm") | `#7A5300` | A lit room's icon, warm button text |
| `lightOnBg` | `#2A2416` | `#FFF4D9` | |
| `chipBg` | `#3A3B3D` | `#E3EEFF` | A chip or square on a card (was `#2A2B2C`: vanished on `#212223`) |
| `chipText` | `#F3F3F3` | `#1E4C99` | |
| `sheet` | `#1E1F21` | `#FFFFFF` | Bottom sheets (the confirm sheet uses `bg` itself) |
| `nav` | `#161718` | `#FFFFFF` | Tab and nav bars: the same as the page, no seam |

The `warnBorder`, `movingBorder`, `alertBorder`, `lightOnBorder` tokens (`#8A6A2A`, `#6E2A2E`, `#5C4A1E`) exist only
for a pill that is **active** (its sheet is open). Don't use them as outlines anywhere else.

### Night surfaces' extra fills (tablet night layout, Mac, TV)

All dark, all fills, never outlines.

| Name | Value | Use |
| --- | --- | --- |
| `fill` | `rgba(255,255,255,0.09)` | Buttons, the stop boxes on a trip timeline, a Details button |
| `fillOn` | `rgba(255,255,255,0.22)` | A pressed-in toggle; the place square in a picked row |
| `selected` | `rgba(255,255,255,0.07)` | The menu's current row; a hovered or pressed list row |
| `pressed` | `rgba(255,255,255,0.04)` | Press feedback on a menu row |
| `nightCard` | `rgba(255,255,255,0.05)`, radius 12, pad 16 | A plain card on the night ground |
| `tint` | `rgba(22,23,24,0.78)` | A column laid over the house photo or a map |
| `floatCard` | `rgba(22,23,24,0.94)` | The tablet's list card floating over the full-screen map |
| `button` | `#2E2F30` | Solid button fill on a `#212223` panel |
| `readout` / `step` | `#2A2B2C` | A chart's touch readout box. Not for chips on a card (too close). |
| `on` / `empty` / `outline` | `#3F3F42` | The chosen period button; an empty bar; the phone's outlined button stroke; a sheet grabber |
| `track` | `#34353B` (`#333333` energy) | Slider and bar tracks |
| `mapBg` | `#1B1D22` | Behind a dark map while tiles load; the map scrim's color |
| `rail` | `#45464C` | A timeline's vertical line |
| `dots` | `#48484A` | The two dots between a trip's start and end |

## Status and meaning colors

| What | Color | Notes |
| --- | --- | --- |
| Door / lock / garage: secure | `#01D780` | Locked, closed |
| Door: moving | `#F2B33D` | Locking, opening, closing |
| Door: open or unlocked | `#FF3A3A` | Also "jammed" |
| Offline / unknown | `muted` | An offline lock isn't "open" |
| Person home | `#01D780` | Place square, "Home · 9h" line |
| Person moving | `#5B9CFF` | Blue, not the door's yellow |
| Person elsewhere | `#FFFFFF` | |
| Person not sharing / offline | `rgba(255,255,255,0.4)` | Row at 0.5 opacity; away faces at 0.45 |
| Picked row | `#2F6BE0` solid | Text and icons white; the square's fill becomes `fillOn` |
| Place square fill | the tint at 0.18 (0.08 when not sharing) | |
| Thermostat heat / cool / off | `#FF9F5A` / `#3E6BE2` / `#F2B33D` | |
| House mode / thermostat mode accent | `#B48CF2` | |
| Wi-Fi experience | >= 80% `#01D780`, >= 50% `warn`, else `alert` | |
| Generator ready / running / warning | `#01D780` / `chipText` / `warn` | Offline `muted` |
| LIVE | `#E5383B` | Camera pill |
| PLAYBACK | `#3D7BF2` | Camera pill |
| NOT LIVE · LOADING | `#5A5F68` at 0.92 | Grey, with a spinner |
| Package | `#F2C94C` | Timeline kind, camera events |

Timeline kinds: package `#F2C94C`, door `accent`, garage `warn`, people `ok`, car `#B48CF2`, climate `#4FC7C0`, motion
`lightOn`, warning `alert`, mode `chipText`, anything else `muted`. One function per codebase returns these.

### Battery (phone, people, car, sensors)

Red at 20% or less, yellow at 50% or less, green above; **always green while charging**, with a white bolt. One small
battery drawing (an SVG string, 13 x 8: a 1 pt outline that is the battery's own shape, a nub, a fill to the level) is
used by map pins, list rows and sensor rows so they can't drift.

```ts
export const batteryColor = (level: number, charging = false) =>
  charging ? '#01D780' : level <= 20 ? '#FF3A3A' : level <= 50 ? '#F2B33D' : '#01D780';
```

### Charge bar

Track `rgba(255,255,255,0.12)`, fill the battery color, the charge limit a 2 pt tick in `rgba(255,255,255,0.7)`.
While charging: a white beam sweeps across the fill (details in `components.md`) and the fill glows in its own color
(shadow at 0.8, radius 10 on the TV). The car's charge-limit slider: battery green (red at 20% and under), the limit a
white handle, 50-100%.

### Chart colors (never status)

Categorical series, color-blind checked, always in this order: dark `#3987e5`, `#d95926`, `#199e70`; light
`#2a78d6`, `#eb6834`, `#1baf7a`. Energy parts: power `#3E6BE2`, car charging `#FFFFFF`, water `#3AB8E6`. Water price
tiers 1-4: `#01D780`, `#F7D83B`, `#FF8126`, `#FF3A3A`; base fee `#5B7FA6`.

Temperature lines (like Apple Weather): a vertical gradient mapped onto the axis from these stops (°F):

| 20 | 40 | 55 | 65 | 75 | 85 | 98 |
| --- | --- | --- | --- | --- | --- | --- |
| `#5e9cf5` | `#5ac8e8` | `#9bd39a` | `#d9d36a` | `#f5b83d` | `#f38a2e` | `#e8553a` |

### Per-thing accent colors (phone Home)

Room icons, one color per room (dark): `#3987e5`, `#9b7bf0`, `#e06fa8`, `#e8743f`, `#22b07e`, `#7cc24f`, `#2bb3c9`,
`#c08a5a`, `#f0786b`. Card icons: calendar `#b48cf2`, water `#3ab8e6`, energy `#f5b83d`, night `#8a9cff`, charger
`#2bb3c9`. Status icons (network, server, doors) keep their status colors instead. A lit room's icon turns `lightOn`.

### Switches

Night surfaces: on `#01D780`, off `#3A3B3D` (asked: "green for on and grey for off"). The phone's row switch still
uses `#3368FF` on / `#6B6B6D` off with a white thumb, an older choice; for a new build pick the green/grey pair on every
surface.

## Gradients

| Gradient | Exact values | Why |
| --- | --- | --- |
| **Horizon glow** (night) | Radial/elliptical, center at 62% across and 10% **above** the top, radius 72% of the size: `#7C6788` at 0.55 → `#4B4057` at 0.3 (stop 0.45) → `#161718` at 0 (stop 1). Over a `#161718` fill. | The car app's "horizon dusky look background that is sort of circular gradient": mauve over the top, right of center |
| **Horizon glow** (day mode) | Same geometry: `#5B8FD6` at 0.7 → `#2F5482` at 0.4 → transparent | "make the sky more blue during the day"; pairs with a daytime house photo |
| **Vignette** (Mac, TV) | Elliptical, center (0.66, 0.36), radius 0.8: black 0 → 0 at 0.45 → 0.45 at 0.75 → 0.75 at 1 | "make this part darker gradient to transparent": darker toward the left and foot, clear around the house |
| **Stars** (after sunset only) | 46-110 white dots, 1-1.6 pt (some 2.6 on the phone), opacity 0.18-0.85, in the top ~60% only, fading lower; a fixed seeded scatter | Same sky every frame; stars only when the sun entity is below the horizon |
| **Menu shade** | Left to right over the 300 pt menu: black 0.6 → 0.3 → 0 | The car app's iPad menu is darker: "at least a gradient from left edge" |
| **Photo top fade** (phone Home) | `bg` → `bg` at 0.9 (stop 0.16) → transparent (0.42), over the top 60% | The house photo melts into the header |
| **Photo bottom fade** | transparent → `bg` over the last 100 pt (phone), or `bg`00 → `bg`CC (0.6) → `bg` over the bottom 17-30% (tablet) | "a 100px fade on bottom" |
| **Camera name scrim** | black 0 → 0.75 at the bottom; 28 pt (40 large) of fade above the name | "no hard black bar" |
| **Camera header / footer scrims** | Top: black 0.7 → clear. Bottom: clear → 0.55-0.85 | Controls readable over video |
| **Map top scrim** | `bg` at 0.95 → 0.6 → 0 over 120 pt | Counts written over the top of a map |
| **Area chart fill** | Series color at 0.28 → 0 top to bottom, under a 1.6 pt line | Depth without a box |
| **Light halo** | Radial, the light's color at 0.4 → 0 | A light's detail screen: the bulb glowing in its color |
| **Light row fill** | The light's color at 20% (`33` alpha), as wide as the level; several colors blended, each peaking at the middle of its share | "this needs to show as a smooth gradient" |
| **Light row tint** | One color: `2E` → `0F` (0.45) → clear (0.8); up to three colors at `33`/`1F`/`12` | Rows tinted by their lights |

## Opacities

| Use | Value |
| --- | --- |
| Pressed | 0.6-0.75 (rows 0.6, buttons 0.75, Mac `Plain` style 0.7) |
| Disabled | 0.4-0.45 |
| Away face | 0.45; offline row 0.5 |
| Label text shadow over a photo | black 0.8, radius 5 |
| Hairline on a photo (house labels) | white 0.5, 1 pt |
| Floating card shadow (TV) | black 0.35, radius 18, y 6 (a shadow on a floating card is fine; beside an object it reads as a border) |
| Flashing pill | 1 → 0.35, 700 ms, repeating |

## Corner radii

| Thing | Radius |
| --- | --- |
| Pills, slide-to-confirm track and knob, night buttons | full (999 / capsule; 22 at 44 pt tall) |
| Bottom sheet top corners | 16 |
| Floating list card (tablet) | 16; TV 24 (frosted) |
| Tinted column, night margin standard | 14 |
| Night card, period menu, energy card | 10-12 |
| Details button, stop boxes, picked row, readout | 8 |
| Place square, outlined button, map float button | 6 |
| Tick bar ticks | 2 |
| TV quick-action tile | 22 |
| Sheet grabber | 54 x 5, radius 3, `#3F3F42` |

## Spacing

**Night margins** (tablet `NM`, Mac `NightMargin`; one standard, asked for after "margin standards need to be set"):

| Key | Value | Meaning |
| --- | --- | --- |
| `edge` | 26 | Content in from the left and right |
| `top` | 50 | Every screen's content from the window top |
| `bottom` | 24 | From the bottom |
| `gap` | 26 | Between columns |
| `cardV` | 50 | Above and below any card that stands on its own ("50px top and bottom margin on the family list card and other cards as well") |
| `float` | 18 | A card floating over a map, from the edges it touches |
| `radius` | 14 | Those cards' corners |
| `pad` | 18 | Inside them |
| `menu` | 300 | The left menu's width |

**Phone:** side inset 26 for content and sheets; the header row is 8 in, with a 44 x 44 back target holding a 30 pt
chevron and the title 6 pt after it. One side inset for every block on a screen.

**TV:** 60 around a floating card; 36 side padding on the info band; 18 between tiles; rows 70 tall.

## Type

System font only (San Francisco / Roboto). Numbers always tabular (`fontVariant: ['tabular-nums']`,
`.monospacedDigit()`).

| Role | Phone | Tablet / Mac night | TV |
| --- | --- | --- | --- |
| Screen title | 21 / 500 | 24 / 500 | 28 / 500 (section heading) |
| Line under title | 14 muted | 14 muted | 21 muted |
| Section title | 18 / 500, text color | 20 / 600 (a card's title) | 28 / 500 |
| Row title | 17-18 / 500 | 17 / 500 | 24 / 600 |
| Row sub line | 14-15 muted | 13-14 muted | 21 muted |
| Hero number | 84 / 200, tracking -3 (weather), -2 (set point) | same | - |
| Big clock | - | 168 / 300, tracking -5, line height 165 | semibold, sized to the band |
| Stat label / value / unit | 17 / 500 muted; 36 / 600 (28 small), tracking -0.5; unit 22 / 600 (18 small) | same set | - |
| Price on a Last Charge card | 40 / 600 | 40 / 600 | - |
| House label value | - | 18 / 500, ALL CAPS, status color | - |
| Small caps name | - | 10.5 / 500, tracking 1, `#B4B5B6` | - |
| Section label (older Mac cards) | - | 12 / 600, tracking 0.8, muted, ALL CAPS | - |
| Pill label | 13 / 700 | 13 / 700 | LIVE 24 heavy, tracking 1.5; tile badge 15 heavy |
| Button | 15-17 / 500 | 15 / 500 | 30 / 600 (tile name) |
| Ticker | 18 / 500 in the alert's color (16 plain) | same | - |

## Icons

**Material Design Icons** everywhere, called by the same names (`lock`, `lock-open-variant`, `garage`,
`garage-open`, `chevron-left`, `weather-partly-cloudy`, `ev-plug-tesla`, `lightning-bolt`, `map-marker`, ...).

- **Phone and tablet (Expo):** `@expo/vector-icons/MaterialCommunityIcons`; type icon props as
  `ComponentProps<typeof MaterialCommunityIcons>['name']` so a typo fails the typecheck.
- **Mac and TV (SwiftUI):** bundle `MaterialCommunityIcons.ttf` and its glyph map JSON (name → code point) from the
  same npm package, register the font with Core Text at launch, and draw an `Icon("lock", size: 20)` view that
  renders the code point as text in that font. Keep a small hard-coded table for the common names and fall back to
  the JSON; an unknown name draws a fallback glyph instead of crashing. Hide icons from accessibility.
- **Widgets and watch:** SF Symbols where a Material icon isn't bundled, plus the brand images (the car maker's
  logo, a generator maker's logo) as template images kept in full color with `.widgetAccentedRenderingMode(.fullColor)`
  (see `watch-widgets`).
- **The thing's own picture beats a glyph.** A service's own logo (favicon or app icon) for a service row; the real
  charger in a charge card; the car picture that matches what it's doing.
- **Size icons optically.** The icon font draws each glyph in the same square but fills it differently: at one size
  the lock stood 37 pt, the garage 27 and the camera 25. For a row of equal buttons, keep a per-icon size and a small
  vertical shift so they all stand ~32 pt tall on one baseline (lock 33, garage 47 shifted -5.5, camera 43 shifted
  -2.2, bulb 36). Why: "these are not even sizes. the icon heights."
