# Setting up face recognition at the door, then face unlock

A step-by-step path from "a doorbell camera" to "the door unlocks for the people who live here". Do it in this order.
Each stage is useful by itself, and each one has to be proven before the next: recognition that names the wrong
person is an annoyance in an alert and a break-in when it drives a lock.

The details behind each step are in `faces.md` (matching, thresholds, training), `architecture.md` (how HA and the
service talk) and the `ha-backend` skill's `locks-and-presence.md` (locks, presence, arrival).

> **Warning: a photo can fool it.** This face matching compares 2D pictures and has no live-face (liveness) check.
> A printed photo, or a phone showing a picture or video of an enrolled person, held up to the camera matches like the
> real person. It is only safe to drive a lock when either:
>
> - the device at the door does its own live-face check. With Ubiquiti that means **UniFi Access Face Unlock** (the
>   Intercom, Reader Pro and G6 Entry door readers), which has anti-spoofing: set it to Secure or Most Secure, the two
>   levels Ubiquiti says protect against photos, videos and masks. **UniFi Protect's face recognition on AI cameras
>   is not that**: it names known and unknown faces for alerts, with no documented live-face check. Access users
>   have reported photos getting through at lower settings, so test your own reader with a printed photo and a phone
>   screen. Access is a separate system with its own door hardware and wasn't set up or tested here; or
> - a second fact a photo can't supply is required every time, as in this guide: the person's own phone has them home.
>
> Even then a photo of someone who is already home passes (see below). Used for alerts only, a fooled match is a wrong
> name in a notification. Used for a lock, it is an open door. Say this to the owner before building the unlock.

(Face detection that keeps a wall tablet awake is a different thing: `expo-phone-tablet` skill, `tablet-kiosk.md`.)

## Decide what unlocks the door before building anything

A face match alone must never unlock a door. The model has no liveness check: a printed photo or a phone screen
passes it, and it has named the wrong relative from a distance. The door unlocks only when **all** of these hold, and
Home Assistant decides:

1. A strong face match at the door camera (table below).
2. That person's own switch is on (`input_boolean.auto_unlock_<person>`). Off by default; only the owner turns it on.
3. That person's phone has them home (GPS presence, not Wi-Fi).
4. The door is locked now.

Then relock after 2 minutes if it's still unlocked, and tell everyone it was unlocked automatically and for whom.

Tell the owner plainly what this does **not** protect against, and let them decide who gets a switch:

- **A photo of someone who is already home.** The phone check passes while that person is inside, so their picture
  at the doorbell meets every condition. Options, none built here: require a recent arrival, limit the hours, or
  leave the switch off for people who are usually home.
- **Lookalikes.** Close relatives have been confused at lower scores.
- **A stolen phone carried to the door** does nothing by itself; it still needs the face.

Never weaken or drop a condition without the owner asking for exactly that. When unlock "didn't work", the cause has
been the phone's arrival not reaching HA, or a sleeping lock, never a rule that was too strict.

## What you need

| Thing | Notes |
| --- | --- |
| A camera at the door with an RTSP stream | A doorbell works; it looks down at people, which matters for training (step 3). Use its highest channel. |
| A machine that is always on and runs containers | CPU is enough: InsightFace `buffalo_l`, detection and recognition only. |
| A lock in HA, local if possible | A cloud lock adds seconds you can't remove (step 7). |
| Phone GPS presence for each person | The safety behind the face. See the `expo-phone-tablet` skill, `location.md`. |
| Person, ring and motion events from the camera in HA | Motion too: some walk-ups are never logged as a person. |

## Step 1: get a stream that stays up

1. Turn on RTSP for the door camera's high channel and put the stream address in the service's secrets file, never in
   the repo.
2. Check the camera's link first if it's on Wi-Fi. Why: at -75 dBm the doorbell refused the high channel; at -64 dBm
   it worked. "No video" answers almost always meant the link.
3. The service opens the stream at start and keeps it open with a short ring buffer. Why: connecting on demand took
   1-5 s and a face is in view for about 2 s.

Done when: `GET /health` shows the feed live with a newest frame under 3 s old, for a full day.

## Step 2: run the service, recognizing nobody yet

Build the service from `faces.md` and `architecture.md` and deploy it (`deploy-truenas.md`, or any Docker host). It
needs: `POST /check?camera=`, `POST /ingest`, `POST /reload`, the `/review` and `/faces` pages, `GET /health`, and one
JSON log line per check. A shared token protects everything except `/health`.

In HA, add the call and nothing else:

```yaml
rest_command:
  faces_check:
    url: "http://<service address>/check?camera={{ camera }}"
    method: post
    headers:
      X-Token: !secret faces_token
    timeout: 25
```

Done when: calling it from Developer Tools while you stand at the door returns `Unknown` or `No clear face` (not
`No video`), and the log line shows frames and faces counted.

## Step 3: teach it faces from the door camera's own recordings

1. Run `scripts/train_faces.py --count`, then the real run, to feed past person events from the camera to `/ingest`.
2. Open `/review`, name the groups of faces it found. Aim for dozens per regular (40-90 worked).
3. Open `/faces?person=` for each person and remove the faces least like the rest.

Rules:

- **Use the camera's own faces, not a photo library.** Why: with library photos only, it named 16 of 55 visits;
  turning on old library photos later got one person named for almost everyone.
- **Cap automatic additions and audit them.** Why: a set that hit the cap had filled with other people and got that
  person named for strangers. Prune the set before touching a threshold.
- Back up the data folder before any bulk edit.

Done when: each person who will get alerts has a clean labeled set, and `/review` no longer shows large unnamed groups
of household members.

## Step 4: "who's at the door", alerts only

One automation per camera, in HA:

- **Triggers:** the camera's person detection, the bell, and plain motion at the door. On a camera that sees the
  street (a driveway), person detection only: cars pass all day.
- **Condition:** the door is locked. Why: once it's unlocked, a face result can't change anything, and the alert was
  left waiting for one.
- **Actions:** call `rest_command.faces_check` with `response_variable`, then fire an event carrying the answer and
  the trigger. A trigger-based template sensor turns that into "who's there" (see `architecture.md`); the alert waits
  up to 20 s for it so it can say a name.
- **Mode single.** One check at a time; triggers during a check are dropped.

Rules that make the alerts trustworthy: the person named doesn't get the alert about themselves unless they asked
for it; "No clear face" is never announced as a stranger; a motion-started check with no face doesn't overwrite who
was last seen.

## Step 5: prove it for a week before it touches the lock

Read the check log daily (`docker logs -t <container> | grep " check "`). For every name it gave, compare with that
person's phone location at that minute.

- A name for someone whose phone was away is a wrong match. Find the frames, prune or relabel, repeat.
- Count checks with no usable face; a high share means the camera angle, light or link, not the thresholds.

Why this test: it needs no extra work from anyone. Over one week here, none of 102 names was for someone whose phone
had them away, and about 80 of 190 driveway checks had no usable face.

Don't go on until a full week has no wrong names at the door camera.

## Step 6: add the unlock

1. Create one helper per person, off: `input_boolean.auto_unlock_<person>`. Show it only to the owner in the apps.
2. In the same automation, after the check, work out `unlock` once:

   ```yaml
   - variables:
       top: "{{ (r.content.people | default([]))[0] if r.status == 200 and r.content.people | default([]) else '' }}"
       who: "{{ states.person | selectattr('name', 'eq', top) | map(attribute='entity_id') | first | default('') }}"
       votes: "{{ (r.content.votes | default({})).get(top, 0) | int(0) }}"
       unlock: >-
         {{ who != '' and votes >= 2
            and (r.content.confidence | float(0)) >= (0.55 if votes >= 5 else 0.60)
            and is_state('input_boolean.auto_unlock_' ~ who.split('.')[1], 'on')
            and is_state(who, 'home')
            and is_state('lock.front_door', 'locked') }}
   - if: "{{ unlock }}"
     then:
       - action: lock.unlock
         target: { entity_id: lock.front_door }
       - action: script.turn_on            # started, not waited on
         target: { entity_id: script.auto_relock }
       # then the push: "Front door auto-unlocked for <first name>"
   ```

3. `script.auto_relock` (mode restart): wait up to 2 minutes for the lock to report locked; if it's still unlocked,
   lock it.
4. Use the same `unlock` value for anything that greets the person (a doorbell screen message, a spoken welcome).
   Why: an evening arrival was greeted by name and not let in, and the person assumed the lock was broken.

| Agreeing frames | Minimum score |
| --- | --- |
| 2-4 | 0.60 |
| 5 or more | 0.55 |

Why two bars: an arrival matched 7 of 7 frames at 0.564 and didn't unlock under a flat 0.60. Many frames agreeing in
poor light is stronger evidence than one bright frame. Alerts use lower bars (about 0.45); keep them separate.

## Step 7: make it fast enough to be used

People reach for the keypad after a few seconds. Split a slow unlock by timestamps before changing anything: trigger,
decision, command sent, lock confirms.

- **Wake a battery Thread or Matter lock when the doorbell first sees motion.** Start (don't wait on) a script that
  sends a harmless read that really reaches the lock, such as one credential slot's status. Why: HA sent the unlock
  and the lock received it 10 s later because it was asleep; awake, the same unlock took under half a second. A read
  that HA answers from its cache wakes nothing.
- **A cloud lock's delay can't be tuned away.** Why: of 8 s from face to unlock, 2.5 s was HA and the face service
  and 5 s was the lock vendor's cloud. Only a local lock fixed it.
- Stop the check 1 s after a person is settled by two agreeing frames. Why: 3 s made the welcome and unlock slow.

## Step 8: test it, and know where to look when it fails

Test with the owner at the door, one person at a time: switch on, walk up from away; switch off, walk up; phone left
"away" (or location off), walk up. Only the first may unlock.

Then run the **photo test** with the owner watching: hold a printed photo or a phone picture of an enrolled person up
to the camera, once while that person's phone is away and once while they are home. The first must not unlock. The
second will, unless the camera does a live-face check. Let the owner see that and choose who gets a switch.

When it doesn't unlock, check in this order:

1. **Was the person home in HA at that second?** Most failures were the phone's arrival point not having reached HA
   yet. That is a phone fix (`expo-phone-tablet` skill, `tracking-and-battery.md` and `location.md`).
2. **The check's log line:** frames, faces, votes, confidence. `"frames": 0` with a large negative `lag_s` is the
   stream-clock fault in `faces.md`.
3. **When did the lock receive the command?** Compare HA's call with the lock's state change (step 7).
4. **The person's switch and the lock's state** at the time.

## Keep it private

Faces, review pages and unknown-face pictures stay on the server. Apps show first names only. Tokens and stream
addresses live in secrets files. Don't put household names in code comments that go to a shared repository.
