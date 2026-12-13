# Architecture: HA calls, the service answers

## The loop

```
UniFi Protect ──person / ring / motion──▶ HA automation
                                            │ rest_command (X-Token header), response_variable
                                            ▼
                                   service on the server  ── keeps camera RTSP open, runs models
                                            │ JSON answer
                                            ▼
                                  HA fires an event (e.g. face_result)
                                            │
                          trigger-based template sensors (visitor, last recognized)
                                            │
                     automations decide: alert, doorbell screen text, unlock, announcement
                                            │
                                 apps read the sensors and show them
```

- The service is a plain HTTP server (Python `ThreadingHTTPServer` is enough). It holds a shared token, not an HA
  token. HA's `rest_command` sends it as `X-Token`.
- HA fires the event itself after the call returns, so the event carries the trigger (`motion`, `person`, `ring`).
  That let the visitor sensor ignore motion-started checks that saw no face: passing cars no longer reset it to
  "No face".
- Trigger-based template sensors turn events into state: one sensor per camera, plus a "last recognized" sensor that
  only named results update, so a later "No clear face" doesn't wipe who was just seen.
- The apps show labels and colors from those sensors' attributes (first names, "Someone new", `show_until`). The
  10-minute display window is HA's attribute, not an app timer, so every front end agrees.

## Endpoints worth having

| Endpoint | Auth | Returns |
| --- | --- | --- |
| `GET /health` | none | feeds (live, fps, lag, reconnects), how many faces loaded. Cheap, safe to poll |
| `POST /check?camera=` | token | who was seen: names, confidence, frames, faces, ms |
| `POST /packages?camera=&look=&ai=` | token | present, count, boxes, the vision model's answer |
| `POST /packages/empty?camera=` | token | retakes the empty-porch picture |
| `POST /ingest?camera=&stamp=` | token | trains from a posted clip |
| `POST /reload` | token | reloads known faces |
| `GET /review`, `GET /faces` | token, then cookie | labeling and audit pages |
| `GET /truenas`, `GET /truenas/history?ranges=` | token | raw server health, graph bins |
| `GET /<thing>/latest.jpg` | token | the last frame judged, boxes drawn |

Keep `/health` free of people's names. The original version listed every known person to anyone on the LAN.

Pages take `?token=` once and set an `HttpOnly; SameSite=Lax` cookie, so later links work without the token in the
address bar (and out of browser history).

## Return every outcome as a distinct state

A face check answers one of: names, `Unknown` (2+ clear faces it can't place), `No clear face`, `No face`,
`No video`. Each means something different for an alert: "No video" sends you to the camera's Wi-Fi, "Unknown" is a
stranger, "No clear face" should not be announced as a stranger.

## Networking when HA is a VM on the same server

- On TrueNAS the HA VM's NIC is usually **macvtap** on the server's port. Macvtap guests can't reach their own host.
  So HA can't call a service published on the host's address, and can't read the TrueNAS API.
- Fix that worked: give the service container **its own LAN address** on a macvlan network on the server's second
  port, with a fixed MAC (`mac_address:` in compose) reserved in the router. HA then talks to it like any other LAN
  device.
- Docker allows only **one macvlan network per subnet**. If another app (Homebridge, for example) already made one,
  join it as an `external` network. Removing that app removes the network and takes the service offline; note that
  in a compose comment.
- To reach the server's own API from the container, join another app's bridge network (`external: true`) and call
  the bridge's gateway address. The container then relays health to HA (see `server-health.md`).
- A second container that must share the same address (the go2rtc relay) uses `network_mode: "service:<first>"`
  and `depends_on`.

## What runs where

| Piece | Where | Why |
| --- | --- | --- |
| Face model, package model, CLIP | service container | needs CPU and an always-open stream; HA's VM is small |
| Thresholds for matching | service | they belong to the model |
| Alert rules, who gets told, unlock conditions | HA automations | the house's rules, editable without a rebuild |
| Health thresholds and status text | HA script | the apps color by them |
| Relay address for the apps | HA template sensor attributes | the apps read config from HA, not hard-coded |
| Relay login for the apps | git-ignored app secrets file or a token-protected endpoint | attributes are readable by every HA user and stored by the recorder |
