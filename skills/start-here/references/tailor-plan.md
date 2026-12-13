# Tailoring the build to one house

Every house is different: other integrations, other devices, other people, other network. The kit doesn't hand out a
fixed app; it gives Claude a way to research this house and build for it one confirmed step at a time. This is the
process the kit came from.

## Before the first change: backups

Confirm Home Assistant is backed up automatically, every day, to somewhere off the machine, and say how old the
newest backup is (`ha-backend` skill, `references/backups.md`). If it isn't, set that up first. Nothing in this kit is
worth doing on a house that can't be restored.

## The loop

For each feature the person picks:

1. **Look at what's there.** Read the actual entities, attributes, services and history for the feature through MCP
   (`ha_search`, `ha_get_entity`, `ha_get_history`, `ha_get_integration`). Never assume an entity id, a state value
   or a unit: one lock reports `locked`/`unlocked`/`jammed`, another adds `open`; one car integration says
   `charging`, another `Charging`.
2. **Research the parts you haven't seen.** For each integration involved, read its current Home Assistant docs and,
   for a custom one, its repository README and recent issues. Check the installed version against what the docs
   describe. Write down what you learned and where from; say plainly what you couldn't confirm.
3. **Decide what Home Assistant publishes.** Anything two surfaces would compute (who's home, what Goodnight would do,
   which car picture, "charging" from three sources) becomes a template sensor, helper or script in HA, with its why in
   the description. The apps only read it. See `ha-backend`.
4. **Propose, then wait.** Tell the person in plain words what you'll add to HA and what each surface will show. Ask
   before anything that changes the house's behavior, touches network or camera settings, or needs a restart.
5. **Mock it up and get a yes.** Anything the person will see gets a mockup first, in Google Stitch or as a Claude
   Code artifact, for every surface it will be on. Nothing is built until they approve one (`design-language` skill,
   `references/mockups-first.md`).
6. **Build HA first**, verify the new entities over MCP (state, attributes, a day of history if it's time-based).
7. **Build each surface** against those entities, in the order the person uses them, using the surface's skill.
8. **Verify on every surface** (`verify-on-device`), then run the drift check (`references/drift.md`).
9. **Record what you learned** in the project (the HA object's description, a code comment with the why, the
   project's CLAUDE.md for rules) so the next change starts from it.

## After the last feature: trim

When the apps cover what the household uses and have run for a couple of weeks, go back and remove what Home
Assistant no longer needs: dashboard cards and themes, add-ons, duplicate integrations, dead automations. Last, not
first, and one decision at a time (`ha-backend` skill, `references/trimming-home-assistant.md`).

## Questions worth asking early

- Who lives here, who should see what, who can unlock doors? (Maps to HA users and roles: `identity-and-roles.md`.)
- Which surfaces do they actually want, and on which devices? Don't build an Apple TV app for a house without one.
- What do they check most often? That goes on the first screen.
- Is anything already automated that the apps must not fight (existing automations, Node-RED, HomeKit bridges)?
- Remote access: none, Nabu Casa, or their own proxy?
- Any device that must never be controlled from an app (a medical fridge, a server's power)?

## Pace

Small steps the person can see. One feature end to end (HA → one surface → verified) beats five half-built screens.
When they push back on a look ("stop the grey"), fix it and roll the same change to every surface in the same pass.
