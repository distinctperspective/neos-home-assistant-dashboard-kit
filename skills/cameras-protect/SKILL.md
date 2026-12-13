---
name: cameras-protect
description: This skill should be used when building or fixing UniFi Protect camera views in a custom Home Assistant front end (phone, Mac, Apple TV): live video that lags or freezes, a go2rtc relay for low-latency HLS, AVPlayer live settings, LIVE / NOT LIVE indicators, an event timeline or scrubber from Protect events, playing event clips or continuous recording, doorbell talk-back, or porch package detection. Trigger words include "camera is 10 seconds behind", "stuck on one frame", "can't play this camera", "event clips won't play", "camera timeline", "doorbell talk", "package on the porch".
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
| Live view lags, freezes, never starts, or shows a still that looks live | `references/live-video.md` |
| Setting up a go2rtc relay for HLS, stream names, Basic auth | `references/live-video.md` |
| Event timeline, stills, clips, continuous recording, running clock over a clip | `references/events-and-clips.md` |
| Doorbell talk-back, porch package alerts | `references/talkback-and-packages.md` |

## Rules

### Live video

1. **Pick the live path by platform.** Mac (and phone): WebRTC through HA's built-in go2rtc
   (`camera/webrtc/offer`), well under a second behind. Apple TV: HLS from a go2rtc relay, about 2 s behind. Why:
   tvOS has no web view, so no browser WebRTC; HA's own `camera/stream` HLS ran about 10 s behind (up to 30 s seen),
   which misses whoever just rang.
2. **Relay HLS beats HA HLS.** A go2rtc relay on a home server serves HLS in ~0.5 s segments; HA's stream uses long
   segments. Why: measured ~2 s vs ~10 s behind on the same cameras.
3. **Send the relay's Basic auth on the asset, not the URL.** Set `AVURLAssetHTTPHeaderFieldsKey` with
   `Authorization: Basic …`. Why: the relay asks for auth on the playlist and on every segment, and the asset's
   headers go out with all of them.
4. **Use these AVPlayerItem settings:** `configuredTimeOffsetFromLive = 1.5 s`, `preferredForwardBufferDuration = 1`,
   `automaticallyPreservesTimeOffsetFromLive = true`. Why: HLS players start about 3 segments back by default.
5. **Never set `automaticallyWaitsToMinimizeStalling = false`.** Why: the player jumped to the live edge, ran out of
   video and froze on one frame.
6. **Re-play when paused while `readyToPlay`.** Observe `timeControlStatus`; if it is `.paused` and the item is
   `.readyToPlay`, call `play()`. Why: a stall at the live edge pauses the player and it never resumes on its own.
7. **On tvOS, never hide the player layer.** Keep it fully shown underneath, overlay the camera's still, and fade the
   still out once the player is playing. Why: the Apple TV doesn't play a hidden player; the simulator does, so it
   passed there and showed only stills on the real TV.
8. **On the Mac, never make the WebRTC web view see-through.** Keep it opaque underneath and cover it with the still.
   Why: at opacity 0 WebKit throttles its drawing; once shown it decoded 60-90 fps but drew 1-3 fps for seconds.
9. **Reconnect WebRTC on screen wake or unlock.** Why: while the display slept the video kept arriving but wasn't
   drawn; on wake it worked through the backlog at about one frame a second for 8-10 s.
10. **On retry, set the URL to nil first, then load again.** Why: HA and the relay hand back the same URL, so a player
    that failed once (stream not ready) is never replaced and the view stays on the still.
11. **Retry quietly every ~1.5 s; show "Can't play this camera" only after 30 s.** Why: streams take a few seconds
    to start, and an early error message flashed on cameras that then played fine.
12. **A "gave up" flag must not hide the LIVE badge once video finally plays.** Show LIVE when playing, whatever
    happened before. Why: one camera took over 30 s, then played with no badge.
13. **Show a clear NOT LIVE · LOADING indicator until the player is actually playing.** Drive LIVE from
    `timeControlStatus == .playing`, not from "a URL was loaded". Why: a still under a LIVE badge was taken for live.

### Events and clips

14. **Get events from HA's media browser, one folder per day.** Browse `media-source://unifiprotect`, find the
    camera's folder, then browse `<folder>:all:range:Y:M:D` for each day. Why: the "Last 7 Days" (`recent`) listing
    is capped at a few hundred events counting from the oldest, so the newest days never came back.
15. **Find the camera's folder by `camera_proxy/<entity>` in each child's thumbnail.** Cache it. Why: folder ids are
    Protect ids, not entity ids; the thumbnail path is the only link between them.
16. **Read time and kind from the title.** `"11/28/26 22:07:06 21s Object Detection - Person"`: start in HA's local
    time, length, what. Why: the listing has no other time or kind field.
17. **Send the Bearer header for event stills.** Why: `/api/unifiprotect/thumbnail/…` comes back unsigned from the
    listing, unlike clips, so a plain image view can't load it.
18. **Download Protect clips to a cache file, then play the file.** Why: Protect clip URLs ignore byte ranges (always
    200 + the whole file), which Apple players need to stream; the clip failed and the screen fell back to live.
19. **Clips start 3-5 s before the event, at a keyframe.** Compute the lead as clip length − event length and subtract
    it when showing a running clock over playback. Why: the clock read the event's start at second 0 and was off by
    the lead (checked on 3 clips).

### Camera settings and other features

20. **Ask the owner before touching on-screen overlays.** The date, name, logo and nerd-mode overlays are Protect
    camera settings exposed as HA switches (`switch.<camera>_overlay_show_date`, `_name`, `_logo`, `_nerd_mode`).
    Why: changing them changes every recording and every other viewer, not just your app. Draw your own clock in the
    app instead.
21. **Talk-back and package detection have their own reference.** Why: both depend on a side service (go2rtc relay,
    vision model) with gotchas of their own; see `references/talkback-and-packages.md`.

## Workflow: a new camera screen

1. List the cameras and their Protect channels in `config.yaml`. Protect entities come in pairs
   (`camera.<name>_high_resolution_channel`, `_medium_resolution_channel`); use high for full screen, medium for grids.
2. Live: Mac/phone WebRTC via HA; Apple TV via the relay (`references/live-video.md` has the relay config and the
   stream naming). Fall back to HA's `camera/stream` for any camera the relay doesn't carry.
3. Build the live view as layers: player (always shown) → still (fades out on play) → LIVE or NOT LIVE · LOADING
   chip → error text after 30 s.
4. Events: load the camera's day folders (today and the last N days) in parallel, parse titles, de-duplicate by
   `media_content_id`, sort oldest first. Refresh every minute while the screen is open.
5. Playback: event clip via `media_source/resolve_media`, or any minute of recording via the signed
   `/api/unifiprotect/video/…` path; download, then play; show PLAYBACK with a clock corrected by the lead.
6. Test live video on the real device, not only the simulator (rule 7).

## Related skills

- Apple TV app structure, focus and PiP navigation: see the `appletv-app` skill.
- HA packages, template sensors and helpers for what the apps read: see the `ha-backend` skill.
