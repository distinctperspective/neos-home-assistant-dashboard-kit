---
name: garage-auto-open
description: This skill should be used when making a garage door open by itself as someone drives home with Home Assistant, or when debugging one that opens late, not at all, or when it shouldn't. It compares the ways to detect an arrival (phone GPS home state, Wi-Fi, the car's Bluetooth, the car's own location, a driveway camera, plate reading, the car maker's or opener's built-in feature), gives the combination that worked, the HA automation for it, the safety rules, and how to test without driving. Use it when the user says "open the garage when I get home", "auto open the garage", "the garage didn't open", "garage opened by itself", "welcome home automation" or "close the garage automatically".
---

# Opening the garage automatically on arrival

A garage door that opens for the wrong reason is an open house, and one that opens ten seconds late is a driver
reaching for the button anyway. No single signal is both safe and on time. The version that worked asks four
questions and needs a fresh yes to each: **who**, **in which car**, **how close**, and **is a vehicle actually in the
driveway**.

Home Assistant decides. The phone only reports things the phone alone knows (its position, the car's Bluetooth).
The automation, its YAML and how to debug it are in `references/automation.md`.

## The ways, compared

| Way | What it tells you | What went wrong, or the catch | Verdict |
| --- | --- | --- | --- |
| HA marks the person `home` (phone GPS zone) | They're inside the home zone | Late: the phone sent nothing for 4 minutes while switching from cellular to home Wi-Fi about 330 m out, so the door stayed shut. Also true on foot, as a passenger, or in a taxi. | One signal, never the trigger by itself |
| Phone joins the home Wi-Fi | They're within Wi-Fi range | Later still: the phone joined 4.5 minutes after arriving. A travel router or VPN with the home network name fakes it. | Don't use |
| A fresh phone fix near home, before "home" | Close and getting closer | Sends fail in dead zones near the house (1.5-3 minutes, on 7 of 11 trips here), so the last good fix is often 0.6 mi out | Use, with a window sized from your own gaps |
| Phone is on the car's Bluetooth | They're in that car | iOS apps can't see Bluetooth or CarPlay connections, only the current audio route. Says nothing about where. | Use as "which car" |
| The car's own location (cloud) | Where the car is | Polled about every 5 minutes. Far too slow for a driveway, and waking the car costs API calls and battery. | Don't use |
| Driveway camera: vehicle or motion | Something just pulled in | Doesn't know whose car it is | Use as the final "now" |
| Plate reading on the camera | Whose car it is | Needs a camera that reads plates and a clean angle. Not tested here. | Could replace the Bluetooth signal; research first |
| The car maker's or opener maker's own auto-open (in-car garage remote with location, an opener's "connected car" service) | Nothing: it just opens | Runs outside HA, so no rules, no alert, no timeline. Often needs added hardware or a subscription. Not tested here. | Fine if all you want is the door; not combinable |
| A Bluetooth beacon in the car heard by a receiver in the garage | The car is in radio range | Range and timing vary by build. Not tested here. | Research first |

## The combination that worked

Open the door only when **all** of these hold:

| Condition | Answers | Why |
| --- | --- | --- |
| That person's own switch is on | who is allowed | Off by default. Each driver opts in, on their own phone only. |
| The door is closed | | Never send "open" to a moving or open door. |
| They are arriving: marked home in the last 5 minutes, **or** away 3+ minutes with a last fix under 0.7 mi from home and under 3 minutes old | how close | Doesn't wait for "home". The "away 3+ minutes" part stops it opening as they back out and leave. |
| Their phone was on the car's Bluetooth in the last 10 minutes | which car | They're driving, not walking the dog or riding with a neighbor. |
| The driveway camera saw a vehicle or motion in the last minute | now | The car is in the driveway, not passing the house. |

With these it opened about 14 seconds after the car reached the driveway.

The numbers (0.7 mi, 3 min, 10 min) are one house's. **Measure yours before choosing:** read a week of the phone's
send gaps on the last mile home and the age of the last car-Bluetooth report at each arrival, then set each window
just wider than what you saw. Why: the first values (0.3 mi and 6 minutes) missed most arrivals, because the phone's
sends failed in a dead zone half a mile out and the Bluetooth report was 8-9 minutes old.

## Rules

1. **Never open on one signal.** Each one is true in situations where the door must stay shut: the home zone for
   someone arriving on foot, the camera for any car, Bluetooth wherever that car happens to be.
2. **Trigger on every signal, not just the first.** Re-check the same conditions when the camera fires, when the
   person turns home, and when a new car-Bluetooth report lands. Why: the Bluetooth report arrived 14 s after the
   last run, nothing re-checked, and the door stayed shut.
3. **Don't require "home".** See the table. Use the fresh near-home fix as the second way in.
4. **Every condition has a freshness limit.** A flag that says "in the car" without a time can be hours stale. Keep a
   timestamp (`input_datetime`) and compare ages; turn stale flags off by themselves (4 hours here).
5. **One driver, one car, one door per automation, with its own switch.** Count only the phone that person chose to
   share from.
6. **Say it was automatic.** Push "Garage Door 1 opened automatically for <name>" to the household and write it to
   the timeline, and skip the generic "garage opened at night" alert for that opening (90 s window).
7. **Use the opener's local entity for both the state and the command.** When an opener appears through two
   integrations (a vendor cloud one and a local one such as HomeKit Controller), pick one and hide the other. Why:
   a slower cloud entity sat next to the local one for each door.
8. **Run once per arrival.** `mode: single` plus a 5-minute delay as the last step: triggers that fire while it waits
   are dropped, so the door can't be re-opened after someone closes it.
9. **Closing is not the mirror of opening.** An automatic open is watched by the person arriving; an automatic close
   happens with nobody looking. Here closing stays a decision: an alert after 10 minutes open, an alert at once at
   night, and a Goodnight routine that lists the open door before closing it. The opener sounds a warning for about
   15 s before it moves, so allow 30 s before calling a close failed.
10. **Record why it is the way it is** in the automation's `description`: each condition, each loosening, the date
    and the trip that caused it. Why: every window here was changed at least once, and the reason was the only
    defense against tightening it back.

## What the apps do

- The on/off switch is an HA helper shown in Settings on that driver's phone only.
- Manual open and close always ask first and wait for HA's real state (`expo-phone-tablet` skill, `ui-behavior.md`).
  Wait up to 30 s, and stop waiting as soon as HA reports `opening` or `closing`. Why: with a 5 s timeout, "Garage
  didn't respond" showed every time, just before the door moved.
- The phone reports the audio route with each position it sends, on change and once a minute while connected
  (`expo-phone-tablet` skill, `ios.md`, "What an iOS app can't see"). A car that doesn't take over the phone's audio
  never shows up: prove the signal with one real connection before building on it.

## Testing

- **Replay a route, don't wait for a commute** (`expo-phone-tablet` skill, `tracking-and-battery.md`). Point the test
  at a test person or a helper instead of the real cover: a fake arrival opens a real door.
- **Never move a real door to test without the owner saying so for that test.** Check the camera for a clear doorway
  first, and put the door back as you found it.
- A real drive is still the last check: dead zones and OS throttling don't replay.

## Not tested here

Plate reading, car-maker and opener-maker auto-open, Bluetooth beacons, Android's view of car Bluetooth, more than
one driver sharing a car, and blocking the open in an Away or vacation mode. Research any of these before promising
them; don't present them as known to work.
