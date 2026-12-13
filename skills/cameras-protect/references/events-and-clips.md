# Protect events, stills and clips through HA

No HA package is needed: the UniFi Protect integration lists every event in HA's media browser, each with a still
and a clip, and HA exports any stretch of continuous recording. The apps read those over the WebSocket.

## 1. Find the camera's folder

```json
{"type": "media_source/browse_media", "media_content_id": "media-source://unifiprotect"}
```

Each child is a camera folder, `media-source://unifiprotect/<nvr>:browse:<protect camera>`. Its `thumbnail` is
`/api/camera_proxy/camera.driveway…`. Match the entity id with `camera_proxy/(camera\.[a-z0-9_]+)` and cache the map;
it doesn't change. Why: the folder uses Protect's ids, and the thumbnail path is the only place the entity id appears.

## 2. One folder per day

```
<folder>:all:range:<year>:<month>:<day>      e.g. …:all:range:2026:12:3   (no zero padding)
```

Browse today and each of the last N days (N+1 folders, so the partial first day is covered) in parallel, ignore
failures per day, de-duplicate by `media_content_id`, sort oldest first. A week is quick; Protect keeps about 30 days.

Never use the `recent` ("Last 7 Days") listing. Why: it is capped at a few hundred events counting from the oldest;
on a busy camera it stopped four days back and the newest events never came.

Refresh every minute while the screen is open, and move the timeline's end to "now" only while watching live (hold
it still while the viewer is scrubbing).

## 3. Parse the title

The title is the only source of time, length and kind:

```
"11/28/26 22:07:06 21s Object Detection - Person"
 ^start, HA's local time  ^length  ^what
```

```ts
const TITLE = /^(\d{1,2})\/(\d{1,2})\/(\d{2,4}) (\d{1,2}):(\d{2}):(\d{2}) (\d+)s (.+)$/;
// keep only items whose media_content_id contains ":event:"; 2-digit years are 20xx
```

Kind from the "what" text, first match wins: `ring` → ring; `person` or `face` → person; `vehicle` or `license` →
vehicle; `animal`; `package`; `audio` / `sound` / `alarm` → sound; anything else → motion. Treat motion and sound as
background, the rest as detections.

- Protect logs a motion event alongside each person or vehicle, seconds apart. When picking "the event at this time",
  prefer a detection within 60 s of the nearest event. Why: the motion entry for the same moment would otherwise win
  and label a person as "Motion".
- The app and HA must share a time zone for the parse to be right (titles carry no offset).

## 4. Stills

The item's `thumbnail` is `/api/unifiprotect/thumbnail/…?width=…&height=…`. Replace the width/height query to get the
size you need (480×270 for a band, 1280×720 full screen). Send `Authorization: Bearer <access token>`, refreshing the
token first if it expired. Why: these paths aren't signed, unlike the clip URLs.

## 5. Event clips

```json
{"type": "media_source/resolve_media", "media_content_id": "<event media_content_id>"}
```

returns a signed `url` (prefix your HA base URL if it is relative). No header needed.

## 6. Any stretch of recording

If the cameras record continuously (Protect recording mode "always"), any minute plays:

```
/api/unifiprotect/video/<nvr>/<camera>/<startISO>/<endISO>
```

- `<nvr>` and `<camera>` come from the folder id (`unifiprotect/<nvr>:browse:<camera>`).
- Times in UTC written as `2026-12-03T14:05:00+00:00` (the form that worked; `Z` was never tested). They are path
  segments, so no fractional seconds.
- Sign it: `{"type": "auth/sign_path", "path": "<path>", "expires": 600}` → `result.path`.
- One minute is about 9 MB and came back in under a second on the home network. Play a minute at a time and roll on
  to the next when one ends, up to now.

## 7. Download, then play

Protect clip URLs ignore byte ranges: every request gets 200 and the whole file. Apple players (AVPlayer, expo-video
on iOS) need ranges to stream an MP4, so streaming the URL failed and the screen fell back to live.

- Download to the caches folder, keyed by event id (or `range-<unix start>`), then play the local file.
- Reuse the file if it exists; prune old clip files on the phone.
- Show the event's still with a spinner (or a progress bar) while downloading. A clip is a few MB, about a second at
  home.

## 8. A correct clock over playback

Protect starts a clip 3-5 s before its event, at a keyframe, and the clip runs that much longer than the event. Checked
on three clips: 29 s for a 26 s event that began 3 s early; 30.7 s and 26.75 s for 26 s and 22 s events, 5 s early.

```swift
// clipLength = player item's duration once known; e.seconds = length from the title
let lead = clipLength > 0 ? min(8, max(0, clipLength - Double(e.seconds))) : 0
let onScreen = e.at.addingTimeInterval(currentTime - lead)
```

Reset `currentTime` and `clipLength` when a new clip starts, so one clip's length is never used for the next.

## 9. Useful rules on top

- **An alert opens the visit behind it, not live.** Tapping a package (or other alert) entry in a timeline opens the
  camera seeked to the newest person, package or vehicle event that started in the 20 minutes before the alert (or
  up to 30 s after); with none, 2 minutes before the alert. Why: the package check runs every few minutes and after
  the visitor leaves, so the alert lands after the visit; it opened live video of an empty porch, and the alert's own
  time shows the package already there, not who brought it.
- **Clips never end on black.** Loop the clip or hold its last frame. Why: clip views ended on a black frame, and the
  owner asked for it gone.
- **Names on events:** if a face service posts "<name> is at the front door" to an HA timeline sensor with a link to
  the camera, match it to a person/ring event when the alert falls between 30 s before the event's start and 3 min
  after its end. Keep that matching in one place per app, reading the HA sensor; don't store names in the app.
- **Timeline layout that worked:** stills on the band itself (detections first, motion fills gaps), nothing floating
  over the picture; let go of the band plays recording from the playhead; tap a still plays its clip; pinch to zoom
  4-1440 px/hour. Vertical band at the right edge in landscape, oldest at the top, now at the bottom. Why: with newest
  at the top, "drag down to look back" did nothing.
- **Apple TV:** one row of detections (no motion-only events, they bury the rest), newest first; Select plays full
  screen; Back always returns to live.

## 10. Camera alerts (HA automations)

The alert rules live in HA; the apps only show them and open the visit (section 9).

- **Trigger on Protect's smart detections** (person, vehicle, animal), not plain camera motion or a PIR, and say what
  was seen: "Car in the driveway", not "Movement". Why: plain-motion triggers fired about 340 times a week, every one
  reading "Movement".
- **An event entity's state is a timestamp.** Trigger on any state change (with `not_from` / `not_to` unavailable
  and unknown) and filter on the `event_type` attribute. A trigger written `to: "on"` never fires.
- **Trigger ring automations on the doorbell's ring event entity,** not its press binary sensor. Why: the binary
  sensor stopped reporting presses, and the ring announcement silently never fired.
- **One automation per camera, or a cooldown per camera.** Why: one shared 3-minute cooldown let a driveway alert
  swallow the "named person at the front door" alert that came seconds after it.
- **Skip alerts for a few minutes after the door lock was used or a household member arrived.** Why: those detections
  are the household itself.
- Prove a detection type fires on that camera before alerting on it (`setup-and-health.md`).
- Face names on door alerts come from a face service; its triggers and timing are in the `server-services` skill.
