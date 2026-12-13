# The last step: trim Home Assistant

Years of add-ons, custom cards, themes, extra dashboards and integrations tried once are a large part of why a Home
Assistant gets slow and fragile: each one is something else to update, something else that can break on the next
release. Once your own apps are the front end, most of that has no job left.

Do this **last, not first**, and **slowly**.

## Why last

- Until the new apps cover a screen, the old dashboard is the only way to see or control that thing. Removing first
  leaves the household with nothing.
- You can't tell what's unused until the new front end is real. Something that looks dead may be what an automation,
  an alert or a pairing still depends on.
- Building on top of a house you just changed makes every new bug ambiguous: was it the app, or the cleanup?

So the order is: build, verify on every surface, live with it for a couple of weeks, then trim.

## What usually has no job left

| Now unused | Because |
| --- | --- |
| Dashboard cards, themes and card add-ons from the community store | Your apps draw every screen; HA's dashboards aren't used |
| Extra dashboards, views and the helper entities that existed only to feed a card | The apps read the real entities |
| Add-ons for things Claude built for you (a reverse proxy, a second SSH, old bridges, a media server nobody opens) | A script, a package or the app does that job now |
| Integrations for devices that are gone, or added twice through two routes | One integration per device (`devices-and-integrations.md`) |
| Automations, scenes and scripts nothing triggers any more | Replaced by ones written for the new setup |
| The stock companion app's registrations, once every phone uses your app | Your app is the phone's connection to HA |

What stays: Home Assistant itself, the integrations your devices come in through, the packages and scripts behind the
apps, the backup add-on, and anything a household member still uses.

## How to trim

1. **A fresh full backup first**, uploaded, with its date written down (`backups.md`).
2. **Audit before touching anything.** List candidates in three groups: safe to remove, needs the owner's decision,
   and broken things to fix instead. For each, name what proves it's unused: no automation, script, scene or app
   references it, and when it last did anything.
3. **One decision at a time, with the owner's yes for each.** Never a batch.
4. **Disable before you delete, where you can.** Stop an add-on and turn off its start on boot; disable an
   integration or an entity. Leave it a week. If nothing misses it, remove it.
5. **Check what else it was doing.** Why: a reverse proxy that looked dead was also hosting the public key a car
   integration needs for pairing. It could go, but the key file had to stay and the fact had to be written down.
6. **Search every reference before removing an entity** (automations, scripts, scenes, groups, the apps' entity
   lists), then search again. Why: scenes and automations skip a missing entity silently; a bedtime scene kept
   targeting a removed light for months.
7. **Say what will look broken afterwards.** Removing dashboard cards leaves HA's own dashboards showing errors.
   That's fine if nobody uses them, and alarming if nobody was told.
8. **One removal, then a normal day.** If something breaks, there's one thing to suspect.
9. **Keep a short list of what was removed and when**, so a later "it used to do X" has an answer.

The details for entities, devices and add-ons are in `devices-and-integrations.md` ("Replacing, removing and cleaning
up") and `remote-access.md` ("Add-on cleanup", "Closing port forwards").

## What it buys

Fewer updates to apply, fewer things that can break on the next release, faster restarts, smaller backups, and a
Home Assistant you can read from top to bottom. In the setup this kit came from, one pass removed five add-ons, 43
dashboard cards and five themes, and nothing in the apps changed.
