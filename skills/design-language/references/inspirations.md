# Inspirations: what was taken from where

The look was built by putting the owner's screenshots of other apps beside the house apps and copying patterns, not
pixels. This file lists only what the source code and its comments show. Where something is uncertain it says so.

## How to borrow from a reference app

1. **Screenshot it at full resolution** on the device the owner uses it on (phone and iPad differ).
2. **Sample colors by counting pixels**, not by eye: take the most common colors in each region at full resolution.
   Spot checks on scaled screenshots got the colors wrong.
3. **Measure type off the screenshot** (label, value, unit sizes in points) and write them into one shared set of
   sizes. The stat sizes in `tokens.md` were measured this way after "card fonts sizes don't match ours app wide".
4. **Mock it up from the app's own components and tokens** first, approved before building (mockup rules in
   `expo-phone-tablet/references/design.md`).
5. **Adapt, don't clone:** the car's picture becomes the house photo; the car's parts become the house's doors, lights
   and gear. Never copy a brand's logo or name onto the app's own screens.

## The Tesla app, phone

The whole phone app was restyled on one branch "in the Tesla app's style", screen by screen from approved mockups.

| Car app screen | What was taken | How it was adapted |
| --- | --- | --- |
| **Palette** (every screen) | Near-black ground `#161718`, `#F3F3F3` titles, `#8A8B8B` detail text, `#212223` cards, blue `#3E6BE2`, green `#01D780`, red `#FF3A3A` | Became the dark theme on every surface; light mode kept for the phone only |
| **Home** (car picture, controls, rows) | The car picture at the top, a row of quick controls under it, then one plain row per area with a line of what it's doing | The house photo where the car would be, fading into the page; four per-person quick buttons; one row per part of the house, each opening its own screen |
| **Home at night** | Stars in the sky above the picture | A fixed scatter of stars over the top of Home after sunset |
| **Menu** | Who's signed in at the top, then flat rows with an icon, a title and a muted line; plain section titles; hairlines | The Settings screen ("Menu"), and the pattern for every list screen |
| **Screen headers** ("Charge Stats / Last 31 Days") | Back chevron, title and a muted line, left-aligned | The shared header on every screen; centered headers were all redone |
| **Charge Stats** | An inset rounded map with counts written over its top on a fade; share of energy by place (Home / Supercharger / Other) as whole percents; two tiles (charged / spent), the chosen one filled, the chart following it; thin stacked bars; a Month / Year / Custom menu | Charge Stats for the car, then the same parts on Energy and Water (tick bar, stacked bars, period picker) |
| **Last Charge** and the **Wall Connector callout** | Date, place with pin, price as the big number, energy and rate under it, the charger pictured at the right, one Details button | The Last Charge card (phone, tablet, Mac) with the home charger or a public charger pictured |
| **Trip planner** | Start as a navy disc with a white ring and blue middle, end as a grey pin (red with a bolt at a Supercharger), two dots between, each stop in a filled box | Car trips first, then every person's trips and their maps ("i love the look of this ... add that timeline look here") |
| **Map pins** | Home (blue house), Supercharger (red bolt), Other (grey plug) | Charge-location pins on every surface |
| **Climate** | A big thin set point; a top-down cabin with the back button floating over it | Weather's big thin temperature; Climate shows the house plan with room names and temperatures only, back floating over it; the thermostat's controls "Tesla style" |
| **Charge limit slider** | Battery in green (red at 20% and under), the limit as a white handle | The car's limit slider, 50-100%, confirm on release |
| **Labels on the car** ("4.7 kW · 97%" over "POWERWALL") | A value over a small caps name, hanging on a thin line to the part | The house labels on the night Home, with status colors on the value |
| **Dashcam Clips / clip player** | Clips listed by date; the player panel: time left, red action right, a full-width grey button; screens slide over from the right | Camera Clips and the camera screen ("should be a slide over not slide up") |
| **Buttons** | Thin grey outlined buttons; toggles filled when on, outlined when off | The phone's outlined button and toggle buttons (the only outlines kept) |
| **Widget** | Name, battery and range with a thin bar | The car card on Home |
| **Efficiency unit** | Wh per mile as the default | One house-wide unit switch, Wh/mi by default |
| **Car map** | Dark style, doesn't pan or zoom | The car's map is a still picture inside a scroll view |
| **Timeline** | (Owner's request: "timeline events Tesla style") | Newest first, grouped by day, dots or faces on one rail; uncertain which car-app screen it was compared with |

## The Tesla app, iPad

The tablet's night layout and the Mac's Home were rebuilt after it ("the same setup" on both).

| Car app (iPad) | What was taken | How it was adapted |
| --- | --- | --- |
| **Layout** | A menu down the left, the selected screen beside it | A 300 pt menu with the screen on the right; Home is the stage with the house photo |
| **Menu panel** | Darker than the rest | A left-to-right black gradient (0.6 → 0.3 → 0) over the menu ("at least a gradient from left edge") |
| **Background** | The "horizon dusky look ... sort of circular gradient" | The horizon glow in `tokens.md`: mauve over the top right, fading to near-black; blue in day mode; a darker vignette toward the left and the foot on the Mac and TV |
| **Callouts on the car** | Small caps labels on thin lines | House labels revealed up and concealed down around the house's moves |
| **Car name at the top** | The car's name in large type | The idle screen puts the big clock there |

The tablet is an Android tablet, so "iPad" here means the car app's tablet layout, carried to the Android tablet and
the Mac.

## The Starlink app

**No comment in the source cites the Starlink app as a design reference.** What the source does show:

- **Service logos:** on the Internet screens, each internet line's row uses that provider's own logo, "like
  Starlink's" (the satellite service's row already showed its logo; the fiber lines were given their favicons to
  match). This is the only Starlink-attributed design choice found.
- **The Network screens** (phone, tablet, Mac) are attributed to "the tesla apps" in their comments, not Starlink:
  the line in use large at the top, the other services as rows, the picked service's figures in a tinted column, its
  speed test as big thin numbers, ping and traffic as area charts (1.6 pt line, color fading 0.28 → 0) with a drag
  readout, range chips across the top.

If the owner considers the Network screens Starlink-inspired, those are the patterns to keep; whether any of them
came from the Starlink app (phone or iPad) is **uncertain** from the code alone. Ask before adding Starlink-specific
patterns (for example its dish status visuals or obstruction map); none are in the source.

## Other references named in the source

- **Clime** (from an "inspiration board"): the camera event scrubber, a band of the last days' events with each
  event's still on it, drag to scrub, pinch to zoom from days to minutes, nothing floating over the picture.
- **Bump** (same board): the badge under each face on the family map, "Home · 3h", and the battery at the top right.
- **Apple Weather:** one day of a metric as a smooth line over a gradient fill with condition icons along the top;
  temperatures colored by a blue-to-red scale (`tokens.md`).

## Motion taken or invented

- From the car app: screens slide over from the right, not up.
- Asked for on top (not attributed to a reference app in the source): the charge bar's moving light while charging;
  labels that rise and drop in step with the house's moves; the house photo gliding between screens
  ("the house should move morph not slide in screen"), blurred and dimmed behind screens that don't show it; rolling
  clock digits with a flashing colon; a ticker that rolls up every 10 s; new timeline events sliding in at the top.
