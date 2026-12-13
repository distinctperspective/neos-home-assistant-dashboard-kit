#!/usr/bin/env python3
"""Read Home Assistant's recorder database read-only: an entity's states, or events of one type.

Runs on HA (the SSH add-on, or a command_line script inside Core) where /config is mounted. From a laptop:

    ssh <ha-ssh> python3 - states sensor.example_temperature --hours 6 < recorder_query.py
    ssh <ha-ssh> python3 - states device_tracker.phone_alex --hours 24 --attrs latitude,longitude,gps_accuracy < recorder_query.py
    ssh <ha-ssh> python3 - events my_app_debug --hours 12 < recorder_query.py
    ssh <ha-ssh> python3 - stats sensor.example_energy --hours 48 < recorder_query.py

Prints one JSON line per row, oldest first. Times are local ISO strings.

Why read-only: `mode=ro` never takes a write lock, so HA keeps recording while this runs; `timeout` waits out
HA's own commits instead of failing with "database is locked". The recorder keeps about 10 days of states and
events by default; long-term statistics (hourly) stay.

Schema used (HA 2023.4 and later):
  states(metadata_id, state, attributes_id, last_updated_ts) -> states_meta(entity_id), state_attributes(shared_attrs)
  events(event_type_id, data_id, time_fired_ts)               -> event_types(event_type), event_data(shared_data)
  statistics(metadata_id, start_ts, mean, min, max, state, sum) -> statistics_meta(id, statistic_id)
"""
import argparse
import json
import sqlite3
import sys
import time
from datetime import datetime

DB = "file:/config/home-assistant_v2.db?mode=ro"


def iso(ts):
    return datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


def states(c, entity_id, since, attrs):
    meta = c.execute("select metadata_id from states_meta where entity_id = ?", (entity_id,)).fetchone()
    if not meta:
        sys.exit(f"{entity_id}: not in the recorder (excluded, renamed, or older than the purge window)")
    q = (
        "select s.last_updated_ts, s.state, a.shared_attrs from states s "
        "left join state_attributes a on s.attributes_id = a.attributes_id "
        "where s.metadata_id = ? and s.last_updated_ts > ? order by s.last_updated_ts"
    )
    for ts, state, shared in c.execute(q, (meta[0], since)):
        row = {"at": iso(ts), "state": state}
        if attrs:
            try:
                a = json.loads(shared or "{}")
            except ValueError:
                a = {}
            row.update({k: a.get(k) for k in attrs})
        print(json.dumps(row))


def events(c, event_type, since):
    q = (
        "select e.time_fired_ts, d.shared_data from events e "
        "join event_types t on e.event_type_id = t.event_type_id "
        "left join event_data d on e.data_id = d.data_id "
        "where t.event_type = ? and e.time_fired_ts > ? order by e.time_fired_ts"
    )
    for ts, data in c.execute(q, (event_type, since)):
        try:
            payload = json.loads(data or "{}")
        except ValueError:
            payload = data
        print(json.dumps({"at": iso(ts), "data": payload}))


def stats(c, statistic_id, since):
    meta = c.execute("select id from statistics_meta where statistic_id = ?", (statistic_id,)).fetchone()
    if not meta:
        sys.exit(f"{statistic_id}: no long-term statistics (needs a state_class, or an external statistic id)")
    q = "select start_ts, mean, min, max, state, sum from statistics where metadata_id = ? and start_ts > ? order by start_ts"
    for ts, mean, mn, mx, state, total in c.execute(q, (meta[0], since)):
        print(json.dumps({"start": iso(ts), "mean": mean, "min": mn, "max": mx, "state": state, "sum": total}))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("kind", choices=["states", "events", "stats"])
    p.add_argument("target", help="entity_id, event type, or statistic_id")
    p.add_argument("--hours", type=float, default=24)
    p.add_argument("--attrs", default="", help="states only: comma-separated attributes to include")
    p.add_argument("--db", default=DB, help="SQLite URI (keep ?mode=ro)")
    a = p.parse_args()
    if "mode=ro" not in a.db:
        sys.exit("refusing to open the recorder without mode=ro")
    since = time.time() - a.hours * 3600
    c = sqlite3.connect(a.db, uri=True, timeout=20)
    try:
        if a.kind == "states":
            states(c, a.target, since, [x for x in a.attrs.split(",") if x])
        elif a.kind == "events":
            events(c, a.target, since)
        else:
            stats(c, a.target, since)
    finally:
        c.close()


if __name__ == "__main__":
    main()
