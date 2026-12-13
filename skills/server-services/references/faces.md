# Face recognition at the door and driveway

Local matching with InsightFace `buffalo_l` (detection + recognition only) on CPU, `det_size=(640, 640)`. The same
model Immich uses, so Immich's stored embeddings compare directly if you ever read them.

> **A photo can fool this.** The model matches 2D pictures and has no live-face check: a printed photo or a phone screen
> showing an enrolled person matches like the real person. Fine for naming people in alerts. For a lock, require a
> second fact a photo can't supply (their phone at home) or a door reader that does its own live-face check (UniFi
> Access Face Unlock at Secure or Most Secure; not UniFi Protect's camera face recognition), tested with a photo. Setup, in order, with the warnings: `face-unlock-setup.md`.

## Keep the stream open

- Open each camera's RTSP stream at start and keep it open, reconnecting on its own (2 s pause between tries).
  Connecting on demand took 1-5 s over a Wi-Fi doorbell, and a face is often in view for only about 2 s, so checks
  that started by connecting missed it.
- Set `OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp` **before** importing `cv2`. Set open/read timeouts (6 s /
  4 s) so a dead stream raises instead of hanging.
- Keep a ring buffer: the newest frame plus one frame every 0.25 s from the last 2.5 s. A check looks at that first,
  because Protect's event reaches HA after the person has already walked into view.
- A feed is "live" when its newest frame is under 3 s old. A check waits up to 6 s for a reconnect, then answers
  `No video`.
- Use the High channel (1600x1200 on a doorbell). It needs a good link: at -75 dBm / 6.5 Mbps the doorbell refused
  RTSP on High; moved to an AP at -64 dBm it worked. **If checks come back "No video", look at the camera's Wi-Fi
  first** (what to read and aim for: `cameras-protect` skill, `references/setup-and-health.md`).

### Clock gotcha

Track how far decoded video trails real time (stream position vs wall clock since open). Watch a fixed span of
*video* time after the request (10 s), not wall time, but never more than 18 s of wall time: a Wi-Fi camera delivers
video in bursts up to about 5 s late, and a walk-up's frames once arrived after a 10 s wall-clock watch had ended.

Clamp a frame's "filmed at" time to no later than when it arrived. Once a doorbell's stream clock jumped about 39 s
ahead of real time, every frame looked filmed in the future, and every check ended at once with 0 frames for over
three days. Symptom: `"frames": 0` with a large negative `lag_s` in the check log.

## Matching

| Setting | Value | Why |
| --- | --- | --- |
| Score | mean cosine similarity of the person's 5 closest faces | |
| `MATCH` | 0.45 | general threshold |
| `MARGIN` | 0.05 over the runner-up | |
| Doorbell one-frame name | score >= `MATCH + 0.08` | close-up faces are reliable |
| Driveway | 2 frames, each >= 0.55 | far, night-time faces named the wrong relative from one frame at 0.50-0.57 |
| Face counted at all | det score >= 0.6, width >= 40 px | |
| "Unknown" (a stranger) | 2+ clear faces: det >= 0.75, width >= 50 px | one blurry red blob (a tail light at night) became "someone we don't know" |
| Stop | 1 s after any person is settled by 2 agreeing frames | 3 s made the welcome and unlock slow; stopping at the first settled person missed a second person leaving with them |
| Auto-unlock | 2-4 frames at 0.60+, or 5+ at 0.55+ (in HA) | see below |

Hold the model behind a lock; one model, many threads. Count live checks running; batch training waits while any is.

Save the clearest unplaced face (picture + embedding) of every check to `data/unknown/` for the review page, even
when someone else was named (it may be someone with them). Delete those after 7 days.

## Known faces: storage and pages

- One picture + one embedding per face: `data/faces/<name>/<label|auto>-<id>.{jpg,npy}`. `label` = named by a
  person, `auto` = added by the trainer. An earlier format kept one picture-less array per person and couldn't be
  audited; going back to the original clips was the only way to recover the pictures.
- **Review page** (`/review`): unplaced faces grouped by similarity, biggest group first; name a group and its faces join
  that person, or skip it.
- **Audit page** (`/faces?person=`): a person's faces sorted least like the rest of their set first, red when a face
  is closer to someone else's set. Select and remove, or move to the right person. Removed faces go to
  `data/removed/<time>/`, never deleted.
- Reload known faces every 30 minutes and after any label/edit.

### Where good faces come from

- **The cameras' own faces.** A doorbell looks down on people; phone photos rarely do. With only photo-library
  pictures it named 16 of 55 visits; the rest came back Unknown, mostly because of the angle.
- **Not old photo-library pictures.** Turning on the photo library's named people (read live from Immich's
  Postgres: `person` → `asset_face` → `face_search.embedding`) made one person get named for almost everyone, because
  the photos were years old. It's off; people with no doorbell faces simply aren't recognized.
- Seed each regular with dozens of labeled doorbell faces from recorded visits (40-90 per person worked).

## Training from old clips

`scripts/train_faces.py` on the HA box:

1. Logs in to Protect with the UniFi Protect integration's own stored login (read from HA's config entries, never
   printed).
2. Lists `smartDetectZone` events with `person`, **one day at a time** (the events API caps how many it returns).
3. Exports each event's first 10 s from 0.5 s before it starts, and POSTs the MP4 to `/ingest?camera=&stamp=`.
4. Calls `/reload` once at the end.

The service samples 2 frames per second of each clip:

- A face clearly matching someone (>= 0.55 and 0.10 ahead of the runner-up) becomes that person's `auto` face.
- Faces below `MATCH` go to the review page (the best 3 per clip).
- Known faces aren't reloaded during a run, so a run can't feed on its own guesses.
- Stop adding `auto` faces for a person at **400**. A set that hit the cap was polluted with other people and got
  that person named for strangers; audit `auto` sets on `/faces` after every big run.
- **When one person keeps collecting weak matches, prune before touching thresholds.** Compare their `label` and
  `auto` counts and remove the least typical faces on `/faces`. Why: a person with 333 `auto` faces and 14 named ones
  collected other people's 0.50 matches; a threshold change would have hurt everyone else.

First run over 30 days was 809 clips. `--count` reports how many events there are without sending anything.

## When HA asks for a check

- **On doorbell motion as well as person detections and rings.** Why: Protect logged a test walk-up only as motion,
  never as a person, so the check never ran; a replay of the clip showed it would have named the person.
- **Update the "who's there" sensor only when a face was seen.** The event carries the trigger, so motion-started
  checks with no face are ignored (see `architecture.md`). Why: otherwise passing cars overwrite it.
- **Skip the face check while the door is already unlocked.** Gate the "who's there / auto-unlock" automation on the
  lock being locked; while it's unlocked, send the plain person alert at once. Why: after an auto-unlock the doorbell
  kept showing WELCOME and the alert kept waiting for face results that could no longer change anything.

- **On a camera that sees the street, start checks on person detection only,** and give each camera its own check
  automation. Why: cars pass a driveway all day, and a shared automation lets a driveway check block a doorbell one.
  Treat names from a distant camera as display only; never unlock from them.

## Privacy and alerts (HA side)

- Who gets which alert is an HA rule. Default: the person named doesn't get the alert about themselves ("Alex is at
  the front door" goes to everyone else). Make "get alerts about myself" a per-person choice; one household member
  wanted all of them.
- The apps show first names only, or "Someone new" for an Unknown, for 10 minutes (`show_until` attribute).
- The driveway alert skips a "person, no clear face" alert for 10 minutes after someone was recognized there: it was
  almost always them still outside (four alerts in 12 minutes).
- The person alert waits up to 20 s for the face result so it can name people instead of "Someone" (it was 12 s:
  a Wi-Fi doorbell's video can arrive about 5 s late, and the check watches 10 s of video).
- The doorbell's screen can show `WELCOME <NAME>` or `UNKNOWN VISITOR`. Show the welcome only when the unlock
  conditions pass, using the same template as the unlock step, so the screen and the lock can't disagree. Why: an
  evening arrival was greeted by name but not let in, and the person assumed the lock was broken.
- A UniFi Protect doorbell's screen shows only texts registered beforehand (`unifiprotect.add_doorbell_text`): one
  per person, plus the fixed ones. The script skips a name with no text, restores what was showing after a minute,
  and uses `mode: restart` so a new visitor restarts the minute. When someone is recognized but their unlock switch
  is off, show "auto unlock disabled" instead of a welcome, so they know the door won't open.
- Face data, review pages and unknown faces never leave the server. Don't name household members in code comments
  that go to a shared repo.

## Auto-unlock (HA side)

All of: a face match strong enough for the number of agreeing frames, that person's
`input_boolean.auto_unlock_<person>` is on (off by default, set by the owner), and their phone's location has them
home. Then unlock and relock after 2 minutes. A printed photo passes the face check; the phone check is the safety,
and it doesn't cover a photo of someone who is already home.
Never drop a condition without the owner's say.

| Agreeing frames | Minimum score |
| --- | --- |
| 2-4 | 0.60 |
| 5 or more | 0.55 |

Why: an evening arrival matched 7 of 7 frames at 0.564 and didn't unlock under a flat 0.60. Many frames agreeing in
poor light is stronger evidence than one bright frame.

## Checking accuracy

`docker logs -t <container> | grep " check "`: one JSON line per check with camera, frames, faces, name, confidence,
votes, lag_s, ms. A week of driveway checks: about 80 of 190 had no usable face, and none of 102 names was for
someone whose phone had them away. That cross-check (name vs phone location) is the cheapest accuracy test there is.
