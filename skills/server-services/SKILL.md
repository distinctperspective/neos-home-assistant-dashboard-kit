---
name: server-services
description: This skill should be used when building, deploying or debugging companion services on a home server (TrueNAS SCALE custom apps, Docker compose) that back a Home Assistant setup, such as local face recognition at the door or driveway, package detection with a vision model, a go2rtc relay for doorbell talk-back and low-latency HLS, server health (CPU, memory, temperatures, pools, VM graphs) published to HA, or HA itself running as a VM on the server. Use it when the user says "redeploy the faces app", "train faces", "who's at the door is wrong", "false package alert", "doorbell talk doesn't work", "TrueNAS sensor is offline", or "the HA VM can't reach the NAS". Use it too when the user says "set up face recognition", "face unlock", "unlock the door by face" or "can a photo fool it".
---

# Server services behind Home Assistant

Companion services do heavy work HA can't do itself: run a face model on a live camera stream, ask a vision model
about a porch, relay audio to a doorbell, read the server's own health. They run on the home server next to the HA VM.
HA calls them, reads their answers and decides what happens.

Read the reference that matches the task before changing anything:

| Task | Read |
| --- | --- |
| How a service and HA talk, networking when HA is a VM on the same box | `references/architecture.md` |
| Build, deploy, redeploy, secrets, backups, limits, logs on TrueNAS | `references/deploy-truenas.md` |
| Setting up door face recognition and face unlock, step by step, with the photo warning | `references/face-unlock-setup.md` |
| Face matching, thresholds, training, review pages, alerts, auto-unlock | `references/faces.md` |
| Package detection, vision-model confirmation, snapshot classifiers | `references/vision-checks.md` |
| go2rtc relay: doorbell talk-back, relay streams | `references/talk-relay.md` |
| Server CPU/memory/temperature/pool/VM health and graphs in HA | `references/server-health.md` |

Camera event playback and the HLS player in the apps are covered by the `cameras-protect` skill. This skill stops at
the relay's address.

## Rules

1. **Ask the owner before changing server apps, VMs, pools or datasets.** The same box runs the HA VM, the photo
   library and the storage pool. One wrong redeploy or VM edit takes the whole house offline, and a pool without
   redundancy has no second chance. Reading logs and health is fine without asking.
2. **Back up a file on the server before replacing it** (`cp faces.py faces.py.bak-YYYYMMDD`), and tar the data folder
   before bulk edits to known faces. A face set pruned by mistake can't be rebuilt from memory; the backup let a
   picture-less face set be recovered later.
3. **HA decides, the service answers.** HA calls the service (`rest_command` with a response), fires an event with the
   result and turns it into sensors; automations decide alerts, unlocks and announcements. The service holds no HA
   token and never sends a notification. Rules that lived in a service couldn't be seen or changed from HA and drifted
   from what the apps showed.
4. **Return raw facts, decide status in HA.** The health relay returns numbers; an HA-side script turns them into
   Healthy / Warning / Problem / Offline with thresholds it publishes as attributes. Every front end then colors the
   same bar the same way.
5. **Secrets live in one `secrets.env` on the server, chmod 600, never in git, never printed, never in an HA entity
   attribute.** The compose file reads it with `env_file`; HA keeps its copy of a shared token in `secrets.yaml`. A
   token pasted into a log or a doc has to be rotated on both sides, and a review found the talk relay's login in a
   sensor's attributes, where every HA user and the recorder could read it.
6. **Redeploy the app after editing `secrets.env`.** A container restart keeps the old environment, so a new key
   looked "not working" until the app was redeployed.
7. **A face alone never unlocks a door.** Auto-unlock needs a strong match in 2+ frames, a per-person switch that is
   off by default, and that person's phone placing them home; it relocks after 2 minutes. A printed photo passes the
   face check; the phone check is what makes it safe. Never weaken this without the owner saying so. Greet a person by
   name on the doorbell only when the same unlock conditions pass: a greeting with no unlock read as "broken".
8. **Check the service's logs before explaining a failure.** Each check logs one JSON line (`check {...}`,
   `packages {...}` with the `ai` field). A wrong name, a "No video" or a false package each had a different cause,
   and the guesses were wrong.
9. **Send the cloud as little as possible.** Faces are matched on the server. The vision model sees only the masked
   porch floor, and only after a delivery visit. Each look costs money (about 2 cents) and the porch picture is the
   only thing that leaves the house.
10. **Keep CPU uncapped for model containers; cap memory.** A `cpus` quota made the face model about 6x slower: it
    bursts many threads, burns the quota in milliseconds and sits throttled for the rest of each period.

## Workflow: changing a service

1. Read the service's README and the comments around the code you'll touch. Dates in comments say why a number is
   what it is; don't move a threshold without knowing the failure behind it.
2. Pull the evidence: `sudo docker logs -t <container> | grep " check "` (or `packages`), the HA sensor history, and
   the saved debug frame (`/packages/latest.jpg`, `/car/latest.jpg`).
3. Change the code in the repo copy first. Keep the repo copy and the server copy identical.
4. Ask the owner, then run `scripts/redeploy.sh` (backs up, copies, builds, redeploys).
5. Probe `GET /health` (no token) and one real call with the token. Watch the next live event in the logs.
6. If HA-side YAML changed, follow the house's HA change rules (back up, config check, matching reload).

## Workflow: adding a new check to an existing service

1. Add a `POST /<thing>` endpoint that returns JSON with `ok`, the answer, the numbers behind it, and `at`. Save the
   frame it judged, with boxes drawn, to `/data/<thing>/latest.jpg` so a wrong answer can be looked at.
2. Add a `rest_command` in an HA package with the token header from `secrets.yaml` and a timeout longer than the
   service's own worst case.
3. Have an HA automation call it with `response_variable`, then fire an event or set a trigger-based template sensor.
   Put the decision (alert, pill, unlock) in that automation and write why in its `description`.
4. Make the endpoint wait for live work: training or batch jobs yield while a live check runs (a training run once
   starved a real walk-up of the model).

## Scripts

- `scripts/redeploy.sh <ssh-host> <dataset-path> <app> <image-tag> <files...>`: backs up, copies, builds the image
  on the server and redeploys the TrueNAS app. Run only after the owner has said yes.
- `scripts/train_faces.py`: run on the HA box. Pulls person events from UniFi Protect, exports the first 10 s of each
  clip and posts it to the face service's `/ingest`. Prints counts only, never credentials.
- `scripts/server_health.py`: HA `command_line` sensor script. Reads the service's `/truenas` relay and decides the
  health state and issue list.

Fill in the addresses, camera names and secret names from `config.local.yaml` (see `templates/config.example.yaml`).
