# Server health in Home Assistant

The HA VM can't reach its own host (macvtap, see `architecture.md`), so a container on the server relays TrueNAS's
facts. The relay returns raw numbers; an HA script decides what's healthy.

```
TrueNAS API (host, via a bridge gateway) ──▶ service /truenas, /truenas/history ──▶ HA command_line sensors
host /proc (read-only mount) ──▶ per-VM CPU/memory sampler ─┘                       ──▶ apps (status, bars, graphs)
```

## TrueNAS API key

- Create a dedicated key (Credentials → API Keys) with an allowlist: GET on everything plus
  `reporting.netdata_get_data`. Nothing that writes.
- Call `https://<bridge gateway>:<api port>/api/v2.0` with `Authorization: Bearer <key>`. The certificate is
  self-signed on a host-only bridge, so the relay skips verification there and only there.

## What `/truenas` returns

From `/system/info`, `/interface`, `/disk`, `/pool`, `/vm`, `/app`, `/alert/list`, and two
`/reporting/netdata_get_data` calls:

| Fact | How | Gotcha |
| --- | --- | --- |
| CPU % | `100 - idle - iowait`, mean of the last minute | VM (guest) time counts as busy, which is right for a host running VMs |
| Memory % | `used / sum(all columns)` | don't count the ZFS cache (ARC, `cached`): it gives memory back on demand, so it isn't in use. Counted, the server always looked nearly full; without it, a meaningful 74%, mostly one large VM. Say "excludes ZFS cache" in the chart's description so nobody adds it back |
| CPU temperature | hottest core | |
| Disk temperatures | latest non-zero reading in the last 30 min | disk temps are sampled every few minutes with zeros in between, so a short window sees only zeros |
| Network | sum of `received` / `sent` over links that are up | netdata reports kilobits/s; multiply by 1000 for bits/s |
| Pools | status, healthy, size, allocated, redundant | `redundant` = no top-level vdev is a bare disk. A stripe of disks loses everything on one failure; show it |
| VMs | state, vCPUs (`vcpus * cores * threads`), memory allocated, plus sampled usage | TrueNAS's API reports no VM usage |
| Apps | state, update available | |
| Alerts | level + formatted text, not dismissed | |

## Per-VM CPU and memory from /proc

Mount the host's `/proc` read-only into the container (`/proc:/host/proc:ro`). Find `qemu-system-x86_64` processes,
read the VM name from `guest=<id>_<name>` in the cmdline, take `utime + stime` (fields 14-15 of `stat`, after the
`)`), and `VmRSS` from `status`.

- Sample every 10 s and keep an hour; keep one-minute samples for a week and save them to `/data` every 10 minutes
  so a restart keeps the history.
- Busy cores = delta ticks / `SC_CLK_TCK` / seconds. CPU % of a VM = busy cores / its vCPUs.

## Graph history

`/truenas/history?ranges=10m,30m,1h` returns, per range, `start`, `step_s` and arrays for CPU %, memory %, hottest
core, rx/tx Mbps and each VM's CPU %, with `null` where there's no data.

| Range | Bin |
| --- | --- |
| 10m | 10 s |
| 30m | 30 s |
| 1h | 1 min |
| 6h | 5 min |
| 1d | 15 min |
| 1w | 2 h |

60-96 points each, enough for a phone-width chart. Ranges up to an hour use the 10 s VM samples, longer ones the
minute samples.

**Precompute in a background thread.** The week's netdata query takes about 12 s and fails now and then while the
NAS is busy; a failed HA refresh left the app's graphs blank for 10 minutes. Refresh short ranges every 50 s and long
ones every 5 minutes, and serve the last good copy at once.

## HA side

Three `command_line` sensors running a standard-library Python script (`scripts/server_health.py`) inside the HA
container:

| Sensor | Command | Interval | Timeout |
| --- | --- | --- | --- |
| `sensor.server_health` | `server_health.py` | 60 s | 40 s |
| `sensor.server_health_recent` | `server_health.py history 10m,30m,1h` | 60 s | 60 s |
| `sensor.server_health_history` | `server_health.py history 6h,1d,1w` | 300 s | 60 s |

Use `value_template: "{{ value_json.state }}"` and list every attribute in `json_attributes`. Graph data goes in an
attribute (`ranges`), never in the state (255-character limit).

The script decides:

- `Problem`: a pool not ONLINE or not healthy, a VM not RUNNING, a TrueNAS alert at ERROR or above.
- `Warning`: storage at 85%+, hottest core at 85 °C+, a spinning disk at 50 °C+, an NVMe at 70 °C+, an app not
  RUNNING/DEPLOYING, a TrueNAS WARNING alert.
- `Offline`: the relay didn't answer (with the issue "The server isn't answering").
- `Healthy`: none of those.

It also publishes the warning lines (`cpu_temp_warn`, `storage_warn`) as attributes, so every app colors its bars
at the same point, and renames the HA VM's internal name to "Home Assistant" for display.

