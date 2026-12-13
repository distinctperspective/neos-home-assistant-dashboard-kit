# Screens, gestures, loading and actions

How screens move, load and answer a tap. Static look (colors, numbers, layout) is in `design.md`.

## Navigation and transitions

- Give every pushed screen one shared back action: go back if there's history, otherwise replace with Home. Use it for
  ✕ buttons too. Why: a notification tap or deep link opens a screen with nothing behind it; back did nothing or closed
  the app, and the owner thought the device had frozen.
- Sheets: one shared sheet component that fades the dim backdrop in place and slides only the card. Don't use the
  `Modal`'s built-in slide. Why: the built-in animation moved the dark overlay up with the card and was rejected on
  sight.
- A screen with a long list renders only the first screenful (about 14 rows) during the slide-in and adds the rest
  after the transition (`InteractionManager` or an effect that runs after it). Why: building ~450 timeline rows held
  the old screen for ~0.75 s, then the new one appeared with no slide.
- Shared-element glides (one picture moving between screens): render one instance in the shell and compute each
  screen's target frame directly, never by measuring while the screen mounts. Only the screen that currently owns it
  may change it; ignore late messages from a screen that has left. Hide the old copy in the first frame. Why: a
  leaving screen's late "blur it" froze Home with the picture blurred, a late measurement made it jump, and a second
  copy fading underneath turned the glide into a crossfade.
- A screen kept mounted off screen (so it slides in ready) must not keep doing work meant for when it's visible. Gate
  anything that costs other devices on visibility (see `location.md`, locate requests).

## Gestures

- **iOS swipe-back steals horizontal drags.** Set `gestureEnabled: false` on every screen with a horizontal control
  (slide-to-dim rows, a brightness slider, a map that pans, a chart you swipe) and on every screen it opens with the
  same control. Keep the back arrow. Test with a slow finger drag on a device. Why: light rows, then the light's own
  screen, then a zoomed trip map each swiped the whole screen away, fixed one screen at a time because the first fix
  covered only the parent.
- **Android's screen edges belong to the system back gesture.** Don't open drawers from an edge strip. Use a
  horizontal pan anywhere on the page with a direction threshold, so vertical scrolling still works. Why: a drawer that
  opened from a few edge pixels lost the swipe to Back.
- **Create each pan once.** Memoize the gesture per row and read live values from refs or shared values; a state
  update during a drag must not build a new handler. Why: a slide-to-dim row rebuilt its gesture on every HA state push
  and dropped the drag; a long slide moved the light from 100% to 99%.
- **react-native-gesture-handler rejects `minDistance` together with `failOffsetX/Y`.** Let the offsets decide. Why: a
  bar chart threw "minDistance with failOffsetX" in debug builds only.
- **Every chart can be scrubbed**: horizontal drag shows time and value, vertical still scrolls (hover or click-drag on
  desktop). Why: drag-to-read went on one chart, the next shipped without it, and the owner had to ask.
- **Chart scrub and period swipe on one screen**: a drag that starts on the chart reads it; a swipe anywhere else steps
  the period. Thresholds that felt right: start at 14 pt of travel, allow 30 pt of vertical drift, commit at 40 pt or on
  a flick. Preload the neighbouring periods so a swipe lands on data. Why: the chart covered most of the screen and
  swallowed every swipe, 28/18/70 pt thresholds felt "sketchy", and a hold-to-scrub compromise was rejected.
- **Drag to reorder**: start on a ~0.33 s long press, lock page scrolling while dragging, and let a quick tap still open
  the row. Save the order per device with one shared drag-list component. Anything that picks "the first" item (a
  default room) walks the saved order. Why: without the scroll lock the page scrolled under the drag, and a default
  room ignored the owner's order.
- **New items in a reorderable list land at the bottom** on a device with a saved order. Also give the feature an
  entry point where people look, and say where it went. Why: "where is the timeline button" came twice; on the tablet
  it was the last row, hidden behind other content.

- **Don't animate rows in with a fade inside an iOS sheet.** Why: expanded detail rows stayed invisible on iPhone
  until the entering animation was removed.

## Loading

- Lay out async sections at their final size from the first frame: card, title, axes and a spinner. Fill grids that
  arrive later with placeholder tiles, and let empty slots keep their space. Never add a card only when its fetch
  returns. Why: a history chart popped in after the slide and pushed the screen down; a live camera sized from the
  leftover space grew to full width, then shrank when clips arrived, so the page jumped every time.
- Persist each stats query's last answer on the device and show it on a cold start, then refresh quietly. Throw away a
  saved answer for a moving period ("This Month") once the day, week or month rolls over. Why: HA answered in 0.3 s,
  but after the OS killed the app every stats screen sat on "Loading" while it reconnected, longer on the remote relay.
- A placeholder must not look like real data. Show end markers or a spinner, never a plausible stand-in. Why: a dashed
  straight line shown while a trip route loaded was taken for the route, and the owner asked about snapping to roads.
- Start-up shows what it's waiting on (see `ha-connection.md`).

## Guarded actions (locks, doors, garage, car, routines)

One shared confirmation card for every guarded action, with a slide to confirm:

- After the confirm, a progress bar moves toward about 90% over the device's usual time (lock ~4 s, garage ~15 s),
  then holds until HA reports the target state. Treat HA's `locking` / `unlocking` / `opening` / `closing` as "it's
  moving", not as success.
- Green with a check on the target state; red only after a timeout long enough for the device: lock 15 s, garage 30 s (the small confirm card waits up to 40 s for a garage),
  a car 45 s (it may need to wake). Why: a 5 s timeout said "Garage didn't respond" every time, just before the door
  moved; openers flash and beep for several seconds first.
- Block a second move while one runs. A routine counts items as HA confirms each ("5 of 9 done · 1 garage open").
- Why HA's state and not a timer: a bar that finished on a timer would report success for a door that never moved.
- Where the door is already in view (the doorbell or camera screen), the slide can sit inline instead of opening the
  card. Label it with the action only ("Slide to unlock"); the icon and color show the state. Spinner until HA reports
  (15 s), plain gray when the lock is offline or jammed. Why: a state pill beside an "Unlock" button confused people,
  and a second confirm sheet there was rejected ("no need for the 2nd step").

## Moving devices

Time a "moving" animation (garage roll, lock turn) from HA's measured state timestamps for that device, and share the
timing with every place that draws it. Start on the `opening` / `closing` state, so it also plays when someone else
moves the door; snap to the final state when HA reports it. A garage with no position data: about a 6 s warning plus a
24 s roll. Why: the first guess finished rolling 16 s in while the real door was still moving, and the house picture
snapped open while the door icons rolled.

For state pictures of a real object, build each variant by swapping only the region that differs between matched
renders, so they line up.

## Feedback without haptics

Give every action button a pressed, an in-progress and a done state, with a timeout that resets it. Never rely on
haptics alone. Why: a routine button "gave no feedback" on a wall tablet with no vibration motor.

## Badges

An unread badge counts happenings, not entries: entries within about 3 minutes of each other are one, exact duplicates
are dropped. The list still shows every entry. Why: one person arriving produced six entries (driveway, unknown person,
arrival, garage open...), the bell said 6 for one new thing, and it was reported twice.
