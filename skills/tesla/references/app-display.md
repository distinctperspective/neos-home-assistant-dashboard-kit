# Showing the car in the apps

One constants object per app holds every id and picture path (`TESLA` in TypeScript, `HA.Tesla` in Swift). Comment
each derived id with the package file it comes from, so nobody "fixes" it back to the car's raw sensor.

## The car picture

Three transparent PNGs, each with its soft ground shadow baked in, so the apps draw no shadow of their own. Serve
them from `/config/www/` as `/local/...` and add `?v=N`; bump N when a file is replaced, because apps cache by URL and
kept showing the old car.

| View | When | Shape (source renders) |
|---|---|---|
| Rear three-quarter, cable on the ground | cable in **and** charge state `charging` or `starting` | 1600 × 723 |
| Front three-quarter, lights on | `sensor.car_parked` is `driving` | 1600 × 714 |
| Side view | everything else, including plugged in but done | 1600 × 573 |

```ts
export type CarView = 'plugged' | 'driving' | 'side';
export const carView = (cable?: string, parked?: string, charging?: string): CarView =>
  cable === 'on' && (charging === 'charging' || charging === 'starting') ? 'plugged'
    : parked === 'driving' ? 'driving' : 'side';
```

```swift
static func image(cable: String?, parked: String?, charging: String?) -> String {
  cable == "on" && (charging == "charging" || charging == "starting") ? pluggedImagePath
    : parked == "driving" ? drivingImagePath : imagePath
}
```

- **Charging only, not "plugged".** It was "cable in" first; after a charge finished the rear view stayed up and read
  as still charging.
- **Same rule everywhere.** The TV first showed the driving shot every time. Put a comment on each copy naming the
  others.
- **One canvas for every state version.** Crop parked, driving and plugged-in pictures (and any day/night versions)
  to the same canvas size and position, so switching moves only the part that changed. Why: versions cropped to
  different frames made the car jump when the cable went in. (The earlier fix, giving the taller rear view a taller
  box, is no longer needed once the canvases match.)
- **Anchors belong to the image they were measured on.** Keep each screen's label and callout anchors next to the
  picture they were measured against, and when a picture changes, re-measure every screen that pins labels to it.
  Search for every anchor table, not just the one you remember. Why: after a new house photo the Home screen labels
  were updated, but the Energy screen kept its own anchors for the old photo, and its line pointed at nothing.
- **Switch live.** Key the image view by its path (SwiftUI `.id(path)` + `.transition(.opacity)`), so a new state
  loads the new picture and fades it in rather than keeping the old one.
- **Fallback.** If the image fails to load, show an icon (`car-electric-outline`), not an empty box.

### Per-device override

Press and hold the car (450 ms) to pick Auto, Side, Driving or Plugged. Store it on the device (SecureStore on the
phone, UserDefaults on the Mac) and apply it before HA's rule: `pick === 'auto' ? carView(...) : pick`. It's a way of
showing the car, not a fact about the house, so it is the one picture decision that isn't HA's.

## Status words

From `sensor.car_charge_state`, falling back on the cable when the state is unknown:

| State | Words | Tone |
|---|---|---|
| `charging`, `starting` | `Charging · 11 kW` (kW rounded; just `Charging` when power is 0/missing) | active |
| `complete` | `Charged` | ok |
| `stopped` | `Plugged in` | off |
| `no_power` | `No power` | warn |
| `disconnected` | `Not plugged in` | off |
| other, cable `on` | `Plugged in` | off |
| other, cable `off` | `Not plugged in` | off |
| other | `Asleep` | off |

Place: `binary_sensor.car_home` on → "Home"; else the tracker (`not_home` → "Away", a zone → its name, unavailable →
nothing). The home card line: `Charging · 11 kW · Locked`, or `Parked · Plugged in · Locked`.

## Charge numbers without new rows

- **While charging:** `11.5 kW · 48 A` on the same line as the percent, right-aligned, in the charging green. kW from
  `sensor.car_charge_power` (one decimal), amps from `sensor.car_charger_current` (whole).
- **While plugged in (charging or done):** `12.3 kWh` appended to the status line: `Charging · At Home · 12.3 kWh`.
  From `sensor.car_charge_energy_added`, one decimal.
- **Detail screen** has room: `11.5 kW · 48 A · 240 V · +30 mi/hr` under the bar while charging; when not,
  `12.3 kWh added during last charging session`. Title line: `Charging · 12.3 kWh added · Full in 1h 20m`.
- **Full in:** count down from `sensor.car_full_at` with the app's clock, ticking once a minute only while charging.
  `<1m` under a minute; nothing once it's past.

The tablet and TV cards have fixed heights; the ask for the kWh line was "try not to add another row". Ride on lines
that already exist.

## Charge bar

```ts
export const BATTERY_LOW = 20;
export const BATTERY_MID = 50;
export function batteryColor(level: number, charging = false): string {
  if (charging) return '#01D780';
  return level <= BATTERY_LOW ? '#FF3A3A' : level <= BATTERY_MID ? '#F2B33D' : '#01D780';
}
```

- Red at 20% or less, yellow up to 50%, green above. **Always green while charging**, like Tesla's own app; the beam
  is what says "charging", not the color.
- One function, imported everywhere (bar, battery icon, map pills). The phone's bar stayed red/green after the TV
  got the yellow band because it had its own copy.
- Fill animates from empty when shown (1.1 s ease-out), and slides on change (0.8 s ease-in-out).
- **Beam while charging:** a soft white band sweeps left to right across the fill only (clip to the fill), every
  1.6 s with ease-in-out. Phone: a 0→45%→0 white gradient, 80 px wide (40 on the compact home bar). TV: "not visible
  enough" at that strength, so full white, 170 px wide with a 44 px solid core, blur 1.5, `plusLighter` blend so it
  brightens the green instead of washing it out, plus a soft green glow around the fill.
- Thin tick at the charge limit when it's between 1 and 99. On the detail screen the limit is a draggable handle
  (50-100, a tick haptic per percent, sent once on release, then slide-to-confirm).
- Percent text: whole number rounded up.

## Controls

- Every control (lock, climate, frunk, trunk, charge port, Sentry, flash, honk, charge limit) asks with a
  slide-to-confirm, then shows the new state at once and rolls back if the car says no or 45 s pass.
- `unavailable` → disabled. `unknown` → disabled, except buttons (a never-pressed button reads `unknown`).
- Climate on = `climate.turn_on`; accept `heat_cool`, `heat`, `cool` or `auto` as "on".
- Disable everything while the app isn't connected to HA, and dim the card.
