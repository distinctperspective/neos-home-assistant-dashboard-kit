"""Server health for HA command_line sensors. Prints one JSON object.

    python3 /config/scripts/server_health.py                     -> sensor.server_health
    python3 /config/scripts/server_health.py history 10m,30m,1h  -> graph ranges

Reads raw facts from the relay on the server (the service's /truenas and /truenas/history; the HA VM can't reach its
own host) and decides what's healthy here, so every app shows the same status. Standard library only: it runs inside
the HA container.

Settings from the environment, or edit the constants:
    HEALTH_URL     e.g. http://<service>:8765/truenas
    HEALTH_SECRET  name of the token in /config/secrets.yaml (default faces_token)
    HA_VM_NAME     the HA VM's name in TrueNAS, shown as "Home Assistant"

State: "Healthy", "Warning", "Problem", or "Offline" (the relay didn't answer).
"""

import json
import math
import os
import re
import sys
import urllib.request

URL = os.environ.get("HEALTH_URL", "http://<service>:8765/truenas")
SECRET = os.environ.get("HEALTH_SECRET", "faces_token")
HA_VM = os.environ.get("HA_VM_NAME", "")
STORAGE_WARN = 85  # % of the main pool used
CPU_TEMP_WARN = 85  # °C, hottest core
HDD_TEMP_WARN = 50  # °C, spinning disks
NVME_TEMP_WARN = 70  # °C


def token():
    for line in open("/config/secrets.yaml"):
        m = re.match(rf'\s*{re.escape(SECRET)}:\s*"?([^"\s]+)"?', line)
        if m:
            return m.group(1)
    return ""


def shown(name):
    return "Home Assistant" if HA_VM and name == HA_VM else name


def history(ranges):
    try:
        req = urllib.request.Request(f"{URL}/history?ranges={ranges}", headers={"X-Token": token()})
        d = json.load(urllib.request.urlopen(req, timeout=50))
        if "error" in d:
            raise RuntimeError(d["error"])
        for r in d.values():
            r["vms"] = {shown(k): v for k, v in r.get("vms", {}).items()}
        last = max((r["start"] + r["step_s"] * len(r["cpu"]) for r in d.values()), default=None)
        print(json.dumps({"state": last, "ranges": d}))
    except Exception as e:
        print(json.dumps({"state": None, "error": str(e)[:200]}))


def main():
    try:
        req = urllib.request.Request(URL, headers={"X-Token": token()})
        d = json.load(urllib.request.urlopen(req, timeout=25))
        if "error" in d:
            raise RuntimeError(d["error"])
    except Exception as e:
        print(json.dumps({"state": "Offline", "issues": ["The server isn't answering"], "error": str(e)[:200]}))
        return

    problems, warnings = [], []
    pools = d.get("pools") or []
    for p in pools:
        if p["status"] != "ONLINE" or not p["healthy"]:
            problems.append(f"Pool {p['name']} is {p['status'].lower()}")
    main_pool = max(pools, key=lambda p: p["size"], default=None)
    storage = None
    if main_pool:
        pct = round(main_pool["allocated"] / main_pool["size"] * 100, 1) if main_pool["size"] else 0
        storage = {"pool": main_pool["name"], "used": main_pool["allocated"], "size": main_pool["size"], "pct": pct,
                   "redundant": main_pool["redundant"]}
        if pct >= STORAGE_WARN:
            warnings.append(f"Storage {round(pct)}% full")
    for v in d.get("vms") or []:
        if v["state"] != "RUNNING":
            problems.append(f"{shown(v['name'])} VM is {v['state'].lower()}")
    for a in d.get("apps") or []:
        if a["state"] not in ("RUNNING", "DEPLOYING"):
            warnings.append(f"{a['name']} app is {a['state'].lower()}")
    if (d.get("cpu_temp") or 0) >= CPU_TEMP_WARN:
        warnings.append(f"CPU at {round(d['cpu_temp'])} °C")
    for disk, t in (d.get("disk_temps") or {}).items():
        if t >= (NVME_TEMP_WARN if disk.startswith("nvme") else HDD_TEMP_WARN):
            warnings.append(f"Disk {disk} at {t} °C")
    for a in d.get("alerts") or []:
        if a["level"] in ("CRITICAL", "ALERT", "EMERGENCY", "ERROR"):
            problems.append(a["text"])
        elif a["level"] == "WARNING":
            warnings.append(a["text"])

    temps = list((d.get("disk_temps") or {}).values())
    print(json.dumps({
        "state": "Problem" if problems else "Warning" if warnings else "Healthy",
        "issues": problems + warnings,
        "uptime_s": d.get("uptime_s"),
        "version": d.get("version"),
        "cpu_pct": round(d["cpu_pct"]) if d.get("cpu_pct") is not None else None,
        "mem_pct": math.ceil(d["mem_pct"]) if d.get("mem_pct") is not None else None,  # without the ZFS cache
        "cpu_temp": round(d["cpu_temp"]) if d.get("cpu_temp") is not None else None,
        "cpu_temp_warn": CPU_TEMP_WARN,  # published so every app colors its bars at the same point
        "storage_warn": STORAGE_WARN,
        "load": [round(x, 1) for x in d.get("load") or []],
        "cores": d.get("cores"),
        "disk_temps": d.get("disk_temps") or {},
        "disk_temp_min": min(temps) if temps else None,
        "disk_temp_max": max(temps) if temps else None,
        "rx_bps": d.get("rx_bps"),
        "tx_bps": d.get("tx_bps"),
        "storage": storage,
        "vms": [{**v, "name": shown(v["name"])} for v in d.get("vms") or []],
        "apps": d.get("apps") or [],
        "updates": [a["name"] for a in d.get("apps") or [] if a.get("update")],
    }))


history(sys.argv[2]) if sys.argv[1:2] == ["history"] else main()
