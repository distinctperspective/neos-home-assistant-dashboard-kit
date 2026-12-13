---
name: cameras-protect
description: This skill should be used when building or fixing UniFi Protect camera views in a custom Home Assistant front end (phone, Mac, Apple TV): live video that lags, starts slowly or freezes, a go2rtc relay for low-latency HLS, AVPlayer live settings, LIVE / NOT LIVE indicators, an event timeline or scrubber from Protect events, playing event clips or continuous recording, camera alerts, doorbell talk-back, or porch package detection. It also covers Protect camera setup and health seen from HA: a camera with no stream, a frozen snapshot, weak Wi-Fi, NVR status. Trigger words include "camera is 10 seconds behind", "camera takes forever to open", "stuck on one frame", "can't play this camera", "event clips won't play", "camera timeline", "doorbell talk", "no sound after talking", "package on the porch", "snapshot is old".
---

# UniFi Protect cameras in custom HA front ends

Home Assistant's UniFi Protect integration already exposes everything the apps need: live streams, every event with
a still and a clip, and any stretch of continuous recording. The apps read those through HA; nothing is copied into an
app or a second database. This skill covers the parts that were not obvious: which live path is fast enough, the
player settings that keep it live, where events really come from, and why Protect clips won't stream on Apple players.

Put your own camera entity ids and relay details in `config.yaml` (see `templates/config.example.yaml`). Examples
below use `camera.doorbell` and `camera.driveway`.

## When to use which reference

| Task | Read |
|---|---|
| Live view lags, freezes, starts slowly, never starts, or shows a still that looks live | `references/live-video.md` |
| Setting up a go2rtc relay for HLS, stream names, Basic auth | `references/live-video.md` |
| Event timeline, stills, clips, continuous recording, running clock over a clip, camera alerts | `references/events-and-clips.md` |
| Doorbell talk-back, porch package alerts | `references/talkback-and-packages.md` |
| Camera has no stream, frozen snapshot, Wi-Fi link, RTSP secrets, renamed entity, night vision, NVR status | `references/setup-and-health.md` |

## Rules

### Live video

1. **Pick the live path by platform.** Mac (and phone): WebRTC through HA's built-in go2rtc
   (`camera/webrtc/offer`), well under a second behind. Apple TV: HLS from a go2rtc relay, about 2 s behind. Why:
   tvOS has no web view, so no browser WebRTC; HA's own `camera/stream` HLS ran about 10 s behind (up to 30 s seen),
   which misses whoever just rang.
2. **If HA offers only HLS while go2rtc runs, check `frontend_stream_type`.** go2rtc may not have attached because
   Protect loaded first; ask the owner, reload the UniFi Protect integration (10-20 s offline), and check again after
   every HA restart. Why: cameras ran 10-30 s behind on HLS until one reload gave every camera WebRTC, live in ~2 s.
3. **Relay HLS beats HA HLS.** A go2rtc relay on a home server serves HLS in ~0.5 s segments; HA's stream uses long
   segments. Why: measured ~2 s vs ~10 s behind on the same cameras.
4. **Measure start-up per step and per surface before changing anything.** Time a cold and a warm camera, and log
   connection done, first decoded frame and fps for the first 12 s. Fix only the slow surface. Why: "one frame a
   second everywhere" was healthy on phone and tablet (first frame in 0.4-3.4 s); only one surface, after screen
   wake, was slow. A cold camera took 11 s, all of it HA waiting for a 10 s Protect segment, not the network.
5. **Turn on HA's per-camera "Preload stream"** for cameras people open often. Why: cold open went from 11 s to
   0.02 s. A Protect integration reload or an entity rename drops it (see `references/live-video.md`).
6. **Send the relay's Basic auth on the asset, not the URL.** Set `AVURLAssetHTTPHeaderFieldsKey` with
   `Authorization: Basic …`. Why: the relay asks for auth on the playlist and on every segment, and the asset's
   headers go out with all of them.
7. **Use these AVPlayerItem settings:** `configuredTimeOffsetFromLive = 1.5 s`, `preferredForwardBufferDuration = 1`,
   `automaticallyPreservesTimeOffsetFromLive = true`. Why: HLS players start about 3 segments back by default.
8. **Never set `automaticallyWaitsToMinimizeStalling = false`.** Why: the player jumped to the live edge, ran out of
   video and froze on one frame.
9. **Re-play when paused while `readyToPlay`.** Observe `timeControlStatus`; if it is `.paused` and the item is
   `.readyToPlay`, call `play()`. Why: a stall at the live edge pauses the player and it never resumes on its own.
10. **Start with audio live at volume 0; never start muted.** The speaker button changes only the volume. Why: a
    player started with `muted = true` skipped setting up audio, and sound came ~10 s after unmute (the next segment).
11. **On tvOS, never hide the player layer.** Keep it fully shown underneath and overlay the camera's still. Why: the
    Apple TV doesn't play a hidden player; the simulator does, so it passed there and showed only stills on the real TV.
12. **On the Mac, never make the WebRTC web view see-through.** Keep it opaque underneath and cover it with the still.
    Why: at opacity 0 WebKit throttles its drawing; once shown it decoded 60-90 fps but drew 1-3 fps for seconds.
13. **Reconnect WebRTC on screen wake or unlock.** Why: while the display slept the video kept arriving but wasn't
    drawn; on wake it worked through the backlog at about one frame a second for 8-10 s.
14. **Pause the small live previews while the same camera is full screen**, on every surface. Why: the full-screen
    player ran on top of still-playing previews and stuttered and loaded slowly.
15. **On retry, set the URL to nil first, then load again.** Why: HA and the relay hand back the same URL, so a player
    that failed once (stream not ready) is never replaced and the view stays on the still.
16. **Retry quietly every ~1.5 s; show "Can't play this camera" only after 30 s.** Why: streams take a few seconds
    to start, and an early error message flashed on cameras that then played fine.
17. **A "gave up" flag must not hide the LIVE badge once video finally plays.** Show LIVE when playing, whatever
    happened before. Why: one camera took over 30 s, then played with no badge.
18. **Keep the still and a NOT LIVE · LOADING chip until the first decoded frame.** Not "a URL was loaded", and not
    the bare `playing` event. Why: a still under a LIVE badge was taken for live, and `playing` fired before any frame
    existed.
19. **Double-buffer refreshing snapshots.** Load the new still out of sight, swap it in when fully loaded, keep the
    last good frame on failure. Why: Android's Image clears the old picture while loading; a doorbell takes 0.4-2.5 s
    per still, so its tile flashed black every refresh.

### Events, clips and alerts

20. **Get events from HA's media browser, one folder per day.** Browse `media-source://unifiprotect`, find the
    camera's folder, then browse `<folder>:all:range:Y:M:D` for each day. Why: the "Last 7 Days" (`recent`) listing
    is capped at a few hundred events counting from the oldest, so the newest days never came back.
21. **Find the camera's folder by `camera_proxy/<entity>` in each child's thumbnail.** Cache it. Why: folder ids are
    Protect ids, not entity ids; the thumbnail path is the only link between them.
22. **Read time and kind from the title.** `"11/28/26 22:07:06 21s Object Detection - Person"`: start in HA's local
    time, length, what. Why: the listing has no other time or kind field.
23. **Send the Bearer header for event stills.** Why: `/api/unifiprotect/thumbnail/…` comes back unsigned from the
    listing, unlike clips, so a plain image view can't load it.
24. **Download Protect clips to a cache file, then play the file.** Why: Protect clip URLs ignore byte ranges (always
    200 + the whole file), which Apple players need to stream; the clip failed and the screen fell back to live.
25. **Clips start 3-5 s before the event, at a keyframe.** Compute the lead as clip length − event length and subtract
    it when showing a running clock over playback. Why: the clock read the event's start at second 0 and was off by
    the lead (checked on 3 clips).
26. **An alert opens the visit behind it, and clips never end on black.** Why: a package alert opened live video of
    an empty porch, and clips ended on a black frame (`references/events-and-clips.md`).
27. **Alert on Protect's smart detections, one automation (or cooldown) per camera.** Why: plain motion fired ~340
    times a week, all reading "Movement", and one shared cooldown let a driveway alert swallow the named-person alert
    at the door seconds later.

### Camera settings and health

28. **Ask the owner before changing any Protect camera setting** (overlays, RTSP, night vision, keyframe interval,
    smart detections). Most are exposed as HA switches and selects. Why: they change every recording and every other
    viewer, not just your app. Draw your own clock in the app instead of turning on the date overlay.
29. **Never print, log or publish stream URLs or credentials,** and never put them in entity attributes. Why: a Protect
    RTSP URL lets anyone watch the camera; every HA user and the recorder can read attributes; a leaked URL had to be
    rotated, which knocked HA's camera entity offline (`references/setup-and-health.md`).
30. **Prove a smart detection fires before building on it.** Trigger it for real and watch for the HA event. Why: a
    package-detection switch was exposed and on for a doorbell with no package camera; pill, automation and card were
    built, and a real package only ever produced "person".
31. **Judge a Wi-Fi camera by dBm, link rate and retries in UniFi, not Protect's quality label.** Why: a doorbell
    rated "Excellent" sat at -75 dBm on a 6.5 Mbps link, which caused frozen snapshots, refused RTSP and late frames.

### Talk-back and packages

32. **Talk-back and package detection have their own reference.** Why: both depend on a side service (go2rtc relay,
    vision model) with gotchas of their own; see `references/talkback-and-packages.md`.
33. **On iOS, resume the live player after talking.** Release the mic, call `play()` at once and again ~1.5 s later.
    Why: iOS paused the video each time the mic opened, and the doorbell's sound never came back.

## Workflow: a new camera screen

1. List the cameras and their Protect channels in `config.yaml`. Protect entities come in pairs
   (`camera.<name>_high_resolution_channel`, `_medium_resolution_channel`); use high for full screen, medium for grids.
   A camera with no stream needs RTSP turned on in Protect first (`references/setup-and-health.md`).
2. Live: Mac/phone WebRTC via HA; Apple TV via the relay (`references/live-video.md` has the relay config and the
   stream naming). Fall back to HA's `camera/stream` for any camera the relay doesn't carry.
3. Build the live view as layers: player (always shown) → still (fades out on the first decoded frame) → LIVE or NOT
   LIVE · LOADING chip → error text after 30 s.
4. Events: load the camera's day folders (today and the last N days) in parallel, parse titles, de-duplicate by
   `media_content_id`, sort oldest first. Refresh every minute while the screen is open.
5. Playback: event clip via `media_source/resolve_media`, or any minute of recording via the signed
   `/api/unifiprotect/video/…` path; download, then play; show PLAYBACK with a clock corrected by the lead.
6. Time the start-up (rule 4) and test live video on the real device, not only the simulator (rule 11).

## Related skills

- Apple TV app structure, focus and PiP navigation: see the `appletv-app` skill.
- HA packages, template sensors and helpers for what the apps read: see the `ha-backend` skill.
- The face, package and relay services on the home server: see the `server-services` skill.
