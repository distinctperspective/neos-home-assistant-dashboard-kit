# Doorbell talk-back and porch package detection

## Talk-back to a Protect doorbell

Two-way audio without patching Protect, HA's unifiprotect integration or its library: a go2rtc relay carries the
doorbell's stream and takes the app's mic as a backchannel, and a small script hands that audio to Protect's official
talkback API (worked on Protect 7.3).

```
app (web view, WebRTC sendrecv) ──mic PCMA 8 kHz──▶ go2rtc  POST /api/webrtc?src=doorbell  (Basic auth)
                                                     │ exec backchannel, stdin
                                                     ▼
                                                  talk.sh ── POST /proxy/protect/integration/v1/cameras/<id>/talkback-session
                                                     │       (Protect API key)  → {"url": "rtp://<doorbell>:7004", Opus 24 kHz}
                                                     ▼
                                                  ffmpeg: a-law 8 kHz in → Opus 24 kHz RTP out → doorbell speaker
```

Stream entry in go2rtc (the doorbell's only stream; see `live-video.md`):

```yaml
doorbell:
  - ${RTSP_DOORBELL}
  - exec:/config/talk.sh#backchannel=1#audio=pcma/8000
```

`talk.sh` shape (secrets from the env file, never in the repo):

```sh
J=$(curl -sk --max-time 5 -X POST -H "X-API-KEY: $PROTECT_KEY" -H "Content-Type: application/json" -d '{}' \
  "https://$PROTECT_HOST/proxy/protect/integration/v1/cameras/$DOORBELL_ID/talkback-session")
URL=$(echo "$J" | python3 -c 'import sys,json; print(json.load(sys.stdin)["url"])') || exit 1
exec ffmpeg -hide_banner -loglevel warning -fflags nobuffer -flags low_delay \
  -f alaw -ar 8000 -ac 1 -i - \
  -af "highpass=f=120,volume=1.6" -c:a libopus -ar 24000 -ac 1 -b:a 32k -application voip -frame_duration 20 \
  -f rtp "$URL"
```

Gotchas:

- **Send PCMA 8 kHz from the app (`#audio=pcma/8000`).** Why: go2rtc's exec backchannel takes only PCM codecs and
  doesn't transcode; G.722 was rejected ("pcm: unsupported audio format").
- **The app's WebRTC audio transceiver must be `sendrecv`, not `sendonly`.** Why: a send-only peer is taken as a new
  source for the stream and the backchannel never starts.
- **Use the Protect API key HA's integration already uses.** Why: no second credential to create or rotate.
- **Redeploy the container after changing its env file.** Why: a plain restart kept the old environment.
- **HA can publish the relay's URL to the apps; the login comes from a git-ignored secrets file or a
  token-protected endpoint.** Why: the apps get the address from HA, not a constant compiled into each one, but every
  HA user and the recorder can read attributes, and a review found the relay sensor carrying its username and
  password.
- **Mic permission changes the native build.** On Expo, adding the microphone permission produced a new runtime, so
  every installed app needed a new build before it could take OTA updates again. Plan the rollout.
- **Keep the relay on the home network.** Why: it is guarded only by Basic auth and can open the doorbell's speaker;
  reach it from away through a VPN, not an open port.
- **Test without a phone:** headless Chrome with `--use-fake-device-for-media-stream` on a localhost page that posts
  the offer, while recording the doorbell's RTSP audio; the doorbell's mic level rose from about -64 dB to -30 dB while
  "talking". Echo (phone speaker back into the mic) on a real call is still unverified.

## Talk in the app

- **Hold to talk, keep the session.** The first press opens the WebRTC talk session; holding unmutes the mic,
  releasing mutes it, leaving the screen closes the session. Why: connecting takes about a second, and connecting on
  every press clipped the start of each sentence. Give the button a fixed minimum width so "Connecting… keep holding"
  doesn't shift the layout.
- **iOS pauses the live video when the mic opens.** On release, stop the mic fully, then `play()` the live player at
  once and again ~1.5 s later, and have the player restart itself whenever it is paused while sound is on. Why: the
  doorbell's audio never came back after talking; the log showed iOS pausing the video at each mic open.
- **On iOS, play the doorbell's audio through the same connection that sends the voice.** A WKWebView that holds the
  mic changes the audio session and can silence playback in another web view. Why: live sound seemed to work only
  while talk was held.
- Volume sliders in a web view need a WebAudio gain node on iOS (`live-video.md`, Sound).

## Porch package detection

A local service checks the porch; a vision model confirms. The expensive call only happens when something likely
changed. The service's detector, masks, reference picture and model calls are in the `server-services` skill
(`references/vision-checks.md`); this section is the camera and HA side.

Before any of it, check what the camera can see:

- **Protect's own package detection may not exist on your doorbell,** even with the HA switch on. Prove it with a real
  package (`setup-and-health.md`, Smart detections).
- **A doorbell without a downward package camera can't see a box set against the wall under it.** Test with the box
  on the mat. Why: the first test box was invisible to both the detector and Protect.

Rules that came from false alerts:

- **Look only at the mat and the free floor next to it.** Black out everything else before any model sees it. Why: a
  plant, a downspout and the porch light at dusk on the walkway caused every false "package delivered" announcement.
- **The local check nominates; the vision model (Google Gemini, Flash) decides.** Send it only the masked area. Why:
  the local detector alone kept announcing packages that weren't there.
- **Use the full Flash model, not Lite, for the decision.** Why: Lite missed a real white bag.
- **Ask the vision model only after a delivery visit or lock use.** HA publishes a "porch visit" sensor (a person seen
  in the driveway or at the door, gone for a minute, lock unchanged since they appeared); a visit or a lock/unlock
  makes the HA automation ask for a look. Routine polls (every 5 min) don't call the model, except within 30 min of a
  visit. Why: each look costs about 2 cents, and the porch rarely changes otherwise.
- **Never require doorbell or porch motion.** Why: the doorbell often logged nothing for a delivery; only the driveway
  camera saw the person.
- **Use the lock as the "door used" signal** if there is no door contact sensor, and check one minute after an unlock
  and again right after the relock. Why: a resident taking the package in is the other way the porch changes, and a
  pickup went unnoticed until the next 5-minute poll.
- **A confirmed package survives one bad reading.** Keep it until the vision model says the mat is empty; reuse a
  "yes" for 3 hours instead of asking again. Why: one local-model miss two checks in a row auto-cleared a confirmed
  package, and the empty-porch reference then absorbed the mailer.
- **The empty-porch reference learns only from a clear check with no package confirmed.** Never re-save it when the
  pill clears on its own. Why: once it holds a package, every later check is blind to it.
- **After a person clears the pill, block re-flagging for about 3 minutes,** and retake the reference only once the
  porch has been empty for about 15 s. Why: a check already running when the pill was cleared re-flagged it one
  second later, and the speakers announced again.
- **Keep HA in charge.** HA decides when to look (the visit sensor and automation) and announces; the service only
  answers "is there a package". Why: the rules live in one place and every front end shows the same pill.
- **Gemini API from Python: send the key as `?key=`.** Why: the `x-goog-api-key` header returned 403 from Python. Route
  through an AI gateway first if you have one, the direct API as a fallback; the free tier allowed only 20 Flash calls
  a day.
- **When a false alert comes in, read the service's logs for that check before changing anything.** Why: the log shows
  what was nominated and what the model said, so the fix goes at the real cause.
