# The Android tablet as a wall panel

Same app, same JS. It behaves as a panel when it's Android with a smallest screen side of 600 dp or more, and the
panel behaviors (auto brightness, idle screen, camera) run only while it's on its dock.

```ts
const panel = Platform.OS === 'android' && Math.min(width, height) >= 600;
// On the dock = it has power. Holding at its charge limit reports NOT_CHARGING and is still docked.
const docked = state === BatteryState.CHARGING || state === BatteryState.FULL || state === BatteryState.NOT_CHARGING;
```

Why `NOT_CHARGING` counts: a docked tablet topped up reports "not charging", and the panel turned itself off on its own
dock. Off the dock the screen is Android's again (its own brightness slider, no idle).

## Staying awake

- `expo-keep-awake` ships inside `expo`. Import it, don't declare it in `package.json` (that changes the fingerprint).
- Keep awake while the app is open on the tablet only; phones are never kept awake. Leaving the app lets it sleep.
- Re-apply the flag every time the app comes to the front: deactivate then activate the same tag. Why: a launch after an
  install opened a second copy of the main screen, the flag stayed on the first one, and the tablet's 2-minute sleep
  timer ran under the app all afternoon.
- Never re-apply on a timer. Why: re-applying clears the flag for an instant, and after 2 untouched minutes Android
  treated that instant as the timer running out and started the screensaver over the app.
- When installing a new build, force-stop the app first so the relaunch mounts on a fresh screen.

## Idle and night

- Idle after a short untouched wait (1 minute worked; make it a Settings slider saved on the tablet only, since it's
  about that screen, not the house).
- Idle layouts worth offering: just dim, a big clock, a clock band, a big doorbell view, the house. Going idle and
  waking are a push transition (idle screen slides in from the right).
- The first touch while idle only wakes the screen; it must not press what's under it.
- Once an idle screen is up, only a swipe takes it away. A tap or a face just brightens it. An outdoor alert (doorbell)
  replaces it with that camera.
- Brightness: HA decides the level (a sensor like `sensor.<app>_panel_brightness`: day 100%, night 60% while a bedroom
  light is on, dim once they're off). Fall back to the tablet's light sensor when HA sets nothing. Night logic belongs
  in HA because it depends on house mode and lights.
- Map brightness levels on a log scale between the panel's real minimum and maximum luminance (measure window
  brightness near 0 and at 1). Each step then looks evenly brighter and "lowest" is the lowest. Why: the lowest dim
  setting still looked bright; its floor was ~7 nits on a screen that goes to 2, and linear night levels were ~4x too
  bright.
- A small optional Kotlin module does what Expo can't: window brightness, the light sensor, and face detection on the
  front camera. Check frames on the device and save nothing.
- Give Settings a "test idle" button that works off the dock, and a face test that previews what the camera sees.

### Faces: keep awake and wake

- Run the face check while idle (to wake) **and in the last ~15 s before idle** (to stay awake). Why: with the camera
  on only during idle, looking at the screen never reset the idle timer.
- Use a smaller face before idle (about 10% of frame width) than to wake from idle (about 20%).
- Allow about 40° of head turn for a panel mounted off to one side, and tune from logged yaw. Why: a 25° limit idled
  the screen while the owner was looking at it; one logged face read 57-62°.
- Check about 4 frames a second and require 2 matching frames in a row. Show the idle countdown only ~1.5 s after the
  last face, and drain it over the whole idle wait.
- Before tuning, log each face's size and head yaw every 2 s and ask whether the person was actually looking.
- Calibrate distance from one real measurement: have the owner stand at a measured distance on the face test page and
  rescale from that; show distances in the owner's units to one decimal. Why: an assumed width-to-distance formula read
  2.8x too far, so a "4 m" stay-awake setting was really 5 ft.

## Updates on a panel

The tablet never cold-starts, so it would never pick up an EAS update. Restart into a downloaded update only when the
panel goes idle, and remember the update id so a failed update doesn't loop (see `ota.md`).

## Cameras on the tablet

The tablet's WebView dropped frames on the cameras' high-resolution stream. Use the medium-resolution camera entities
(UniFi Protect exposes them, disabled by default) for the tablet; phones keep high res.

- A new alert's camera replaces the one on screen; going idle closes all cameras; the auto-close timer closes all
  alert cameras. Why: a second alert opened on top of the first and cancelled its 45 s close timer, so the first kept
  streaming behind the idle screen.
- A full-screen camera that rotates the video for a tipped portrait-locked device does so only while the screen
  itself is in portrait, and hides its rotate button in landscape. Why: once the tablet could rotate, the video was
  rotated twice and came up sideways.

## Orientation and connection

- Recent large-screen Android ignores `orientation: portrait` and runs landscape. Design the tablet layout for
  landscape; don't plan a native rebuild just to unlock rotation. Why: a rebuild was offered for a tablet that already
  ran full-screen landscape.
- The panel never leaves the front, so it needs a connection heartbeat (`ha-connection.md`).
- No vibration motor: every button needs visible pressed/in-progress/done states (`ui-behavior.md`).

## The 3D floor plan (Three.js in a WebView)

- Keep the page in its own npm project (`plan/`), with its own `package.json`. Why: adding Three.js and loaders to the
  app's `package.json` would change the native fingerprint for a page that is pure JS.
- Build it to **one HTML file with everything inlined** (JS, models as GLB, textures) into `assets/plan/plan.html`
  (~5.5 MB was fine). Decimate heavy models (a car at ~12% of its triangles is plenty from above).
- Load it with `Asset.fromModule(require('../../assets/plan/plan.html')).downloadAsync()` and open `localUri` with
  `allowFileAccess`. `expo-asset` is imported but **not declared** (declaring it adds a config plugin and changes the
  fingerprint).
- Page to app: `window.ReactNativeWebView.postMessage(JSON.stringify({type: 'ready' | 'room' | 'door' | 'view', ...}))`.
  App to page: `injectJavaScript('window.plan&&window.plan.update(' + json + ');true;')`, only after `ready`, only
  when the JSON changed, at most about twice a second.
- The app words HA's state for the page (which rooms lit, doors, car charging). The page never talks to HA.
- Doors in the plan open the same slide-to-confirm sheet as everywhere else.
- Save the camera view the user leaves it at, per device, and restore it after `ready`.
- One layout source: if another front end (a Mac app) already models the house, export its layout to JSON and build
  from that, so the two never drift.
- Lighting: a room's floor and walls glow plus one short shadowless light. Shadowed lights were too heavy for the
  tablet's WebView.
- Portrait phones: fit from higher and shrink labels, and refit on resize until the user touches the view.
- Test with headless Chrome (`--use-angle=swiftshader`) and inject a sample state. Its window is at least 500 px wide:
  a 390 px shot is laid out at 500 and cropped, so test phones at 500 x 1083.
- After changing the layout or models, rebuild the page and publish an EAS update; no native build is needed.

## Gestures

On Home, one horizontal swipe opens the 3D plan and the other brings up the idle screen (docked only). Keep panel-only
gestures off phones.
