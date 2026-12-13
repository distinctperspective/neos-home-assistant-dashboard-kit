# Installing a software update from the apps

HA's Tesla Fleet `update.car_update` entity reports a waiting update but can't install it. The chain that does:

```
app Install button → slide-to-confirm → script.car_update_install (HA) → shell_command.car_update action=install
  → /config/scripts/tesla_update.py install → Tesla Fleet API schedule_software_update(offset_sec=0), signed
```

## Showing it

- Read `update.car_update`. State `on` means a newer version is waiting or installing; anything else, show nothing.
- Attributes: `latest_version` (to), `installed_version` (from), `in_progress` (true while installing),
  `update_percentage` (round up to a whole percent).
- Row text: `2026.44.3.2 available · on 2026.44.1`, or `Updating to 2026.44.3.2 · 30%`. Short form under the car:
  `Update available` / `Updating 60%`.
- Hide the Install button while `in_progress`; the row follows the entity from then on.
- Leave `update.car_update` out of any household "check for updates now" action that refreshes HA, HACS, network gear
  and servers. It updates when the car wakes. Why: refreshing it would wake the car and bill a Fleet API command each
  time anyone pressed the button.

## Asking first

Confirm with a slide, and say what it costs: "The car can't be driven while it installs, usually 25 to 45 minutes.
Make sure it's parked." The button shows a spinner and "Starting…" while the call is out: the script may wake the
car first, so it can take up to a minute.

## The script (`scripts/tesla_update.py`)

- **Token:** read from `core.config_entries` (domain `tesla_fleet`, `data.token.access_token`). Never refresh it:
  Tesla rotates refresh tokens, so a refresh from the script signs HA out of Tesla. If under 2 minutes remain,
  refuse with "try again in a minute" and let HA renew it.
- **Key:** `/config/tesla_fleet.key`, the key HA registered with the car. Check the file exists before
  `get_private_key`: when it's missing the library writes a new key, and the car rejects commands signed with it.
- **VIN:** the `tesla_fleet` device identifier of length 17 in `core.device_registry`. The config entry has no VIN,
  and the energy site and Wall Connector are devices with other identifier lengths.
- **Region:** the token's `ou_code` claim (`na`, `eu`, `cn`), default `na`.
- **Sleeping car:** the first command fails with offline/asleep/unavailable/timeout. Wake once, retry every 5 s, up
  to 12 tries (about a minute). Any other error is real; raise it.
- **Output:** one JSON line, `{"ok", "woke", "error"}`. Every failure is caught and printed as `ok: false` with the
  exception type and message (cut to 300 characters) so the app has something to show.
- **`check` mode** prints the library version, whether the VIN was found, token minutes left and region, and sends
  nothing. Run it first after installing: `shell_command.car_update` with `action: check` in Developer Tools.

The script runs in HA's container, where the Tesla Fleet integration's libraries (`tesla_fleet_api`, `aiohttp`)
already exist. A library update in an HA release can rename methods (`createSigned`, `schedule_software_update`);
`check` shows the version, and the error text names the missing method.

## The shell command

```yaml
shell_command:
  car_update: "python3 /config/scripts/tesla_update.py {{ 'install' if action == 'install' else 'check' }}"
```

Whitelist the argument in the template. Whatever an app sends, only `install` or `check` reaches the shell.

## Errors in the app

Call `script.car_update_install` and catch the error. Success: toast "The car's update is starting". A failed call
carries Tesla's reason as its message (the script's `stop` with `error: true`): toast "Couldn't start the update:
<message>". A transport error (HA offline): "Couldn't start the
update". Don't retry automatically: a second install command while the first is still waking the car only adds a
billed Fleet API call.
