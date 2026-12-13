---
name: tesla
description: This skill should be used when showing or controlling a Tesla in a Home Assistant front end (phone, tablet, Mac, TV, widgets) through the Tesla Fleet or Teslemetry integration and a Tesla Wall Connector. It covers which entities to read, the HA template sensors for charging state, cable, "is the car home" and parked/driving, time to full, waking the car on a home charge or after a restart, charging alerts, opening the garage on arrival, the trip log, installing a software update from an app, the car picture rule, the charge line and charge bar, and the sleeping car and Fleet API costs. Use it for requests like "add the car card", "the car says away but it's in the garage", "show kW while charging", "install the Tesla update from the app", "the car picture didn't switch", "the car shows offline after a restart", "open the garage when I pull in" or "build a trip log".
---

# Tesla in a Home Assistant front end

The car talks to HA through Tesla's cloud, and only while it's awake. The Wall Connector, the home Wi-Fi and a garage
camera are local and know first. So HA combines them into a few derived entities, and every app reads those instead
of the car's raw sensors. The apps only format and ask for confirmation.

Entity ids below assume the car's device is named `car` (`sensor.car_battery_level`) and the charger's
`wall_connector`. Put your own ids in `config.yaml` and map them.

## Files

- `references/entities.md`: which integration entities matter, and which derived entity replaces which raw one.
- `references/ha-package.md`: how the derived sensors work, why each rule exists, and the automations (wake on home
  charge, reconnect, update install script).
- `scripts/car_package.yaml`: the HA package to drop into `/config/packages/` (derived sensors + `shell_command`).
- `scripts/tesla_update.py`: starts a waiting software update from HA. Goes in `/config/scripts/`.
- `references/software-update.md`: how the update button works end to end, and its gotchas.
- `references/app-display.md`: car picture rule, status words, charge line, charge bar colors and beam, controls.
- `references/trips-and-costs.md`: trip log from the recorder, mileage and Supercharger costs, Fleet API billing.

## Rules

**HA decides, apps display.**

1. Apps read `sensor.car_charge_state`, `binary_sensor.car_plugged`, `binary_sensor.car_home`, `sensor.car_parked`,
   `sensor.car_charge_power` and `sensor.car_full_at`, never the car's own `sensor.car_charging` /
   `binary_sensor.car_charge_cable` / `device_tracker.car_location` state for those facts. The car reported
   "disconnected" for about two minutes after the Wall Connector started charging, and "complete, cable in" for four
   minutes after it was unplugged, because it was asleep.
2. Keep the car's states in the car's vocabulary (`charging`, `starting`, `stopped`, `complete`, `disconnected`,
   `no_power`) in the derived sensor. Every app already maps those words; a new vocabulary means a new mapping in
   each app.
3. "Is the car home" is `binary_sensor.car_home`, not the tracker. A two-minute internet drop made the tracker
   unavailable and the car vanished from the floor plan. The tracker still names the place when the car is away.
4. Look the VIN up from HA's device registry (the Tesla Fleet device identifier that is 17 characters long). Never
   paste it into YAML or app code: it identifies the car, and the kit must stay shareable.

**The sleeping car.**

5. Prefer local sources at home: Wall Connector first, then Wi-Fi, then the garage camera. Wi-Fi can only confirm
   "home": the car drops Wi-Fi when it sleeps, so being off Wi-Fi proves nothing.
6. Wake the car only when fresh numbers matter: when the Wall Connector starts charging it, and before sending a
   command. Then its battery level and the rest follow within seconds instead of a minute or more.
7. Give car commands a 45 s timeout in the apps: a sleeping car takes a while to wake before it answers, and a
   shorter timeout rolls back a change the car then makes anyway.
8. When the tracker goes unavailable, ask for a fresh read 1 minute in and every 2 minutes after, and past 20 minutes reload the integration every 10. After an internet
   drop the integration didn't come back on its own.
9. After an HA restart, wake the car once (about 3 minutes in) if its entities are still blank; never schedule
   reloads. Every restart left the car "unknown" until it next woke, and the apps showed it "offline". Reloading while
   it slept changed nothing and cost API calls; one wake fixed it.

**Fleet API.**

10. Scripts that call the Fleet API borrow HA's access token from `core.config_entries` and never refresh it. Tesla
   rotates refresh tokens, so a refresh from a script signs HA out of Tesla.
11. Keep direct Fleet API calls rare: they are billed to the Tesla developer account. Supercharger history every 6
    hours is one or two requests a run, a few cents a month. Anything HA already records (trips, mileage) comes from
    the recorder, not the API. A household "check for updates now" button leaves the car out: refreshing its update
    entity would wake it and bill a command every time anyone pressed the button.
12. Before signing a command, check that HA's key file exists. The library's `get_private_key` makes a new key when
    the file is missing, and the car doesn't know that key.

**Display.**

13. The rear three-quarter picture with the cable shows only while the car is actually charging (cable in and state
    `charging` or `starting`). Plugged in but done shows the side view. After a charge finished, the "plugged"
    picture stayed up and looked like it was still charging.
14. Driving shows the front three-quarter view, from `sensor.car_parked` = `driving`.
15. A per-device press-and-hold picks Auto, Side, Driving or Plugged, stored on the device (SecureStore /
    UserDefaults). It's a way of showing the car, not a fact about it, so it is the one rule that lives in the app.
16. Same picture rule in every app (phone `carView`, Mac/TV `image(cable:parked:charging:)`). Change one, change all
    and say so in a comment pointing to the others: the TV once showed the driving shot every time.
17. Charge bar: red at 20% or less, yellow up to 50%, green above, and always green while charging, with a white beam
    sweeping across the fill every 1.6 s. Keep the thresholds in one shared function: the phone's bar still had
    red/green only after the TV got the yellow band.
18. While charging show `11.5 kW · 48 A` on the percent line; while plugged in show `12.3 kWh` added on the status
    line. Don't add a row for either: the tablet and TV cards have fixed heights, and the ask was explicitly "try not
    to add another row".
19. Percentages are whole numbers rounded up (`Math.ceil`). Decimals were asked to go more than once.
20. Every car control asks first (slide-to-confirm), shows its new state at once, and rolls back if the car says
    no. The car is out of sight from the app, so a stray tap on unlock or the frunk is a real-world mistake, and
    waiting 45 s for a sleeping car with no feedback reads as broken.

**Alerts and arrival.**

21. Charging alerts fire once per charge. Guard "N minutes left" with "already sent since this charge began", not
    with the estimate's value, and delay "charging started" by about a minute. "10 minutes left" fired twice in one
    charge when the estimate passed zero before the car's next refresh and jumped back.
22. Open the garage on arrival from the phone's fresh fix, car Bluetooth and the driveway camera, never by waiting for
    HA to mark the driver home or for the car's cloud location. The phone went quiet for 4 minutes switching to home
    Wi-Fi and the door stayed shut; the full condition list is in the `garage-auto-open` skill.

## Workflow

1. **Map the entities.** Open the car's device page and the Wall Connector's. Fill `references/entities.md`'s
   left column with your ids in `config.yaml`.
2. **Install the package.** Copy `scripts/car_package.yaml` to `/config/packages/`, rename ids, back up anything it
   replaces, run a config check, then `template.reload`. A new `shell_command` needs a restart; ask first.
3. **Add the automations** from `references/ha-package.md` (wake on home charge, reconnect, update install script)
   in HA's automation/script editors. Put the reason in each `description`.
4. **Point the apps at the derived entities.** One constants object per app (`TESLA` in TS, `HA.Tesla` in Swift)
   holding ids and picture paths. Comment each derived id with the package file it comes from.
5. **Pictures.** Put three transparent PNGs with the ground shadow baked in into `/config/www/` and serve them as
   `/local/car-side.png?v=1` etc. Bump `?v=` when a file is replaced: apps cache by URL and kept the old car. Crop
   every state version to the same canvas, and re-measure every screen's label anchors when an image changes
   (`references/app-display.md`).
6. **Check it live.** Plug in, watch `sensor.car_charge_state` flip to `charging` within seconds (Wall Connector),
   the picture switch to rear three-quarter, and the beam start. Unplug, check it goes back to the side view.
7. **Update button.** `shell_command.car_update` with `action: check` first; it prints the library version, whether
   the VIN was found, minutes left on the token and the region, without sending anything.

## Don't

- Don't use the Wall Connector's `total_power` sensor for kW: on a split-phase house it counts a third phase that
  isn't there (14.6 kW for a real 11.5). Use vehicle current × grid voltage.
- Don't trust the car's `time_to_full_charge` for a countdown: it only moves when the car revises it, so the app
  counted down to a stale time ("Full in 4m" with 10 left). Use `sensor.car_full_at`.
- Don't enable UniFi's auto-created "block" switch for the car's Wi-Fi client; it's disabled on purpose, and a tap
  would take the car off Wi-Fi and out of the "home" check.
- Don't pass free text from an app into `shell_command`. Template it to a whitelist
  (`{{ 'install' if action == 'install' else 'check' }}`).
