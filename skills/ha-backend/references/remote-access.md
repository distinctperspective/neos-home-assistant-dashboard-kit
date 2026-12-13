# Remote access

## Nabu Casa is the fallback, not the address

- Every front end keeps two URLs: the home address (in `config.yaml` as `home_assistant.local_url`) and Nabu Casa
  (`remote_url`). **Try home first even when the user signed in over Nabu Casa.** Why: a phone that had saved the
  Nabu Casa address as its sign-in address never tried home; camera clips that HA served locally in about a second
  took about five minutes through the relay.
- Probe the home address briefly (about 1.5 s) and fall back. Show which one is in use somewhere in the app's menu
  ("Home network" / "Nabu Casa · tap to try home"). When video is slow, check that line before blaming HA or the
  camera system.
- Phones' `mobile_app` webhooks follow the same order, and location sends race both (see `mobile-app.md`).
- **Nabu Casa can cut you off.** On 2026-12-10 it disabled Remote UI for HA versions up to 2026.12.1 over a
  security issue; installs on older versions lost remote access until HA was updated. Keep HA reasonably current,
  and make sure every front end still works at home with Nabu Casa down.
- Set HA's `external_url` to the Nabu Casa address once nothing else serves HA from outside. Why: it still pointed at a
  dead reverse-proxy domain, so anything HA built from it pointed nowhere.

## Local-only users for kiosks and TVs

A wall tablet, TV or other always-at-home screen gets its own HA user: **non-admin, "Can only log in from the
local network"**, with a long-lived token kept in the app's git-ignored secrets file. The app uses the home address
only. Why: HA refuses that user from outside the home network, so a leaked kiosk token is far less useful, and the
device never depends on Nabu Casa.

Never print or commit the token. Create it while signed in as that user; HA ties tokens to the user who made them.

## Add-on cleanup

Remove add-ons nothing uses, with the owner's OK, one decision per add-on:

- A reverse proxy (NGINX SSL proxy) whose certificate had expired and whose port no longer answered, with Let's
  Encrypt beside it.
- A second SSH add-on next to the Advanced SSH & Web Terminal one.
- Old bridges (Google Assistant webserver) and their leftover files in `/share`.
- HACS dashboard cards and themes, when no front end uses HA's own dashboards. HA's dashboards then show
  missing-card errors; say so before removing.

**Before removing the reverse proxy, check what else it hosted.** The Tesla Fleet API needs your public key served
at `https://<domain>/.well-known/appspecific/com.tesla.3p.public-key.pem`; re-pairing the car or a virtual key
needs it hosted again. Keep the `.pem` file.

**Replacing a broken add-on with a community fork**: first confirm the fork keeps the same entity ids and fixes
the exact failure (find the fix and its test). Copy the old add-on's settings without printing them. Stop the old
one, turn off its start on boot, and keep it as the rollback; never run both. Count entities before and after so
you know nothing was duplicated. Why: a vendor server change crashed a lights bridge on every start, taking 95
entities offline; the fork came back with the same ids.

## Closing port forwards

With remote access through Nabu Casa only, turn off every router port forward. The UniFi integration exposes each
forward as a switch: **disable, don't delete**, so turning the switch back on restores it. Why: an MCP server port
left forwarded had already been reached by internet scanners. Don't change network settings without asking first.
