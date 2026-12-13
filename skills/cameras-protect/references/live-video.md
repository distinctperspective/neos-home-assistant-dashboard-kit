# Live video

## The paths and how far behind they ran

| Path | Where | Behind live | Notes |
|---|---|---|---|
| HA `camera/stream` (HLS) | anywhere | ~10 s, up to 30 s seen | Long segments; players start ~3 segments back. Fallback only. |
| HA WebRTC (`camera/webrtc/offer`, HA's built-in go2rtc) | Mac, phone | < 1 s | Needs a web view (or native WebRTC) as the viewer. |
| go2rtc relay HLS (`/api/stream.m3u8?src=<name>`) | Apple TV | ~2 s | ~0.5 s segments. Runs on a home server. |
| Protect snapshot (`/api/camera_proxy/<entity>`) | anywhere | near real time | A still, refreshed. Cover for the player while it starts. |

The Apple TV can't use the Mac's WebRTC page: tvOS has no web view. That is why it needs the relay.

## Slow start-up: measure first

Most "the camera is slow" reports were one step on one surface, not the network.

1. Time a cold camera (nobody watching it) and a warm one, to the first segment or the first frame.
2. On each surface log three moments: connection done (ICE connected / item `readyToPlay`), the first decoded frame,
   and frames per second for the first 12 s. Web views: `requestVideoFrameCallback` gives real decoded frames.
3. Fix only the step and the surface that are slow. Why: "one frame a second on all surfaces" turned out healthy on
   the phone and tablet (first frame in 0.4-3.4 s); only one surface was slow, and only after the screen woke.

What the numbers meant:

| Symptom | Cause | Fix |
|---|---|---|
| Only a cold camera is slow (~11 s on Wi-Fi) | HA waits for a full Protect segment (~10 s) before the first HLS piece | Turn on **Preload stream** for that camera in HA (entity settings). Cold open went to 0.02 s. |
| Slow again at random times with preload on | Repeated RTSPS `i/o timeout` reconnects in the HA log drop the warm stream | Fix the camera's link (`setup-and-health.md`); re-time after any Protect integration reload, which drops every warm stream |
| WebRTC never offered, HLS only | go2rtc didn't attach because Protect loaded first; check each camera's `frontend_stream_type` | Ask, then reload the UniFi Protect integration (10-20 s offline); check again after every HA restart |
| First frame waits up to several seconds on WebRTC | The player must wait for a keyframe | The camera's keyframe interval sets the worst case (5 s by default; 2 s helps). It is a camera setting: ask first |
| One frame a second just after wake | Backlog drawn after the display slept | Reconnect on wake (Mac section below) |

Preload is a per-entity option: it doesn't carry over when the entity is renamed (`setup-and-health.md`).

Pause the small live previews while a full-screen view of the same camera is open, on every surface. Why: the
full-screen player ran on top of still-playing previews and the owner saw stutter and slow loading.

## go2rtc relay

Run go2rtc (1.9.x worked) as a container on a home server. Give it one stream per camera channel, named after the HA
entity so the app can derive the name instead of keeping a second table:

```yaml
# go2rtc.yaml — ${...} come from an env file that is never committed.
api:
  listen: ":1984"
  username: viewer
  password: ${RELAY_PASSWORD}
rtsp:
  listen: ""              # nothing needs the relay's own RTSP; don't open it
streams:
  driveway: ${RTSP_DRIVEWAY_HIGH}
  driveway_medium: ${RTSP_DRIVEWAY_MEDIUM}
  doorbell:               # ONE stream: it is also the talk-back relay (talkback-and-packages.md)
    - ${RTSP_DOORBELL}
    - exec:/config/talk.sh#backchannel=1#audio=pcma/8000
```

- Naming: `<cam>` for the high channel, `<cam>_medium` for the medium one. Derive it from the HA entity:
  `camera.driveway_high_resolution_channel` → `driveway`, `camera.driveway_medium_resolution_channel` →
  `driveway_medium`. Why: one rule in the app, no hand-copied list of streams.
- The doorbell has a single stream that every tile uses. Why: the talk-back backchannel is attached to that stream;
  a second doorbell stream would be a second RTSP pull with no backchannel.
- Get the RTSP addresses from Protect (the integration API or the camera's RTSP settings) and keep them in the env
  file. Why: they carry a per-camera secret; anyone with one can watch the camera.
- Keep a list of cameras the relay carries; anything else falls back to HA's `camera/stream`. Why: a new camera
  added in Protect shouldn't show a blank tile until the relay is updated.
- The relay password reaches the apps from a git-ignored secrets file or a token-protected endpoint. Never in the
  repo, and never in an HA entity attribute: every HA user can read attributes and the recorder stores them. A review
  found a relay sensor carrying the username and password; HA may publish the relay's URL, not its login.

## AVPlayer (tvOS and macOS)

```swift
var opts: [String: Any] = [:]
if url.absoluteString.hasPrefix(relayBase) {
  let auth = Data("\(relayUser):\(relayPassword)".utf8).base64EncodedString()
  opts["AVURLAssetHTTPHeaderFieldsKey"] = ["Authorization": "Basic \(auth)"]   // playlist AND every segment
}
let item = AVPlayerItem(asset: AVURLAsset(url: url, options: opts))
item.preferredForwardBufferDuration = 1
item.automaticallyPreservesTimeOffsetFromLive = true
item.configuredTimeOffsetFromLive = CMTime(seconds: 1.5, preferredTimescale: 600)
// Do NOT set player.automaticallyWaitsToMinimizeStalling = false: it jumped to the live edge, ran dry, froze on one frame.
player.volume = 0   // NOT isMuted = true: a muted start skipped audio setup, and sound came ~10 s after unmute

watches = [
  item.observe(\.status) { it, _ in if it.status == .failed { DispatchQueue.main.async { retry() } } },
  player.observe(\.timeControlStatus, options: [.initial, .new]) { p, _ in
    // A stall at the live edge pauses the player; start it again.
    if p.timeControlStatus == .paused, p.currentItem?.status == .readyToPlay { DispatchQueue.main.async { p.play() } }
    let on = p.timeControlStatus == .playing
    DispatchQueue.main.async { playing = on }   // LIVE only from this
  },
]
player.replaceCurrentItem(with: item)
player.play()
```

Retry:

```swift
func retry() {
  url = nil            // same URL comes back; without this the failed player is never replaced
  playing = false
  gaveUp = Date().timeIntervalSince(openedAt) > 30
  attempt += 1         // the load task waits 1.5 s, then asks HA / the relay again
}
```

## Layering the view

Bottom to top:

1. Player layer, always fully shown (tvOS won't play a hidden one; on the Mac an invisible web view throttles).
2. The camera's still (`/api/camera_proxy/<entity>`), opacity 1 until the first decoded frame, then fade out over
   ~0.4 s. Not on the `playing` event alone: it fired before any frame existed. Web view: the first
   `requestVideoFrameCallback`; AVPlayer: `.playing` and the layer's `isReadyForDisplay`.
3. Indicator: red LIVE (with a breathing dot) once a frame is shown; otherwise a grey NOT LIVE · LOADING chip with a
   spinner. Show it when `playing || !gaveUp`. Why: a slow camera played after 30 s and the badge stayed hidden.
4. "Can't play this camera" only when `gaveUp && !playing`.

## Sound

- Start the player with its audio track live and the volume at 0; the speaker button changes only the volume. Why: a
  player started muted skipped setting up audio, so sound began at the next 10 s HLS segment, ~10 s after the tap.
- iOS ignores `HTMLMediaElement.volume`. A volume slider in a web view needs a WebAudio gain node. Why: the slider on
  the live view did nothing on iPhone.
- Talk-back changes the audio session; see `talkback-and-packages.md` for resuming playback after the mic.

## Refreshing stills

Load each new snapshot out of sight and swap it in only once it has fully loaded. Keep the last good frame on screen,
including when a load fails. Why: Android's Image clears the old picture while the new URL loads; a doorbell takes
0.4-2.5 s to return a ~300 KB full-size still even for a thumbnail, so its tile flashed black every refresh. The faster
cameras hid the problem.

On small grid tiles use a small version of the same indicator (a dot / spinner). Why: without it, viewers couldn't tell
a loading tile's still from live video.

## Mac: WebRTC, with HLS fallback

- The web view makes the offer, HA answers over the WebSocket (`camera/webrtc/get_client_config`, then subscribe to
  `camera/webrtc/offer`; ICE candidates both ways via `camera/webrtc/candidate`). The same page can serve the phone.
- Fail over to HLS when there is no WebRTC for the camera, ICE fails, or no picture in 10 s.
- With HA HLS as the fallback, show a snapshot refreshed every second until the video is within ~8 s of live
  (`currentItem.currentDate()` vs now), and run a watchdog: if `currentTime` hasn't moved for 3 s, seek to the end of
  the last seekable range minus 1 s and play. Why: the picture could stop moving (a stall, a dropped segment) while
  the item still reported no failure.
- Reconnect (a fresh peer connection) on `screensDidWake`, `sessionDidBecomeActive`, `com.apple.screenIsUnlocked`
  and `com.apple.screensaver.didstop`. Why: after sleep it drew the backlog at ~1 fps for 8-10 s.

## Apple TV picture in picture

On the full-screen camera page, Play/Pause can start `AVPictureInPictureController(playerLayer:)` on the live layer.
Keep the controller's owner alive in a shared object while PiP is active, and skip tearing the player down in
`dismantleUIView` when it is. Why: leaving the page otherwise stopped the corner video. tvOS shows one PiP video at a
time, so it is one camera.

## Testing

Test on the real Apple TV. Why: with the player hidden until it played, the simulator played video while the real TV
showed only stills.
