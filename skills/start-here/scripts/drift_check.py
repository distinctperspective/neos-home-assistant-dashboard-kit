#!/usr/bin/env python3
"""Find drift between surfaces:
- features on some surfaces and not others without a reason (from the project's FEATURES.md matrix),
- Home Assistant entity ids hard-coded on some surfaces and not others,
- ids that no longer exist in Home Assistant.

    python3 drift_check.py phone=src mac=mac/Sources tv=tv/Sources widgets=targets \
        [--features FEATURES.md] [--inventory ~/.ha-dashboard-kit/inventory.raw.jsonl]

Reads source files only. Prints a review list; exit code is always 0 (differences can be deliberate).
"""
import json
import os
import re
import sys
from collections import defaultdict

DOMAINS = (
    "alarm_control_panel|automation|binary_sensor|button|calendar|camera|climate|cover|device_tracker|event|fan|"
    "input_boolean|input_number|input_select|input_text|light|lock|media_player|number|person|scene|script|select|"
    "sensor|siren|switch|update|vacuum|water_heater|weather|zone"
)
# In code an entity id is a string: quoted, so file names (calendar.ts) and member access (button.current) don't count.
QUOTED = re.compile(r"(?<=[\"'`])(" + DOMAINS + r")\.([a-z0-9]+(?:_[a-z0-9]+)*)(?=[\"'`])")
# In YAML and JSON ids are often bare.
BARE = re.compile(r"(?<![\w.])(" + DOMAINS + r")\.([a-z0-9]+(?:_[a-z0-9]+)*)(?![\w(.])")
CONFIG_EXTS = {".yaml", ".yml", ".json"}
SYMBOL_STYLES = {"fill", "slash", "rotation", "circle", "square", "badge", "open", "fill_badge"}
EXTS = {".ts", ".tsx", ".js", ".jsx", ".swift", ".kt", ".java", ".dart", ".yaml", ".yml", ".json"}
SKIP_DIRS = {"node_modules", ".git", "build", "Pods", "DerivedData", ".expo", "dist", "__tests__", "Tests", "test", "tests"}


def scan(root):
    found = defaultdict(set)
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            ext = os.path.splitext(name)[1]
            # Test fixtures name made-up entities.
            if ext not in EXTS or ".test." in name or ".spec." in name:
                continue
            path = os.path.join(base, name)
            try:
                text = open(path, errors="ignore").read()
            except OSError:
                continue
            for m in (BARE if ext in CONFIG_EXTS else QUOTED).finditer(text):
                # Apple's SF Symbol names look like entity ids ("lock.fill", "fan.slash"): skip them near an image
                # name, and the symbol styles that are never entity ids.
                line = text[text.rfind("\n", 0, m.start()) + 1 : text.find("\n", m.end())]
                if ext == ".swift" and ("systemName" in line or "systemImage" in line or "Image(" in line):
                    continue
                if m.group(2) in SYMBOL_STYLES:
                    continue
                # A prefix test ("starts with camera.driveway") matches today's ids by design; it isn't a stale id.
                if any(w in line for w in ("startsWith(", "hasPrefix(", "startswith(", "prefix")):
                    continue
                found[f"{m.group(1)}.{m.group(2)}"].add(os.path.relpath(path, root))
    return found


def live_ids(path):
    try:
        for line in open(os.path.expanduser(path)):
            m = json.loads(line)
            if m.get("type") == "get_states" and isinstance(m.get("result"), list):
                return {s["entity_id"] for s in m["result"]}
    except (OSError, ValueError):
        pass
    return None


def feature_gaps(path):
    """Cells in the FEATURES.md table that are drift: todo, blank, or a bare "no" without a reason."""
    rows, header = [], None
    for line in open(path):
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        rows.append(cells)
    gaps = []
    for cells in rows:
        feature = cells[0]
        for surface, cell in zip(header[1:], cells[1:]):
            c = cell.lower()
            if c in ("", "no", "-", "—") or c.startswith("todo"):
                gaps.append((feature, surface, cell or "blank"))
    return header[1:] if header else [], gaps


def main(argv):
    surfaces, inventory, features = {}, None, None
    it = iter(argv)
    for a in it:
        if a == "--inventory":
            inventory = next(it, None)
        elif a == "--features":
            features = next(it, None)
        elif "=" in a:
            k, v = a.split("=", 1)
            surfaces[k] = v
    if features:
        cols, gaps = feature_gaps(features)
        print(f"Features missing on a surface with no reason ({len(gaps)}), from {features}:")
        for feature, surface, cell in gaps:
            print(f"  {feature} — {surface}: {cell}")
        print()
    if len(surfaces) < 2:
        if not features:
            print(__doc__.strip())
        return 0
    used = {name: scan(path) for name, path in surfaces.items()}
    names = list(surfaces)
    print("Hard-coded entity ids per surface:", ", ".join(f"{n} {len(used[n])}" for n in names))
    every = sorted(set().union(*[set(u) for u in used.values()]))
    partial = [(e, [n for n in names if e in used[n]]) for e in every]
    partial = [(e, on) for e, on in partial if 1 < len(on) < len(names) or (len(on) == 1 and len(names) > 1)]
    print(f"\nOn some surfaces but not others ({len(partial)}):")
    for e, on in partial[:200]:
        missing = [n for n in names if n not in on]
        print(f"  {e}: on {', '.join(on)}; not on {', '.join(missing)}")
    live = live_ids(inventory) if inventory else None
    if live is not None:
        gone = [e for e in every if e not in live]
        print(f"\nNot in Home Assistant any more ({len(gone)}):")
        for e in gone[:200]:
            where = "; ".join(f"{n}: {sorted(used[n][e])[0]}" for n in names if e in used[n])
            print(f"  {e}  ({where})")
    print("\nReview these: some differences are deliberate. Fewer hard-coded ids is the goal (read them from config or HA).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
