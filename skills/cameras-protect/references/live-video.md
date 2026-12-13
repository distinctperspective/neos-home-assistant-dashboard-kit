# Live video

## The paths and how far behind they ran

| Path | Where | Behind live | Notes |
|---|---|---|---|
| HA `camera/stream` (HLS) | anywhere | ~10 s, up to 30 s seen | Long segments; players start ~3 segments back. Fallback only. |
| HA WebRTC (`camera/webrtc/offer`, HA's built-in go2rtc) | Mac, phone | < 1 s | Needs a web view (or native WebRTC) as the viewer. |
| go2rtc relay HLS (`/api/stream.m3u8?src=<name>`) | Apple TV | ~2 s | ~0.5 s segments. Runs on a home server. |
| Protect snapshot (`/api/camera_proxy/<entity>`) | anywhere | near real time | A still, refreshed. Cover for the player while it starts. |

The Apple TV can't use the Mac's WebRTC page: tvOS has no web view. That is why it needs the relay.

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
- The relay password reaches the apps from a git-ignored secrets file (or an HA sensor attribute on the home
  network). Never in the repo.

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
player.isMuted = true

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
2. The camera's still (`/api/camera_proxy/<entity>`), opacity 1 until `playing`, then fade out over ~0.4 s.
3. Indicator: red LIVE (with a breathing dot) when `playing`; otherwise a grey NOT LIVE · LOADING chip with a spinner.
   Show it when `playing || !gaveUp`. Why: a slow camera played after 30 s and the badge stayed hidden.
4. "Can't play this camera" only when `gaveUp && !playing`.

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
