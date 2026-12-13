# House modes and Goodnight

## Day / Night / Sleep

One `input_select.house_mode` (in `config.yaml` as `entities.house_mode`) with `Day`, `Night`, `Sleep`, set by
automations:

- **Day** at sunrise.
- **Night** 1 h 15 min before sunset.
- **Sleep** after 9 PM once the main living area is empty (presence sensors), at 1 AM at the latest.

Lighting, alerts and the apps key off the mode. **Publish when it next changes** (a template sensor with
`next_mode` and `next_at`, or attributes on a schedule sensor) instead of letting each app recompute it from
`sun.sun`. Why: an app that copied "75 minutes before sunset" and "after 9 PM" had to change whenever the
automation did, in every app.

Sleep has no fixed time, so publish it as "after 9 PM" text or a window, not a timestamp.

## Goodnight

Offered on the apps' Home screen while the mode is Night or Sleep. One tap does:

1. **Lock** the front door (skip it if already `locked` or `locking`).
2. **Close** every garage door (skip `closed` / `closing`).
3. **Turn off lights**: only the lights that carry the Goodnight label. Why: HA also lists UniFi
   access-point LEDs as lights, a plug on its own timer (an aquarium light, say), and the front door and driveway lights stay on
   overnight. Never "turn off all `light.*`".
4. **Turn off the TVs** that are on. LG webOS TVs go `unavailable` when off, so "on" means a powered-on state,
   not "not off".
5. Optionally lock the signed-in person's computer, when a companion desktop app reports it unlocked
   (`sensor.<person>_mac_lock`).

Treat `unavailable` / `unknown` as "can't act", not "needs action", for the lock and the garage doors.

Write **one** report to the logbook ("said goodnight: locked the front door, closed 1 garage door, turned off 6
lights") instead of a line per entity. Why: the owner wanted one readable line, not a dozen.

### Where Goodnight should live

Put the plan in HA: a `script.goodnight` that does the steps, and a template sensor that publishes the pending plan
(`locks`, `covers`, `lights`, `tvs` still to do) and a short status ("Front door unlocked · 1 garage open · 6
lights on"). Decide what Goodnight covers with one HA label (`goodnight`) on the locks, covers, lights and TVs it should touch,
not an app constant or a skip list. Give every step `continue_on_error` so one offline device doesn't stop the
lock and garage steps after it. The script can take an option to switch the house from Night to Sleep first; the
mode can also be changed by hand from the mode pill. The apps show the
status and call the script. Why: a client-side plan has to be rewritten for each front end and drifts the moment
a light is added; the mode rule above is the same lesson.

The confirmation (slide to confirm, Face ID before unlocking anything) stays in the app; that's device-only.

## TV lights follow the TV

A blueprint per TV: lights on when the TV turns on, off when it turns off, **ignoring TV offs less than 60 s after
on**. Why: a TV that reports off right after turning on would
otherwise switch its lights straight back off. One automation per TV from the blueprint.
