# A lit 3D floor plan of the house

The Mac app draws the house in RealityKit: rooms glow when their lights are on, doors and the garage show their state,
the car sits in the garage. The tablet draws the same plan with Three.js in a WebView; its page, build and app bridge
are in the `expo-phone-tablet` skill (`references/tablet-kiosk.md`). Both read one exported layout, so they never
drift. The lighting and model rules below apply to both; the WebView is lighter still (shadowless lights only).

## Tracing the layout

- Build the plan from a photo or builder drawing with a grid laid over it, and measure every wall to the grid. Why:
  the first by-eye tracing put rooms in the wrong places with the house upside down, and had to be redone from
  gridded measurements.
- Confirm which side is the front (street, driveway) with the owner before drawing anything.
- Keep room labels a fixed screen size while zooming.

## Models

- Keep the house frame (walls, floors, room shapes) procedural, built from the layout coordinates in code. Why:
  per-room glow and state colors hang off that geometry; moving the whole house into Blender would have broken them.
- Build detailed props (doors, the car, the charger, fixtures) with headless Blender Python scripts kept in the repo
  (`blender -b -P make_charger.py`). Export USDZ for RealityKit and GLB for the web. Name the parts the app recolors by
  state (`status_light`, `door_panel`) and look them up by name. Why: code-only boxes looked blocky.
- Render each export in Blender and check pivots and hierarchy before wiring it into the app. Why: preview renders
  caught louvers and a status light rotated around the wrong pivot, detached from the unit.
- Preparing a detailed model for a lit plan view:
  - Replace see-through glass with a solid dark tint. Why: clear glass rendered white.
  - Decimate only wheels, tires and plain plastics; leave paint and trim at full detail. Why: thinning the paint layer
    let a dark layer underneath show through in black patches.
  - Drop the ground plane, cameras, interior and scene lights from the export.
- Orientation:
  - RealityKit already converts a Blender (Z-up) USDZ to Y-up. Check the loaded orientation before adding a rotation.
    Why: the house lay on its back because the code rotated it a second time.
  - In Blender scripts, apply the rotation of an imported OBJ (Y-up) before selecting any geometry by position. Why: a
    wheel-finding script deleted the wrong faces.
- When the request is a photoreal copy of a specific product, see `visual-assets.md` first.

## Lighting

The renderers silently drop lights past a budget, and which ones they drop can change from launch to launch, so leaks
look random.

| Renderer | Budget that held |
| --- | --- |
| RealityKit (Mac) | about 16 drawn lights, about 12 casting shadows |
| SceneKit | about 8 lights per node; attenuated lights ignore `categoryBitMask` |
| Three.js in a WebView | shadowless lights only (see `tablet-kiosk.md`) |

- One real light per switch, not per bulb. Draw every other lamp as an emissive bulb plus a painted pool on the floor
  and a wash on the wall. Why: one light per bulb (~30) left rooms dark; past the shadow budget RealityKit dropped
  shadows from lights of its choosing, so they shone through walls.
- Don't rely on SceneKit lights for a multi-room plan; paint each room's light into its floor and wall materials. Why:
  an office light lit the hallway through the wall (category masks were ignored), and one of two identical driveway
  lamps lit nothing (over the per-node limit).
- Never merge lamps from different switches into one light. Why: a light mixes its lamps' colors by brightness, so a
  bright purple accent lamp sharing a light with dim hall lights turned the whole hall purple.
- Put a room's one shadow-casting light over the main object (the car), not at the average of its fixtures. Why: a
  garage light at the average of three tubes threw the car's shadow sideways across the next bay.
- Disable a room's light when its lamps are off; don't set its intensity to 0. On hover, brighten the room's existing
  light; don't add one. Make low ambient fill lights shadowless. Why: a 0-intensity light still takes a shadow slot,
  each hover added another, and three hovered rooms pushed the scene past the budget so light leaked under walls.
- Light dark rooms with a very dim real directional light from high and to one side, so faces and shadows still read.
  Why: a uniform 1% emissive glow turned black into flat grey with no detail, and the owner rejected it at once.
- Make things that must keep their color (a charging cable's pulses) self-lit, with soft, wide bands. Why: narrow,
  bright, lit pulses washed out to yellow-white dots under the garage light.

## Idle cost (RealityKit)

RealityKit never idles: a still scene used about half a core.

- After a moment of stillness, replace the view with a snapshot image of itself and stop drawing. Wake on pointer
  movement, drag or a state change, and route every press through "wake first, then handle". Why: the first resting
  version read presses as drags on the window's title strip, and rotating stopped working.
- Keep animating only while the window is visible (occlusion, see SKILL.md).
- Measure with `top -l 2`, not `ps` (see `swiftui-pitfalls.md`, "Measuring CPU").

## RealityKit gotchas

- Don't use `BillboardComponent` in a scene whose entities are removed and re-added (every wake). Turn camera-facing
  glows toward the camera yourself each frame. Why: after 10 hours of re-adding entities, the app crashed with a null
  pointer inside RealityKit's billboard system.
- Give every generated mesh a material. Why: a cord mesh with none rendered magenta, but only in the unplugged state,
  so it went unnoticed.
- Check each API's minimum macOS before using it, or guard the call: mesh generators such as the cylinder need
  macOS 15.
- Write `RealityKit.Entity` when the app has its own `Entity` type (HAStore does), or the compiler picks the wrong one.
