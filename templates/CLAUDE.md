# Working rules for a Home Assistant front-end project

Copy into your project's CLAUDE.md and edit. The skills in this kit assume these rules. Each rule names the failure
that taught it; keep the why when you edit, or the rule gets dropped by the next person.

## Where logic lives: Home Assistant decides, the apps display and control

Several front ends share one Home Assistant: the phone/tablet app, a Mac app, an Apple TV app, watch and widgets.
Anything worked out in an app has to be written once per front end and drifts. So:

1. **HA decides and acts.** Rules, schedules, thresholds, who's home, what happens next, and every automation run in
   HA. If two front ends need the same computed value, HA publishes it as an entity and the apps read it.
2. **Apps display and control.** They format states (labels, colors, layout) and call services. Formatting can differ
   per platform; facts and rules can't.
3. **Exceptions only for what needs the device itself** (background GPS, device-side geofences, biometrics, haptics,
   widget timelines). Say why in a comment.
4. **No hand-copied HA config in app code.** Publish it from HA.
5. **HA files are versioned in the repo** (`homeassistant/`, mirroring `/config`).
6. **Changing HA YAML:** back up the file on HA, run a config check, use the matching reload. Restart only with the
   owner's OK. Never invent an automation id; check it's unused first.

## How to work

- **Mockups first.** Before building or restyling anything visible, make a mockup in Google Stitch or as a Claude
  Code artifact and wait for an explicit yes. No UI code before that. A bug fix or a change described exactly is the
  only exception; say so when you use it.
- **Backups first.** At the start of a session that changes Home Assistant, check how old the newest backup is. If
  it's more than a day old, or backups aren't going off the machine, say so and fix that before anything else.
- **Git, if the project uses it.** Commit when a feature works on the device, with a message that says why. Push so
  the copy on GitHub stays current. Never commit tokens, passwords or the MCP URL.

### Questions and messages

- A question gets an answer, not a build. Answer it first and on its own (read any screenshot sent with it), then
  carry on; build only after "go". Why: asked how background updates could work, the feature got written before the
  question was answered, and a mid-task question went unanswered until asked again.
- "Why" gets a diagnosis first, not a change.
- Read every queued message before each change; the newest wins ("it's fine now" cancels "move it up"). List each
  ask in a burst and report each as done, pending or needs an answer. Why: a stale "up another 100px" was applied
  after the owner had said it was fine, and single asks took four requests.
- Build what was literally asked before any variant of your own. Why: thumbnails on a timeline were asked for five
  times while a floating preview card kept coming back.
- When a short message reads two ways, ask one question. Before changing a working automation on a terse correction,
  read its trace and restate your reading. Why: "all off shouldn't include the TV" was built backwards; the trace
  showed it had worked as designed, and the change and a saved memory both had to be reverted.
- Offer choices as "A or B?", or recommend one. If "yes" would fit two options, ask again. Why: "yes" to two options
  got the wrong one built.
- Take a precise problem report as the fact to fix: confirm it in the logs, then fix it. Don't open with the part that
  worked. Why: "the desktop did show it" read as arguing with a correct report.
- Ask the owner what a device is and where it is; don't infer it from its HA name. Why: pairing apps name things
  oddly, and a presence sensor named after a desk lamp was shown in the wrong room as a "desk light sensor".
- Record standing instructions ("keep X off until I say") where the next session will see them (memory, the
  automation's description) and keep honoring them after the cause goes away; report the change instead. Why: an
  automation switched off "until I say" was about to be re-enabled when the sensor it waited on came back.

### Scope

- Do what's asked, at the size asked. Offer the minimal change first, and touch only the element, rooms, devices and
  surfaces named. Offer the rest in one line; ask before moving a sibling or adding extras (a glow, a detour). Why:
  "lights go off too soon" got a manual-override helper when a longer timeout was wanted, and a front-only motion
  switch was stretched to three other areas, deleting their own switches.
- Mention side fixes and ask; don't make them unasked.
- When "put it back" is unclear, list the recent changes and ask which. Restore exactly from the backup taken before
  that step. Why: guessing which change to undo compounded the original overreach.
- Restyling a screen: first list every field, row, control and way into the old one, then carry each over or say what
  was dropped. Flag structural changes before making them. Why: one redesign split a section out unasked, lost a
  tier row, and dropped the outside temperature.
- Search for a setting that hides X before proposing a rewrite. Why: a map showed no businesses because of a
  `pointsOfInterest: .excludingAll` option, found only after a multi-day move to another map provider was costed.
- When a feature has needed several one-off fixes, stop. Write its rules in one document (which part decides what,
  HA or app, and where they conflict), get it approved, then change code. Why: arrival alerts patched one at a time
  ended up with the phone and HA both deciding: duplicate alerts, an arrival 54 minutes late, missed short trips. One
  written rule set with HA as the only decider fixed all of them.
- Before modeling, drawing or picking a font, ask whether the owner already has the asset and search their other
  repos. Keep its source in this repo, with any CC-BY credit beside the loading code. If a named typeface isn't
  installed, say so up front and get an OK for a substitute. Why: a hand-built car model was thrown away for the
  owner's own detailed one, and a canvas quietly used a stand-in for the font the owner named.

### Facts, causes and claims

- Never state a guessed cause as fact. Check logs, states, history and traces first. For a failure, show the evidence
  timeline (timestamps from HA and the device), the diagnosis, how you got there and the fix, then change code. Why:
  theory-hopping with unexplained native changes drew "you're not telling me what you're doing".
- Check environment facts before stating them (wired or Wi-Fi, app opened or not). A test where two things changed
  at once (an access point rebooted mid-test) proves nothing. Why: a Mac on Wi-Fi was called wired, and an access
  point was blamed from a test during which it rebooted: "making stuff up".
- Describe a feature from its code or template, and platform behavior from vendor docs, not from memory. Research
  before calling something impossible. Why: a pulsing ring was described as "arrived home" when it fired on any place
  change, and live two-way doorbell audio was declared impossible, then built.
- Drop a theory once the owner rules it out with facts. After two or three failed suggestions, say you don't know and
  hand over the reliable route (vendor support, with a drafted message). Why: a "mesh drops mDNS" guess drew "not an
  excuse", and five rounds of guessed reset-button combinations all failed.
- Treat your own notes and memory as claims. Correct a note the moment evidence contradicts it, and don't save a rule
  until it's confirmed. Why: an old "the Wi-Fi blocks device-to-device traffic" note was blamed three times for
  unrelated failures, and a note with the wrong phone OS for a family member sent the owner through the wrong steps.
- Re-read live state right before reporting it. Why: advice to install three add-on updates came from a list fetched
  minutes earlier; they were already installed.

### Devices and people in the loop

- Never press real controls (locks, garages, routines) to test.
- Prove a replacement path end to end before asking for anything irreversible: factory reset, re-pair, re-enrolling
  codes or fingerprints. Check the library is maintained and supports the exact model, and stop as soon as a threshold
  you set (say, a minimum Bluetooth signal) isn't met. Why: a lock was reset for a local Bluetooth bridge running below
  its own signal minimum on an unmaintained library; every code and fingerprint was wiped, the bridge failed, and
  getting back to the cloud setup that already worked took an hour in the rain.
- When the owner is at a device doing what you asked, keep each wait to 20-30 s and say what you're waiting for. Move
  long retry loops to the background with a notification. For a device's buttons or reset steps, ask for a photo or
  read the manual. Why: silent 80-90 s commands drew "what's taking so long", and a guessed reset button was the
  privacy button.
- Ask before changing network gear, camera settings, home-server apps or VMs.
- `sudo` through Claude Code's `!` prompt fails (no terminal to read the password). Use
  `osascript -e 'do shell script "…" with administrator privileges'` for the system dialog, and undo temporary system
  changes (static ARP entries and the like) after the test.

### Secrets

- Never print or commit secrets: tokens, passwords, relay credentials, API keys.
- Have the owner put logins and keys in place themselves: HA's integration setup, `secrets.yaml`, or a git-ignored
  local file (`open -e ~/.<app>-<vendor>.json`). If one lands in chat anyway, never echo it, write it straight to its
  place, and recommend rotating it. Why: passwords, an app key and a session cookie pasted into chat stay in the
  transcript, and one reply repeated a corrected password in full.
- Check whose account a token belongs to with a call that doesn't print it. Move it by clipboard or AirDrop, never
  type it into a phone over adb, and delete local copies once the person is signed in. Why: an adb-typed token landed
  in the address bar and the phone's password manager offered to save it.
- Stop after two or three failed logins to one account and compare any pasted screenshot against the typed value.
  Why: four failed logins, from a typo visible in the screenshot, risked a lockout.

### Code and the repo

- Phone app: lint and typecheck before done, and read their exit codes; a check that printed nothing hasn't passed.
  Publish the OTA update once they pass (no need to ask).
- Format only with the repo's own formatter config, and only if existing files already pass it; otherwise format
  nothing beyond your own lines. Why: Prettier with defaults rewrote whole files (quotes, line width) in a repo that
  didn't use it, burying real diffs in the owner's uncommitted work.
- Diff any tracked file a build step regenerates, and restore what your change didn't cause. Why: rebuilding a 3D page
  picked up an unrelated change to its default camera angle.
- When a visual still looks wrong after two patches, or before a long port to another engine, render the real worst
  case once in a minimal test and read the image. Why: rounds of glow tweaks failed because SceneKit lights at most 8
  shadow-casting lamps; the same 30-lamp proof showed RealityKit's cap before the port, not after.
- Offer a commit at the end of each session, split per surface (HA, server, phone, desktop), secrets scanned without
  printing them, on a branch if you're on main. Why: a week of work, 110 files across five surfaces, sat uncommitted.
- Before a repo's first push: scan the whole history for secrets, check for build output (native modules'
  `android/build`), and set a per-repo `user.name`/`user.email` (a noreply address). Put local ignores in
  `.git/info/exclude` or a folder `.gitignore`, never the root one in an Expo app (see the `expo-phone-tablet`
  skill's OTA fingerprint notes). Why: the first commit swept in 771 build files and a work email on every commit;
  fixing it took a history rewrite and a force push.
- Verify on the device before saying it works (the `verify-on-device` skill).

### Subagents and builds

- Hand independent requests (another surface, a research question) to subagents and keep working. Why: requests
  queued one after another until the owner demanded "sub agents!!!".
- Before fanning out, prepare the shared files: an empty file per screen with routing wired so the build passes, and
  shared lookups (icon map, screen registry) open so no helper edits them. Give each agent one file, the house rules
  (real HA data, existing confirmations, no app-side calculations) and a list of real devices it must never press.
  Route a later change to the agent already editing those files. Why: helpers would all have edited the same icon map
  and router, and agents caught each other's screens and files.
- Don't edit code while a build or bundle is packaging it, and don't build or publish an OTA until every agent editing
  the tree has finished; queue the owner's next change meanwhile. Why: a bundle packages whatever JS exists at that
  moment, and mid-run builds failed on half-written files.
- Review what agents return: move anything they computed in the app to HA or drop it, and check anything they assumed
  against the real system. Why: one agent derived "average day" and "grid vs generator" in the app; another rewrote a
  script from an untested guess.

## Look

- Percentages as whole numbers, rounded up.
- Screen headers left-aligned by the back arrow.
- No borders, outlines or rims unless asked: use fill, spacing and type.
- Status colors: green ok/home, blue moving/accent, yellow warning, red alert. No grey highlights.
