# Per-change checklist

Copy into your notes for each change and tick as you go.

```
[ ] Lint + typecheck (phone app) / both targets build (shared Swift) / config check passes (HA)
[ ] Change visible in a screenshot of the real UI (cropped to the change and the full frame)
[ ] Interaction tested: input confirmed to have landed, result seen
[ ] Edge states: loading, empty, offline/stale data, error, long names, many items
[ ] Same feature on every surface, screenshots side by side: same colours, icons, words, order, states (only the
    layout may differ to fit the screen)
[ ] The device runs the new build (OTA restarted / installed / reloaded)
[ ] Data cross-checked in HA (state, attributes, history) where the UI shows HA data
[ ] Nothing real was pressed (locks, garages, routines) — dialogs only
[ ] Report says what was verified, where, and what wasn't
```

Common traps, each from a real miss:

- A test switch left a page in a state no user can reach; verify the real path too.
- A still image looked like live video; check the player is actually playing.
- An animation finished after the screenshot; wait or record.
- A list reordered between two presses; screenshot after every step.
- A change "didn't work" on a phone that hadn't restarted into the update.
