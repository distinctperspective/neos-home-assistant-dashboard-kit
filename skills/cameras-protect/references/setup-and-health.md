# Camera setup and health

Protect camera settings change every recording and every other viewer. Ask the owner before changing any of them;
reading them is fine.

## A camera with no stream

When HA says a Protect camera has no stream (or the app only ever shows its snapshot), have the owner turn on RTSP(S)
for the High channel in that camera's Protect settings, then reload the UniFi Protect integration.

- On that same page, tell them to leave **Public share link** off. Why: turning RTSP on also exposed the share-link
  toggle, and that link lets anyone on the internet watch the camera.
- Make the app say "no live stream" for such a camera instead of quietly showing stills. Why: one camera never had
  live video because the app had silently fallen back to snapshots, and nobody knew RTSP was off.

## Stream URLs and credentials

- Filter credentials out before printing config entries, add-on options or logs. Why: reading the Protect
  integration's settings printed its password, and two stream URLs leaked into logs.
- If an RTSP URL does get printed, rotate it:
  1. Turn RTSP off and on for that channel in Protect (that issues a new URL).
  2. Hand the new URL to its consumers (relay env file, face service) without printing it.
  3. Reload HA's UniFi Protect integration. Why: after rotation the doorbell's high-resolution entity, which supplied
     the alert snapshots, stayed unavailable until a reload.
- Never put usernames, passwords or keys in entity attributes. Every HA user can read them and the recorder stores
  them. Deliver them from a git-ignored secrets file or a token-protected endpoint, and exclude any sensor that ever
  carried one from the recorder. Why: a review found the talk relay's sensor carrying its login.

## Renaming a camera entity

After a rename:

- Re-enable **Preload stream** on the new id. Why: preload is a per-entity registry option; it stayed on the old
  name and the renamed camera no longer opened instantly.
- Update dashboard cards, each app's camera constants, and every id derived from the name (`_medium`, `_stills`,
  relay stream names).

## Wi-Fi cameras

Protect's "Excellent" / "Good" label is not the link. When a Wi-Fi camera has stuck snapshots, refused RTSP or
bursty video, read its client in UniFi:

| Reading | Aim for |
|---|---|
| Signal | -60 dBm or better |
| TX retries | under 10% |
| Link rate | well above the stream's bitrate |

- A doorbell Protect rated "Excellent" was at -75 dBm with a 6.5 Mbps link carrying a 4 Mbps stream. Moving it to
  another access point, then changing channel and width, cut interference from ~34% to ~3%, and the frozen snapshot,
  RTSP refusals and late frames all went away.
- An access point behind a window loses 20-40 dB to low-E glass. The nearest one, 6 ft away, was the wrong one.
- On a crowded 2.4 GHz band use 20 MHz width and channels 1, 6 or 11.
- Network changes are the owner's call; propose, don't apply.

## A frozen snapshot

Symptom: the camera's snapshot returns identical bytes at every size (often an old frame) while live video is fine.
Protect never reports it as an error.

1. Check the camera's Wi-Fi first (above); a weak link caused it once.
2. Restart the Protect application (not the camera), then reload HA's UniFi Protect integration. Why: rebooting the
   doorbell didn't help; restarting Protect did, but only for a while.
3. Add a watchdog: hash each camera's snapshot every so often and flag any camera whose hash hasn't changed in an
   hour.
4. Where it keeps coming back, serve stills from a Generic Camera on the RTSP stream, with preload on.

## Smart detections

A detection switch in HA (package, vehicle, animal…) doesn't prove the camera can do that detection. Before building
a pill, automation or card on one, trigger it for real and watch for the HA event; if it never fires, check whether
the camera model supports it. Why: "package detection" was exposed and on for a single-lens doorbell with no package
camera. Everything was built, and a real package produced only "person" events for 5 minutes. A vision-model check
replaced it (`talkback-and-packages.md`).

## Night vision

If you force a camera's IR / night vision On (for example because Auto stays off under porch lights), add a sunrise
automation that sets it back to Auto, acting only while it is On. Why: a forced On left in place makes daytime video
washed out, and Auto stayed off under the porch lights.

## NVR status

For a Protect NVR show days of footage, recording rate (Mbps), drive health, CPU and temperature. HA exposes some;
read the rest from Protect's API into one sensor. Leave out storage percent. Why: Protect records until the drive is
full and then overwrites the oldest footage, so used space always reads about 99% and says nothing.
