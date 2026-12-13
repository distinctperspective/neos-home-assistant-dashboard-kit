# Keeping every surface in step (drift)

Five surfaces (phone, tablet, Mac, TV, watch/widgets) drift apart the moment one gets a change the others don't: a
colour, a label, a rule, an entity id — or a whole **feature** that exists on one surface and not the others. Keep
drift near zero with structure, not vigilance.

## Three kinds of drift

- **Feature drift:** something you can do or see on one surface and not another. It's fine only when it's
  **deliberate** (the TV has no keyboard, a watch is too small for a map) or **role-gated** (admin-only, decided by
  Home Assistant's user roles) — and the reason is written down. Anything else is drift: someone added a button on the
  phone and never brought it to the Mac.
- **Look drift:** the same feature looking different from one surface to the next — other colours, icons, words,
  order, units, states or highlight style. Someone who learns it on the phone should recognise it instantly on the TV.
  The only allowed difference is **layout forced by the screen**: stacking instead of side by side on a small phone,
  fewer items on a watch, larger type and a remote-friendly focus on a TV, a hover state on the Mac. Same parts, same
  meaning, rearranged to fit.
- **Implementation drift:** the same feature built differently per surface — different thresholds, entity ids, or a
  rule computed in one app and not another.

## The feature matrix

Keep `FEATURES.md` in the app project (template: `templates/FEATURES.md`): every feature by every surface, each cell
`yes`, a role (`admin`, `member`), `no: <reason>`, or `todo`. Update it in the same change that adds or removes a
feature. Role-gated features are the same feature on every surface it's on, hidden by role, never a separate build.

## What may differ, and what may not

| Same on every surface | May change to fit the screen |
|---|---|
| Colours and what they mean (green home/ok, blue moving/picked, yellow warning, red alert) | Size, spacing, density |
| Icons for the same thing | Stacked vs side by side, number of columns |
| Words, labels, units, rounding ("67°", "80%", "Home · 9h") | How much is shown at once (a watch shows the top item) |
| Order of items and which one is highlighted | Input style (touch, pointer, remote focus, crown) |
| States shown (loading, not live, charging, offline) and how | Navigation (tabs vs sidebar vs pages) |
| Confirmation before acting on locks, garages, routines | |

When a surface truly can't show something the same way, write it in the feature matrix's notes ("watch: shows the
picked person only").

## Structure that prevents drift

1. **Facts and rules in Home Assistant only.** If a value needs computing, HA publishes it; the surfaces format it.
   This removes most drift outright: there's nothing to keep in step.
2. **One list of entity ids per codebase,** read from config or published by HA (a sensor whose attributes list the
   rooms, cameras or schedule). Never the same id typed into five files.
3. **Shared code where the platform allows it.** The Mac and Apple TV apps compile the same Swift files
   (`apple-swift-shared`); widgets and the watch share a target folder; the phone and tablet are one Expo codebase.
4. **Shared look written down once:** colour tokens by meaning, icon names, wording and rounding in the project's
   CLAUDE.md and one small module per codebase (`familyRow.ts`, `Shared.swift`) that every screen of that feature
   uses. A highlight colour changed on the TV ("stop the grey") is changed in those modules, so every surface gets it.
5. **Reuse the control, don't rewrite it.** When a control (a Goodnight button, a lights-on count, door buttons)
   appears on a new screen in the same codebase, import the component and hook that already exist and add a variant
   prop for the layout. Why: a new idle screen's rewritten Goodnight button lost the progress spinner, and its lights
   button counted every light Goodnight knows (25) instead of the ones that were on.
6. **Compare screenshots side by side** for every changed feature: phone, tablet, Mac, TV, watch in one image. Look
   drift is obvious next to each other and invisible one screen at a time. Two surfaces defining the same colour
   token doesn't make them match; only the screenshots do.
7. **Name surfaces in every change.** First establish which surfaces a request is for, and which surface a "didn't
   work" screenshot came from. A fix to an existing element goes to every surface that has it; the request isn't done
   until each is updated or the person agreed to leave one out. A new element goes only on the surfaces named; offer
   the others in one line and record the answer in the feature matrix. Why: a fix went to the phone and tablet while
   the "didn't work" screenshot was from the Mac, and a lock row added to the desktop unasked drew "why would desktop
   need it".
8. **Shared records change for every writer at once.** When HA stores a record that several apps edit (places, a
   schedule in a helper or file), extending its format must keep old records working, and every app that saves it is
   updated in the same change or made to keep keys it doesn't know. Until then, warn which editor would wipe the new
   fields. Why: the Mac place editor would have erased new per-person alert settings on its next save.

## Per-change routine

```
1. Which surfaces show this? Check FEATURES.md, then grep for the entity ids / component name in every app folder.
   A new feature gets a row; every cell gets yes, a role, a reason, or todo.
2. Change HA first if it's a fact or rule.
3. Change each surface; same words, same colours, same icons, same order. Only layout adapts to the screen.
4. Verify each surface (verify-on-device) and put the screenshots side by side to check the look matches.
5. Run the drift check.
6. Ship: OTA for the phone/tablet, rebuild + install for Mac/TV, widgets ship with the phone build.
```

## The drift check

`scripts/drift_check.py` reads `FEATURES.md` and lists every gap without a reason (`todo`, blank or a bare `no`),
then scans each surface's source for hard-coded Home Assistant entity ids and reports:

- ids used on some surfaces but not others (often a feature missing somewhere),
- ids that no longer exist in Home Assistant (renamed or removed devices still referenced),
- how many ids each surface hard-codes (fewer is better: they should come from config or HA).

```bash
python3 scripts/drift_check.py phone=src mac=mac/Sources tv=tv/Sources widgets=targets \
  --features FEATURES.md --inventory ~/.ha-dashboard-kit/inventory.raw.jsonl
```

Not every difference is drift (the TV may rightly skip a setting); the report is a list to review, not a failure.
Look drift isn't something a script can see: that's what the side-by-side screenshots are for.
