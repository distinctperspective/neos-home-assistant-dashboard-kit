# Keeping every surface in step (drift)

Five surfaces (phone, tablet, Mac, TV, watch/widgets) drift apart the moment one gets a change the others don't: a
colour, a label, a rule, an entity id — or a whole **feature** that exists on one surface and not the others. Keep
drift near zero with structure, not vigilance.

## Two kinds of drift

- **Feature drift:** something you can do or see on one surface and not another. It's fine only when it's
  **deliberate** (the TV has no keyboard, a watch is too small for a map) or **role-gated** (admin-only, decided by
  Home Assistant's user roles) — and the reason is written down. Anything else is drift: someone added a button on the
  phone and never brought it to the Mac.
- **Implementation drift:** the same feature built differently per surface — different words, colours, thresholds,
  entity ids, or a rule computed in one app and not another.

## The feature matrix

Keep `FEATURES.md` in the app project (template: `templates/FEATURES.md`): every feature by every surface, each cell
`yes`, a role (`admin`, `member`), `no: <reason>`, or `todo`. Update it in the same change that adds or removes a
feature. Role-gated features are the same feature on every surface it's on, hidden by role, never a separate build.

## Structure that prevents drift

1. **Facts and rules in Home Assistant only.** If a value needs computing, HA publishes it; the surfaces format it.
   This removes most drift outright: there's nothing to keep in step.
2. **One list of entity ids per codebase,** read from config or published by HA (a sensor whose attributes list the
   rooms, cameras or schedule). Never the same id typed into five files.
3. **Shared code where the platform allows it.** The Mac and Apple TV apps compile the same Swift files
   (`apple-swift-shared`); widgets and the watch share a target folder; the phone and tablet are one Expo codebase.
4. **Shared formatting rules written down once** (percent rounding, colours by status, header placement) in the
   project's CLAUDE.md and a small module per codebase (`familyRow.ts`, `Shared.swift`).
5. **Name surfaces in every change.** A change request isn't done until each surface that shows that thing is
   updated, or the person agreed to leave one out.

## Per-change routine

```
1. Which surfaces show this? Check FEATURES.md, then grep for the entity ids / component name in every app folder.
   A new feature gets a row; every cell gets yes, a role, a reason, or todo.
2. Change HA first if it's a fact or rule.
3. Change each surface; same words, same colours, same order.
4. Verify each surface (verify-on-device).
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
  --features FEATURES.md --inventory ~/.ha-apps-kit/inventory.raw.jsonl
```

Not every difference is drift (the TV may rightly skip a setting); the report is a list to review, not a failure.
