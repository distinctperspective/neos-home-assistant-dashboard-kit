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
- A small optional Kotlin module does what Expo can't: window brightness, the light sensor, and face detection on the
  front camera. Run the camera **only while idle**, check frames on the device, and save nothing. Two frames in a row
  with a big-enough face count as "someone's here".
- Give Settings a "test idle" button that works off the dock, and a face test that previews what the camera sees.

## Updates on a panel

The tablet never cold-starts, so it would never pick up an EAS update. Restart into a downloaded update only when the
panel goes idle, and remember the update id so a failed update doesn't loop (see `ota.md`).

## Cameras on the tablet

The tablet's WebView dropped frames on the cameras' high-resolution stream. Use the medium-resolution camera entities
(UniFi Protect exposes them, disabled by default) for the tablet; phones keep high res.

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
