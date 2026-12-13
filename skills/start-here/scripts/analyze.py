#!/usr/bin/env python3
"""Turns collect.sh's snapshot into "what you can build" (report.md) and a draft config.local.yaml.

    python3 analyze.py [~/.ha-dashboard-kit/inventory.raw.jsonl]

Reads only the local snapshot; contacts nothing. Writes next to the snapshot (outside any repository). The feature
rules live in ../references/catalog.json, the same rules Claude applies after an MCP inventory.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "..", "references", "catalog.json")


def load(path):
    out = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("{"):
                m = json.loads(line)
                out[m["type"]] = m.get("result") if "result" in m else {"_error": m.get("error")}
    return out


def facts(raw):
    states = raw.get("get_states") or []
    if isinstance(states, dict):
        states = []
    entries = raw.get("config_entries/get") or []
    if isinstance(entries, dict):
        entries = []
    domains = Counter(s["entity_id"].split(".")[0] for s in states)
    classes = Counter()
    for s in states:
        dc = (s.get("attributes") or {}).get("device_class")
        if dc:
            classes[(s["entity_id"].split(".")[0], dc)] += 1
    addons = raw.get("supervisor/addons") or raw.get("supervisor/api") or {}
    addon_list = addons.get("addons", []) if isinstance(addons, dict) and "_error" not in addons else []
    energy = raw.get("energy/get_prefs") or {}
    sources = {src.get("type") for src in (energy.get("energy_sources") or [])} if isinstance(energy, dict) else set()
    # HACS moved its commands under "marketplace/"; either answering means it's installed.
    hacs = raw.get("marketplace/repositories/list")
    if not isinstance(hacs, list):
        hacs = raw.get("hacs/repositories/list")
    cfg = raw.get("get_config") or {}
    return {
        "states": states,
        "domains": domains,
        "classes": classes,
        "integrations": Counter(e.get("domain") for e in entries if e.get("state") != "not_loaded"),
        "addons": [(a.get("slug", ""), a.get("name", "")) for a in addon_list],
        "supervisor": bool(addon_list) or "hassio" in (cfg.get("components") or []),
        "hacs": isinstance(hacs, list),
        "energy": sources,
        "gps_trackers": sum(
            1 for s in states if s["entity_id"].startswith("device_tracker.") and (s.get("attributes") or {}).get("latitude") is not None
        ),
        "version": cfg.get("version", "?"),
        "devices": raw.get("config/device_registry/list") if isinstance(raw.get("config/device_registry/list"), list) else [],
    }


def met(req, f):
    if "any_of" in req:
        return any(met(r, f) for r in req["any_of"])
    if "integration_any" in req:
        return any(f["integrations"].get(d) for d in req["integration_any"])
    if "domain_min" in req:
        return all(f["domains"].get(d, 0) >= n for d, n in req["domain_min"].items())
    if "cover_class" in req:
        return f["classes"].get(("cover", req["cover_class"]), 0) > 0
    if "binary_class" in req:
        return f["classes"].get(("binary_sensor", req["binary_class"]), 0) > 0
    if "sensor_class_min" in req:
        return all(f["classes"].get(("sensor", c), 0) >= n for c, n in req["sensor_class_min"].items())
    if "gps_trackers_min" in req:
        return f["gps_trackers"] >= req["gps_trackers_min"]
    if "energy" in req:
        return req["energy"] in f["energy"]
    if "addon_any" in req:
        return any(any(w in (slug + " " + name).lower() for w in req["addon_any"]) for slug, name in f["addons"])
    if "entity_like" in req:
        return any(req["entity_like"] in s["entity_id"] for s in f["states"])
    if "hacs" in req:
        return f["hacs"]
    if "supervisor" in req:
        return f["supervisor"]
    return False


def describe(req):
    if "any_of" in req:
        return " or ".join(describe(r) for r in req["any_of"])
    if "integration_any" in req:
        return "the " + " / ".join(req["integration_any"]) + " integration"
    if "domain_min" in req:
        return ", ".join(f"at least {n} {d} entit{'y' if n == 1 else 'ies'}" for d, n in req["domain_min"].items())
    if "cover_class" in req:
        return f"a {req['cover_class']} door cover"
    if "binary_class" in req:
        return f"a {req['binary_class']} sensor"
    if "sensor_class_min" in req:
        return ", ".join(f"{n}+ {c} sensors" for c, n in req["sensor_class_min"].items())
    if "gps_trackers_min" in req:
        return "a phone sending GPS (the kit's app or the HA Companion app)"
    if "energy" in req:
        return f"a {req['energy']} source in the Energy dashboard"
    if "addon_any" in req:
        return "the " + " / ".join(req["addon_any"]) + " app (add-on)"
    if "entity_like" in req:
        return f"a {req['entity_like']} device"
    return json.dumps(req)


def examples(f, domain, n=3):
    ids = sorted(s["entity_id"] for s in f["states"] if s["entity_id"].startswith(domain + "."))
    return ids[:n]


def draft_config(f):
    # Only entities that are working now: old, replaced devices linger as unavailable (a house had five garage covers
    # for two doors).
    live = [s for s in f["states"] if s.get("state") not in ("unavailable", "unknown")]

    def first(domain, pred=lambda s: True):
        for s in sorted(live, key=lambda s: s["entity_id"]):
            if s["entity_id"].startswith(domain + ".") and pred(s):
                return s["entity_id"]
        return None

    garages = [s["entity_id"] for s in live
               if s["entity_id"].startswith("cover.") and (s.get("attributes") or {}).get("device_class") == "garage"]
    cams = [s for s in live if s["entity_id"].startswith("camera.")]
    hi = [s for s in cams if "high" in s["entity_id"]] or [s for s in cams if not any(w in s["entity_id"] for w in ("medium", "low", "package"))]
    people = [s["entity_id"] for s in f["states"] if s["entity_id"].startswith("person.")]
    mode = first("input_select", lambda s: any(o.lower() in ("night", "sleep") for o in (s.get("attributes") or {}).get("options", [])))
    lines = ["# Drafted by start-here from your Home Assistant. Check every line; '# check' marks a guess.", "people:"]
    lines += [f"  - person: {p}" for p in people] or ["  []"]
    lines += ["entities:",
              f"  front_door_lock: {first('lock') or '# none found'}" + ("  # check" if first("lock") else ""),
              f"  garage_doors: [{', '.join(garages)}]" + ("  # check: one per door" if len(garages) > 2 else ""),
              f"  thermostat: {first('climate') or '# none found'}",
              f"  house_mode: {mode or '# none found (an input_select with Night/Sleep options)'}" + ("  # check" if mode else ""),
              f"  weather: {first('weather') or '# none found'}",
              "  cameras:"]
    def cam_name(s):
        n = (s.get("attributes") or {}).get("friendly_name", s["entity_id"])
        for tail in (" High resolution channel", " High Resolution Channel", " High"):
            n = n.removesuffix(tail)
        return n
    lines += [f"    - {{ id: {s['entity_id']}, name: {cam_name(s)} }}" for s in hi] or ["    []"]
    return "\n".join(lines) + "\n"


def main():
    path = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.ha-dashboard-kit/inventory.raw.jsonl")
    raw = load(path)
    f = facts(raw)
    # No states means the snapshot failed: say so rather than report a house with nothing in it.
    if not f["states"]:
        sys.exit(f"No entities in {path}: the snapshot didn't reach Home Assistant. Run collect.sh again and check its output.")
    catalog = json.load(open(CATALOG))
    ready, close, later = [], [], []
    for feat in catalog["features"]:
        missing = [r for r in feat["needs"] if not met(r, f)]
        extra = [describe(r) for r in feat.get("better_with", []) if not met(r, f)]
        (ready if not missing else close if len(missing) == 1 else later).append((feat, missing, extra))

    d = f["domains"]
    out = [f"# What you can build with this Home Assistant", "",
           f"Home Assistant {f['version']} · {sum(d.values())} entities · {len(f['integrations'])} integrations · "
           f"{len(f['addons'])} apps (add-ons) · HACS {'yes' if f['hacs'] else 'no'}", "",
           "Most common kinds: " + ", ".join(f"{k} {v}" for k, v in d.most_common(12)), "", "## Ready now", ""]
    for feat, _, extra in ready:
        dom = next((k for r in feat["needs"] for k in (r.get("domain_min") or {})), None)
        eg = f" — e.g. {', '.join(examples(f, dom))}" if dom else ""
        out.append(f"- **{feat['name']}** (`{feat['skill']}`): {feat['what']}{eg}")
        if extra:
            out.append(f"  - Better with: {'; '.join(extra)}")
    out += ["", "## One step away", ""]
    out += [f"- **{feat['name']}** (`{feat['skill']}`): needs {describe(m[0])}" for feat, m, _ in close] or ["- (nothing)"]
    out += ["", "## Not yet", ""]
    out += [f"- {feat['name']}: needs {', '.join(describe(r) for r in m)}" for feat, m, _ in later] or ["- (nothing)"]
    out += ["", "## Before building", ""]
    gaps = [c for c in catalog["setup_checks"] if not met(c["check"], f)]
    out += [f"- {c['why']}" for c in gaps] or ["- Nothing missing."]
    out += ["", "## Suggested order", "",
            "1. Read `ha-backend` (where logic lives, how to change HA safely).",
            "2. The phone app with the house's most-used controls.",
            "3. Cameras, then the other surfaces (Mac, TV, watch) as wanted."]

    base = os.path.dirname(path)
    with open(os.path.join(base, "report.md"), "w") as fh:
        fh.write("\n".join(out) + "\n")
    with open(os.path.join(base, "config.local.yaml"), "w") as fh:
        fh.write(draft_config(f))
    os.chmod(os.path.join(base, "report.md"), 0o600)
    os.chmod(os.path.join(base, "config.local.yaml"), 0o600)
    print("\n".join(out))
    print(f"\nWrote {base}/report.md and {base}/config.local.yaml")


if __name__ == "__main__":
    main()
