# Alerts, announcements and the house timeline

HA decides who is told, when, and what the house remembers. The push channel itself (helpers, push script, Expo)
belongs to the phone skill; this is the logic.

## Who gets it

- **A new alert goes only to the person who asked for it.** Offer to widen it; never default to everyone. Why:
  charging alerts went to the whole family, and the owner had to say "only me" twice.
- Per-person switches and sounds decide who gets a push. They never decide what the timeline records (below).

- **An empty recipient list means everyone, so guard every filter.** An automation that removes people from the list
  (the person the alert is about, people who muted that group) must skip the send when nobody is left. Why:
  otherwise an alert meant for no one goes to the whole household.
- **Fire the timeline event before mutes are applied,** carrying two lists: who it was meant for and who actually
  got a notification. Why: built from sent alerts, the timeline lost every alert that everyone had muted.

## When it fires

- **Thresholds are HA helpers, and the apps color by the same number.** Why: apps showed a phone's battery red at
  20% while HA alerted only under 10%, so the owner saw red and nobody was told. A helper also lets a test change
  the line without an app update.
- **Check how often the value is reported before trusting an alert on it.** Why: phone battery arrived only with
  location sends and jumped from 80% to 20% with nothing between.
- **When you raise a threshold to show a screenshot, say so up front and confirm it's back.** Why: the freeze line
  was set to 55° for a minute; the owner saw "Lows under 55°" on his phone and objected that freezing is 32°.
- **Appliances that report a status text** (generator, pumps, chargers): alert on any status not in an explicit
  good list (Ready, Running, Exercising), include the vendor's message, and send "back to normal" when it clears.
  Skip `unavailable` blips so periodic cloud drops don't re-alert. In the apps, faults are red, outrank
  "maintenance due", and stay visible 24 h even if they cleared in minutes. Why: a 4-minute generator emergency
  stop was missed: the only alert covered Running, the tile used maintenance amber, and it read Ready again by the
  time anyone looked.
- **Countdown pushes in quiet hours** (24/12/3 h before a freeze): hold one until quiet hours end only if the event
  comes after that; otherwise send it early, at the start of quiet hours. Title it with the real time left and never
  send the same countdown twice for one event. Why: freezes bottom out before dawn, so a 3-hour push held until
  7 AM would arrive after the cold.
- **Whole-house announcements** (package, visitor) play once per event and never in Sleep mode; the push and the
  on-screen pill still happen. Tell the owner you added the exception. Why: a false detection at night would wake
  the house.
- Arrival/departure alerts: see "Arrive/leave" in `locks-and-presence.md`. Line latency: see `network.md`.

- **A forecast warning pushes once, when the condition first becomes true.** Days added while it's active don't
  push again; the on-screen pill carries the detail, and any countdown pushes are a separate automation. Why: a
  freeze warning pushed at 10:00 and 18:00 every day until the owner asked for "only on the first discovery".

## Alert text

- **Classify specific categories before broad ones** (package before door). A stored list that saved each entry's
  category on arrival needs a re-sort pass after the rules change. Why: a package alert titled "Front door" was
  filed under Doors, and old entries stayed misfiled until a re-sort ran.
- **Match possessives and punctuation when finding a name in text** ("Alex's phone…"), and test against real
  messages. Why: person-photo alerts missed every "<name>'s…" message.
- Test wording by rendering templates with test variables, never by firing fake events (see `automations.md`).

## The house timeline

Build the timeline from **source events** (door and lock changes, arrivals, face recognitions, mode changes), not
from the alerts that went out:

- Write every event first; alerts are a separate decision. Cooldowns, "family just arrived" rules and per-person
  switches suppress pushes, not facts. Why: a garage open that closed within 10 minutes sent no alert, so only
  "closed" showed; a recognition held back by a cooldown was missing; Sleep mode vanished from history when its
  alert was removed.
- Merge an alert into the entry it repeats (same text, within about a minute). Otherwise de-duplicate only
  against the **newest entry with the same title**, never against "anything in the last minute". Why: a quick
  locked/unlocked/locked lost its third entry to a one-minute dedupe.
- Keep a short list for always-on clients and a long one for the screens that need it (see "Big lists" in
  `patterns.md`).
- A fix that stops lost entries ships with a backfill (see "Backfilling" in `patterns.md`).

## Read/unread is per person

Store "last opened" per HA user in HA. A script the app calls takes the person from the call's **context user**,
not from an app argument; a template sensor publishes the map; every device counts unread from it. The device
clears its own badge at once and falls back to a local time when HA hasn't answered. Why: a per-device badge showed
different counts on the phone and the tablet, and the owner said "it should be per user, not per device".
