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
- **Publish each line's advertised speeds from HA**, from the integration's reported plan name and the provider's
  published figure for that plan, not from memory (yours or the owner's). Why: the owner believed the backup line
  had hundreds of Mbps; its plan name was the provider's throttled standby tier (about 500 Kbps).
- **Latency alerts per line**: each line gets its own limit as an editable helper (fiber about 30 ms, satellite
  about 120 ms). Trip after 5 minutes over, clear after 10 minutes under 80% of the limit, one alert each way,
  nothing on HA restart. Test by lowering the limit, then restore it. Why: one shared limit flags normal satellite
  latency, and the owner asked for no in-and-out storms.

**The switch control's wording**: confirm with "Move from <current> to <other>?", and change the "On <line>" banner
only after the router has actually moved, showing "switching" meanwhile. Why: the owner reported the switcher
"never switched"; HA's request log showed he had tapped the single "Use …" button, which always sits on the standby
line. A mid-switch screenshot still showed the old line because the banner waits for the router.

**A dry run that only reaches "already done" doesn't test the change.** Say the real switch is untested and run it
once for real with the owner's OK. Why: every dry run passed, and the first real press failed with "Active WAN is not
first priority WAN".

Started with `script.turn_on` by the apps, through the request hand-off (see `patterns.md`), because adding a
`shell_command` needed a restart at the time.

**Only cite the line sensors as evidence.** A backup device's connectivity entity (a satellite dish that serves
nothing in the house, for example) says nothing about the house's internet. Why: blaming it repeatedly sent the
owner after the wrong cause. Read the check sensor, the failing sensor and the HA log before naming a line.

- **Send the failover alert after the switch,** so it leaves on the working line, and have it say the outcome (done,
  reverted, failed). Send a follow-up if sites still fail 4 minutes after a good switch. Why: the incident behind
  this was a line that answered pings while refusing connections, and alerts stopped with it.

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

- Give the speed-test script `mode: single`. Why: a second test shares the gateway's CPU and skews both results.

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
- **Keep the last good list through one failed check**, with an error note. Why: one HTTP 500 from UniFi blanked
  the guard sensor for a minute; a device first seen right after would have been blocked with no alert.

## Identifying an unknown device

Work from evidence: the MAC prefix (maker), open ports (Tuya local control is TCP 6668), a Tuya UDP broadcast
(protocol version, product id), the DHCP hostname (`lwip0` means a small gadget, not a phone or laptop), first-seen
time, access point and signal. Rule out each device the owner names by its own network entry, then watch the
network live while the owner unplugs candidates. Change nothing on the network without a yes. Why: guessing by room
went nowhere; unplugging while watching found it in minutes.

## Other UniFi gotchas

- **Re-adding the UniFi Network integration** (it fails to load after a console update changes the site id) brings
  back every client tracker. Turn off client tracking in its options and delete the trackers. Why: it restored 51
  Wi-Fi trackers the house no longer used for presence.
- **Firmware 8.x access points report radio-level Wi-Fi experience as -1**, even with clients, on every API
  including v2. Compute it in HA as the average of the per-client satisfaction for that access point and band; this
  matched UniFi's own number within one point on a 6.x access point.
- **Before promising a threats view**, check that IDS/IPS is on (off means nothing was recorded), that HA's local
  UniFi account may read system and traffic logs (it got 401), and what throughput the gateway keeps with inspection
  on (it can fall below a multi-gig line). Print only the settings fields you need. Why: dumping the settings
  printed a security-service key into the session.

## Closing exposure

Port forwards can be turned off from HA through the UniFi integration's port-forward switches. Disable rather than
delete, so turning the switch back on restores the forward. See `remote-access.md`.
