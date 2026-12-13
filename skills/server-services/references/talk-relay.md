# go2rtc relay: doorbell talk-back and relay streams

go2rtc (`alexxit/go2rtc:1.9.10`) runs as a second container in the same app, sharing the face service's network
(`network_mode: "service:faces"`), so it answers on the same LAN address: `:1984` API and WebRTC signaling, `:8555`
WebRTC media. No patch to Protect, HA's UniFi Protect integration or uiprotect.

## Talk-back flow

1. The app's Talk button opens a hidden web view that sends the phone's mic over WebRTC to
   `POST http://<relay>:1984/api/webrtc?src=front_doorbell` with basic auth.
2. go2rtc gets the doorbell's video and audio from its RTSP URL, and hands the incoming mic audio to an `exec`
   backchannel script on stdin.
3. The script asks UniFi's official Protect integration API for a talkback session, which answers with an RTP
   address and codec (Opus, 24 kHz), and streams to it with ffmpeg.

## Config

```yaml
# ${...} come from secrets.env, never from git.
api:
  listen: ":1984"
  username: viewer
  password: ${TALK_PASSWORD}
  origin: "*"
rtsp:
  listen: ""            # not needed; keep the port closed
webrtc:
  listen: ":8555"
  candidates:
    - <relay LAN address>:8555
streams:
  front_doorbell:
    - ${DOORBELL_RTSP}
    - exec:/config/talk.sh#backchannel=1#audio=pcma/8000
log:
  level: info
```

```sh
#!/bin/sh
# Mic arrives on stdin as PCMA (G.711 a-law, 8 kHz). Ask Protect for a talkback session, then stream Opus RTP to it.
echo "$(date +%T) talk start" >> /config/talk.log
J=$(curl -sk --max-time 5 -X POST -H "X-API-KEY: $PROTECT_KEY" -H "Content-Type: application/json" -d '{}' \
  "https://$PROTECT_HOST/proxy/protect/integration/v1/cameras/$DOORBELL_ID/talkback-session")
URL=$(echo "$J" | python3 -c 'import sys,json; print(json.load(sys.stdin)["url"])') || exit 1
exec ffmpeg -hide_banner -loglevel warning -fflags nobuffer -flags low_delay \
  -f alaw -ar 8000 -ac 1 -i - \
  -af "highpass=f=120,volume=1.6" -c:a libopus -ar 24000 -ac 1 -b:a 32k -application voip -frame_duration 20 \
  -f rtp "$URL" 2>> /config/talk.log
```

## Gotchas

- **go2rtc's exec backchannel takes PCM codecs only and doesn't transcode.** The phone must send one its WebRTC
  stack produces itself: PCMA (`#audio=pcma/8000`). `g722` was rejected ("pcm: unsupported audio format"); Opus
  isn't accepted on that pipe.
- **The phone's audio transceiver must be `sendrecv`.** A send-only peer is taken as a new *source* for the stream,
  and the backchannel never starts.
- List the relay's LAN address (with `:8555`) in `webrtc.candidates`, as the working config does. The relay shares
  a macvlan address with the face container, and that is the address the phone must reach.
- After changing `secrets.env`, redeploy the app (`midclt call -job app.redeploy <app>`); a restart keeps the old
  environment.
- The talkback API is Protect's official integration API with an API key (header `X-API-KEY`), the same key HA's
  integration uses. Verified on Protect 7.3.
- The working script cuts below 120 Hz and boosts volume 1.6x before encoding; keep `-application voip` and 20 ms
  frames for low delay.
- `talk.log` records each session start; check it before blaming the phone.

## Publishing the relay to the apps

The apps don't hard-code the relay's address. HA publishes it in a template sensor (`sensor.doorbell_talk`) with
attributes `camera` and `url`. The login does **not** go in attributes: every HA user can read them and the recorder
stores them (a review found `username` and `password` there). Ship it to the apps from a git-ignored secrets file or a
token-protected endpoint, and exclude any sensor that once carried it from the recorder. Home network only until
there's a safe way in from outside.

## Testing without a phone

Headless Chrome with a fake mic (`--use-fake-device-for-media-stream`) on a localhost page that serves the app's talk
page and posts the offer. Record the doorbell's RTSP audio meanwhile: its level went from about -64 dB to -30 dB while
"talking". Still check echo on a real phone (speaker into mic).

## Low-latency relay streams

The same go2rtc can re-serve the other cameras' RTSP for players that need low latency (HA's HLS ran about 10 s behind
live; go2rtc's HLS in half-second pieces ran about 2 s behind). Add a High and a Medium stream per camera, with RTSP
URLs from Protect's integration API kept in `secrets.env`:

```yaml
streams:
  driveway: ${RELAY_DRIVEWAY_HIGH}            # full screen
  driveway_medium: ${RELAY_DRIVEWAY_MEDIUM}   # grids
```

Player settings, segment handling and event playback are in the `cameras-protect` skill.
