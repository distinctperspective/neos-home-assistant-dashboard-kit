# Working rules for a Home Assistant front-end project

Copy into your project's CLAUDE.md and edit. The skills in this kit assume these rules.

## Where logic lives: Home Assistant decides, the apps display and control

Several front ends share one Home Assistant: the phone/tablet app, a Mac app, an Apple TV app, watch and widgets.
Anything worked out in an app has to be written once per front end and drifts. So:

1. **HA decides and acts.** Rules, schedules, thresholds, who's home, what happens next, and every automation run in
   HA. If two front ends need the same computed value, HA publishes it as an entity and the apps read it.
2. **Apps display and control.** They format states (labels, colors, layout) and call services. Formatting can differ
   per platform; facts and rules can't.
3. **Exceptions only for what needs the device itself** (background GPS, device-side geofences, biometrics, haptics,
   widget timelines). Say why in a comment.
4. **No hand-copied HA config in app code.** Publish it from HA.
5. **HA files are versioned in the repo** (`homeassistant/`, mirroring `/config`).
6. **Changing HA YAML:** back up the file on HA, run a config check, use the matching reload. Restart only with the
   owner's OK. Never invent an automation id; check it's unused first.

## How to work

- "Why" gets a diagnosis first, not a change. Mention side fixes and ask; don't make them unasked.
- Never state a guessed cause as fact. Check logs, states and history first.
- Do what's asked. Ask before changing network gear, camera settings, home-server apps or VMs.
- Never press real controls (locks, garages, routines) to test.
- Never print or commit secrets: tokens, passwords, relay credentials, API keys.
- Verify on the device before saying it works (the `verify-on-device` skill).
- Phone app: lint and typecheck before done; publish the OTA update once they pass (no need to ask).

## Look

- Percentages as whole numbers, rounded up.
- Screen headers left-aligned by the back arrow.
- No borders, outlines or rims unless asked: use fill, spacing and type.
- Status colors: green ok/home, blue moving/accent, yellow warning, red alert. No grey highlights.
