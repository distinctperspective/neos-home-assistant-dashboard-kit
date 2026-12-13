# SwiftUI pitfalls in the Mac app

Each of these shipped once and broke something the owner could see. Most also apply to the tvOS build when the view
code is shared.

## Color, layering and hit testing

- On a hand-painted dark UI, set the text color at the root (`.foregroundStyle(theme.text)`, or
  `.preferredColorScheme(.dark)`). Why: text with no color of its own came out dark on black.
- Hide scroll indicators on the window's root view **and again on every sheet** (`.scrollIndicators(.hidden)`). Why:
  sheets don't inherit it; with macOS set to "always show scroll bars", bars and their gutter appeared in every sheet.
- Add `.allowsHitTesting(false)` to decorative layers (background photos, gradients, fades), above all ones drawn larger
  than their frame and `.clipped()`. Clipping hides the overflow but not its hit area. Why: the cropped-off part of a
  header photo covered the columns below and swallowed every click on the panel.
- Give every slide-in screen, sheet and confirm overlay an explicit `.zIndex` above the content it covers. Why: a view
  being removed loses its implicit place in the stack, so detail screens, the camera sheet and slide-to-confirm slid in
  correctly but slid out behind the home page.
- When a chart draws in behind a mask or clip, apply it only while the draw-in runs and remove it afterwards. Why: once
  a draw-in was added, every chart stayed clipped to its frame, and the hover value and time drawn above the plot
  vanished on every chart (the cursor line still showed, which made it look like a data problem).

## Animation and CPU

- Run looping effects (pulses, shimmers, charging stripes) as Core Animation layer animations in a small
  `NSViewRepresentable`, and isolate canvas-drawn effects (weather) in their own small view. Why: SwiftUI re-laid out
  the entire panel every frame at about 55% of a core with the fans loud; halving the frame rate didn't help, and Core
  Animation brought it to about 13%. Pausing while covered is in SKILL.md.
- Drive a flash or pulse inside a view that gets swapped or animated in (a rotating row of pills) from the clock:
  compute the opacity from the time in a `TimelineView`. Don't start a `repeatForever` animation in `onAppear`. Why:
  the row's slide-in cut the looping fade short after one cycle, and a warning pill stuck at 35% opacity and looked
  disabled. The first explanation ("caught mid-flash") was a guess, and wrong.
- Measuring CPU: turn every animation off to get a baseline, check whether the window is actually on screen (a
  reinstall reopens it), and read an instantaneous sample (`top -l 2 -pid <pid>`, second sample). Why: `ps` shows a
  slow-moving average that kept reporting the old high CPU after a fix had worked, and several readings were taken
  with the panel open when it was thought to be hidden.

## Mouse, windows and scrolling

- Hover only highlights. Open a slide-out card or zoom on click, and close with X, Esc or a click on empty space. Why:
  with hover-to-open, moving the pointer toward the open card crossed other rooms and switched or zoomed the view, so
  some rooms were nearly impossible to reach. A rest delay didn't fix it; click-to-open did.
- In a full-size-content window, a view that handles every mouse press (room picking on a plan) must pass presses in
  the top ~44 pt through. Why: the window could be dragged by its card but not over the floor plan, which claimed every
  press.
- Don't nest a scrolling list inside a page-level `ScrollView` that always scrolls; let the page scroll only when its
  content is taller than the window. Don't reorder or overlap sections just to get a fade over another one. Why: the
  header timeline sometimes scrolled the page behind it and stopped scrolling after resizes.
- Test scrolling by hand after every resize path (drag handle, expand button, window edge) before calling it fixed.
  Why: three scroll fixes shipped untested and the bug was still there after all three.

## Maps

- Never put a `DragGesture` above a SwiftUI `Map` to notice that the user moved it. Use `.onMapCameraChange` to stop
  following someone. Why: the drag watcher took the drag from the map, and the family map couldn't be panned.
- For editing a circle (a zone's center and radius), wrap `MKMapView` in `NSViewRepresentable` instead of SwiftUI
  `Map`: Option-drag moves the center, a plain drag pans, a click drops it. Hide person annotations while editing. Why:
  with SwiftUI `Map`, either every click moved the place and panning broke, or dragging did nothing because the face
  pins took the drag.

## Numbers

- Guard every division in a computed readout (per mile, per day, percent) and check `isFinite` before `Int(...)`.
  Show the plain value when the denominator is 0. Why: `Int` of NaN or infinity traps; hovering a chart bar for a day
  with 0 miles crashed the app, and nine more of the same were found in freshly ported screens. Grep for `Int(` on
  ratios whenever screens are ported from another front end.

## Images

Large images drawn small, cutouts on dark backgrounds and product renders are in `visual-assets.md`.
