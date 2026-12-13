# Network: UniFi guard, internet failover, speed tests

Everything here runs in one Python script (`network.py <command>`) on HA, talking to a UniFi gateway's local API
(UniFi Network 11), published through command_line sensors. The apps only show it and call scripts.

## UniFi API basics

- Log in once and **save the session** (cookie jar + the CSRF token) in `/config/.unifi_session`; reuse it on
  every run and re-login only on 401/403. Why: the gateway rate-limits logins (HTTP 429). Logging in on every run,
  plus a switch that polls every 4 s, made the main network sensor go unavailable.
- Paths below are relative to the gateway, under `/proxy/network`.

## Internet failover that HA decides

UniFi judges a WAN line by ping only. **A carrier-grade NAT can refuse nearly every new TCP connection while ping
and DNS still work**; UniFi never failed over and every cloud call (push notifications included) failed. So HA
decides:

- `sensor.internet_check`, every 20 s: real TLS handshakes to five sites (two public DNS resolvers by address,
  the push service's host, two big sites by name) through the active line.
- `binary_sensor.internet_failing`: 3 or more of the 5 failing for 60 s, at least one of them by address (so a DNS
  problem alone doesn't count as a dead line).
- `script.internet_use {line}` makes a line first in UniFi's failover order:
  `PUT /v2/api/site/default/wan/load-balancing/configuration`. Each WAN's mode and weight is its role
  (`DISTRIBUTED` = active, `FAILOVER_ONLY` = backup) and **must move together with priority**. Why: changing only
  the priority returned 400 "Active WAN is not first priority WAN".
- The switch runs four checked steps (check, switch, router, verify) and **switches back by itself if the new line
  can't reach websites**. It fires `internet_switch_progress` events that a template sensor turns into
  done / already / failed / reverted for the apps.
- The automation that switches on its own needs an `input_boolean` on, the other line up, and 30 minutes since
  its last run, and **never switches back by itself**: going back is left to a person, who can see whether the first line is really
  fixed.
- `sensor.internet_egress`: which line traffic really leaves through, by matching the public IP to each WAN IP. A
  line behind carrier-grade NAT has a shared-address-space WAN address that never equals the public IP, so "no
  match" means that line.
- Line load: each WAN port's own traffic as a percentage of its rated speed (the busier direction), kept in a CSV
  under `/config` for the history chart, plus long-term statistics sensors.

Started with `script.turn_on` by the apps, through the request hand-off (see `patterns.md`), because adding a
`shell_command` needed a restart at the time.

**Only cite the line sensors as evidence.** A backup device's connectivity entity (a satellite dish that serves
nothing in the house, for example) says nothing about the house's internet. Why: blaming it repeatedly sent the
owner after the wrong cause. Read the check sensor, the failing sensor and the HA log before naming a line.

## Per-line speed tests on the gateway

Undocumented, worked on UniFi Network 11.1:

- Start one line: `POST /api/s/default/cmd/devmgr` with `{"cmd": "speedtest", "interface_name": "<the WAN port's interface>"}` (find it in the gateway's port list). Read the
  port from the gateway device's `wan1.ifname` / `wan2.ifname`; don't hard-code it.
- Poll `{"cmd": "speedtest-status"}` until `status_summary` is 2. A test takes about 15 s (90 s at most).
- History: `GET /v2/api/site/default/speedtest` returns every result with its `wan_networkgroup`. The gateway also
  tests every line by itself once a day.
- Results read lower than a desktop speed test: the gateway tests against one fixed server. Use them to compare
  the lines and spot changes, not to measure top speed.

In HA: `script.speedtest(line)` → `input_text.speedtest_request` → `sensor.speedtest_run` (scan interval a year).
While the `input_text` holds a request, the apps show that line as testing.

## New-device guard

Any client UniFi hasn't seen before is blocked until an admin approves it.

- Every minute, `network.py guard` compares UniFi's clients to a known list in `/config/.known_clients.json`
  (seeded with every client UniFi knew the day it was turned on) and blocks a new one with
  `POST /api/s/default/cmd/stamgr {"cmd": "block-sta", "mac": ...}`. `sensor.new_devices` lists `pending` and
  `denied` for the apps.
- Approve or keep blocked through `script.new_device` → `shell_command.new_device {{ action }} {{ mac }}`; the
  script checks the action and the address, and Python checks them again.
- **Exempt the switch ports of HA and the NAS.** Why: their apps and VMs make up new MAC addresses every time
  they're rebuilt, so each rebuild would be held as a new device.
- **More than 6 new clients in one minute are listed, not blocked.** Why: it guards against a UniFi glitch reporting
  many known clients as new at once, which would block half the house.
- Phones with rotating private Wi-Fi addresses show up as new each rotation. Set them to a fixed address for the
  home network.
- Show it only to HA admins in the apps (pill on Home, a section on Network).
- Not proven: whether `block-sta` works on wired clients. Check the first wired one that gets held.
- For "a device can't get online", read the sensor's pending and denied lists first.

## Closing exposure

Port forwards can be turned off from HA through the UniFi integration's port-forward switches. Disable rather than
delete, so turning the switch back on restores the forward. See `remote-access.md`.
