"""Train the face service from old UniFi Protect person detections. Run by hand on the HA box:

    python3 train_faces.py [days=30] [--count] [--recover] [--until=YYYY-MM-DD]

Settings come from the environment:
    FACES_URL      the service, e.g. http://<service>:8765
    FACES_SECRET   the name of the token in /config/secrets.yaml (default faces_token)
    FACES_CAMERAS  JSON {"<Protect camera name, lower case>": "<service camera id>"},
                   e.g. {"front doorbell": "front_doorbell", "front driveway": "front_driveway"}

For each person event on those cameras in the last <days>, exports the clip from Protect (from 0.5 s before the event,
at most 10 s) and POSTs it to the service's /ingest. The service adds faces it is sure of to that person's `auto`
faces and saves the rest for its review page. Calls /reload at the end. Progress: /tmp/train_faces.log.

--count only reports how many events there are. --recover asks the service only to re-read clips for pictures of
faces it already knows (nothing new is learned). --until stops at events before that date.

Standard library only (it runs in the HA container). The Protect login is the UniFi Protect integration's own,
read from HA's config entries; nothing that holds a credential is printed or logged.
"""

import http.cookiejar
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

APP = os.environ["FACES_URL"].rstrip("/")
SECRET = os.environ.get("FACES_SECRET", "faces_token")
CAMERAS = json.loads(os.environ["FACES_CAMERAS"])
LOG = "/tmp/train_faces.log"
DAY_MS = 86400000


def log(msg):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + msg + "\n")


def main():
    days = int(next((a for a in sys.argv[1:] if a.isdigit()), "30"))
    count_only = "--count" in sys.argv
    recover = "&recover=1" if "--recover" in sys.argv else ""
    until = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--until=")), None)
    token = re.search(rf'^{re.escape(SECRET)}:\s*"?([^"\n]+)"?', open("/config/secrets.yaml").read(), re.M).group(1)

    # Read-only use of HA's stored integration config: the same Protect login HA already has.
    cfg = next(e["data"] for e in json.load(open("/config/.storage/core.config_entries"))["data"]["entries"]
               if e["domain"] == "unifiprotect")
    base = f"https://{cfg['host']}:{cfg.get('port', 443)}"
    op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()),
                                     urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.open(urllib.request.Request(base + "/api/auth/login", headers={"Content-Type": "application/json"},
            data=json.dumps({"username": cfg["username"], "password": cfg["password"]}).encode()), timeout=10)
    cams = {c["id"]: CAMERAS[(c.get("name") or "").lower()]
            for c in json.load(op.open(base + "/proxy/protect/api/cameras", timeout=10))
            if (c.get("name") or "").lower() in CAMERAS}

    now = int(time.time() * 1000)
    start = now - days * DAY_MS
    if until:
        now = int(time.mktime(time.strptime(until, "%Y-%m-%d")) * 1000)
    events = []
    while start < now:  # a day at a time: the events API caps how many it returns
        end = min(start + DAY_MS, now)
        for e in json.load(op.open(f"{base}/proxy/protect/api/events?start={start}&end={end}"
                                   f"&types=smartDetectZone&limit=1000", timeout=60)):
            if e.get("camera") in cams and "person" in (e.get("smartDetectTypes") or []) and e.get("end"):
                events.append(e)
        start = end
    events.sort(key=lambda e: e["start"])
    per = {}
    for e in events:
        per[cams[e["camera"]]] = per.get(cams[e["camera"]], 0) + 1
    print(json.dumps({"days": days, "events": len(events), "per_camera": per}))
    if count_only:
        return

    open(LOG, "w").close()
    log(f"start: {len(events)} events {per}")
    totals, unknown, failed, recovered = {}, 0, 0, 0
    for n, e in enumerate(events, 1):
        cam = cams[e["camera"]]
        try:
            clip = op.open(f"{base}/proxy/protect/api/video/export?camera={e['camera']}&start={e['start'] - 500}"
                           f"&end={min(e['end'], e['start'] + 10000)}&channel=0", timeout=60).read()
            stamp = time.strftime("%Y%m%d%H%M%S", time.localtime(e["start"] / 1000))
            for attempt in range(6):  # a redeploying app refuses connections for about 30 s
                try:
                    r = json.load(urllib.request.urlopen(urllib.request.Request(
                        f"{APP}/ingest?camera={cam}&stamp={stamp}{recover}", data=clip, method="POST",
                        headers={"X-Token": token, "Content-Type": "video/mp4"}), timeout=300))
                    break
                except (urllib.error.URLError, ConnectionError):
                    if attempt == 5:
                        raise
                    time.sleep(10)
            for k, v in r.get("sure", {}).items():
                totals[k] = totals.get(k, 0) + v
            unknown += r.get("unknown", 0)
            recovered += r.get("recovered", 0)
        except Exception as x:  # one bad clip shouldn't stop the run
            failed += 1
            log(f"{n}: {cam} failed {type(x).__name__}")
        if n % 10 == 0 or n == len(events):
            log(f"{n}/{len(events)} sure={totals} unknown={unknown} recovered={recovered} failed={failed}")
    urllib.request.urlopen(urllib.request.Request(f"{APP}/reload", data=b"", method="POST",
                                                  headers={"X-Token": token}), timeout=60)
    log(f"done sure={totals} unknown={unknown} recovered={recovered} failed={failed}")


main()
