# Vision checks: packages on the porch, a car in the garage

## Packages on the doorstep

UniFi Protect lists package detection for its doorbell, but it never fired. So the service does it, in three
layers: a local detector and an empty-porch comparison **nominate**, a cloud vision model **confirms**.

### 1. Local detector

- YOLO-World (open vocabulary) exported to ONNX with package words baked in: cardboard box, package, parcel, padded
  envelope, mailer bag, shopping bag, box.
- Run it on a **crop of the porch** (the area around the mat), not the whole frame shrunk to 640: scores came out
  higher and steadier (0.25-0.28 cropped vs 0.22-0.27 whole; empty porch under 0.07 either way).
- A box counts only when its bottom-centre is inside a doorstep polygon (the mat and the floor right by the door).
  Every false alert came from a walkway past a planter (a yucca's trunk and leaves, a downspout and a flower stalk
  under the porch light at dusk), and no real package was ever found there, so that area was dropped.
- Cutoff 0.15. Empty porch scores under 0.07; a box on the mat 0.25-0.36.
- Look at 3 frames about 1 s apart from the always-open stream, and say yes only when 2+ agree, so a passing shadow
  doesn't count.

### 2. Empty-porch comparison

The detector is tuned on boxes. A brown mailer bag by the mat scored 0.078 for 20+ minutes, while an empty porch
scores up to 0.07, so a lower cutoff alone would cry wolf. So the porch floor is also compared with a picture of it
empty.

- Two empty pictures, day and night. Night = the doorbell is in infrared: mean HSV saturation of the crop under 12.
- Grey, blurred (7x7), brightness matched to the empty picture by median, difference over 40 grey levels, opened
  (5x5) and closed (15x15). Keep blobs of 2,500+ px, 30+ px a side, filling 40%+ of their box, on the doorstep.
- A change counts when the detector leans that way there (any score >= 0.04), or, with no detector support, when it
  stays put for 3 checks in a row (5 minutes apart).
- Every clear check blends 20% of the new frame into the empty picture, so sun and shade moving through the day
  don't look like new things.
- **Never blend while a package is confirmed.** A pink mailer the detector scored 0 sat on the mat all evening; each
  "clear" check blended it into the empty picture until it was invisible. Learn only from a clear check with no
  package confirmed.
- `POST /packages/empty` retakes the picture outright. HA calls it only after a **person** clears the pill, and only
  once the porch has been empty for about 15 s. Never when the pill clears on its own. Why: an auto-clear after a
  wrong reading re-saved the reference with the mailer in it, and later checks were blind to it.

### 3. Vision model confirms

Comparison-only hits cried wolf at dusk (porch light on the downspout). So a cloud vision model gets the final say:

- Send **only the doorstep floor**: crop to the polygon's box and black out everything outside it. Prompt says what
  is and isn't a package (mat pattern, planters, leaves, stones, shadows, reflections, night-vision noise are not).
  Ask for JSON: `{package: bool, count: int, what: str}` with a strict schema.
- Use a full Flash-class model, not Lite: Lite said "no" six times out of six on a real white bag at night; Flash
  said yes.
- Route through an AI gateway first (OpenAI-style chat API, no free-tier daily cap), the vendor's API only as
  fallback. Retry 429/5xx a couple of times.
- Gemini direct API gotchas (late 2026): the key had to go as `?key=` because the `x-goog-api-key` header got 403
  from Python (curl's worked); a new key returned 403 on about 1 call in 4 at random, so retry 403 too; the free tier
  allowed Flash 20 requests a day, so fall back to Lite over quota.
- Remember a "yes" with the boxes it was about. Later checks that nominate the same boxes reuse it instead of asking
  again. A confirmed package stands until the model, asked to look at the empty-looking floor, says it's gone; local
  misses never clear it. Why: one local-model miss two checks in a row auto-cleared a confirmed package.
- A "no" retakes the empty picture only after 3 in a row about the same spot. One wrong "no" on a bag at the edge of
  the area would otherwise fold the package into the empty picture, and no check would nominate it again.

### When to spend money (HA decides)

Each look costs about 2 cents. The service asks the model only when HA allows it (`ai=1`), and does a "sweep" (look
with nothing nominated) only when HA asks (`look=1`).

- HA keeps a **porch visit** trigger-based timestamp sensor: someone seen on the driveway or doorbell camera, gone for
  a minute, and the front door lock not used since they appeared. A package only comes with someone walking up, and
  it isn't a delivery if they unlocked the door.
- **Don't require the doorbell to see the visit.** A real delivery at night was seen only by the driveway camera; the
  doorbell logged nothing.
- HA sends `look=1` right after a visit and when the front door is locked or unlocked (the only "someone came out"
  signal without a door contact sensor). The 5-minute polls send `ai=0` except within 30 minutes of a visit. The
  package pill turns on only within 30 minutes of a visit.
- When the pill is cleared while the model still sees a package (someone dismissed it with the box still there), the
  service ignores sweep "yes" answers for 12 hours. Nominations from the detector still count.
- After a person clears the pill, ignore any "present" result for about 3 minutes, including one from a check that
  was already running. Why: a check in flight re-flagged it one second after it was cleared, and the speakers
  announced again.
- On a lock or unlock, check one minute after the unlock and again right after the relock. Why: that's when a resident
  takes the package in; a pickup went unnoticed until the next 5-minute poll.
- HA doesn't trust a "no" taken while a person stands on the porch: they can hide the box.

### Before going live: score real recordings

Don't tune on staged photos. Pull frames from the NVR around known deliveries and known false alerts (Protect's
export or the `/api/unifiprotect/video/…` path; see the `cameras-protect` skill) and score them all through the same
crop, mask and prompt.

- Space the calls out to stay under free-tier rate limits. Why: testing too fast used up a 20-a-day free quota.
- Run borderline frames several times. Why: a bag at the edge of the mask flipped between yes and no on repeat runs.
- Test each candidate model on the same set. Why: the recordings showed the cheaper model missing a white bag.
- Test with the box where couriers actually leave it. A doorbell without a downward package camera can't see a box
  against the wall under it.

### Debugging a false or missed package

1. `docker logs -t <container> | grep " packages "`: each line has `present`, `best_score`, `boxes`, `waiting`,
   `learned`, and `ai` (the model's answer or error).
2. Open `/packages/latest.jpg` (the judged frame, boxes drawn).
3. Only then change a number or the polygon.

## A car in the garage bay (snapshot classifier)

A periodic yes/no doesn't need an open stream. Every 5 minutes HA calls `POST /car`:

- Get a high-quality snapshot from Protect's local integration API:
  `GET https://<protect-host>/proxy/protect/integration/v1/cameras/<id>/snapshot?highQuality=true` with header
  `X-API-KEY` (the same API key HA's UniFi Protect integration uses).
- Embed it with CLIP ViT-B/32's image encoder (exported to ONNX once, in a throwaway `python:3.11-slim` container)
  and compare with the mean embedding of labeled reference frames of this garage: about 12 with the car, 10 empty,
  day and night vision, door open and shut, nose in and backed in. `present` = closer to the car set. Leave-one-out:
  22/22, margins 0.04-0.19. Zero-shot text prompts also got 22/22; return them as a second opinion.
- A YOLO car detector failed first: with the door shut, night vision sees the car from above, and it scored 0.07 on
  a parked car, the same as an empty bay.
- Save the snapshot to `/car/latest.jpg`. Add more reference frames when it's wrong.
- HA uses it as one local source for "car is home" next to the car's cloud API, so an internet drop doesn't move the
  car off the floor plan.
