# Dev server, builds and tests

How to iterate without fooling yourself, and how to prove a change runs before it ships.

## The dev server

- Start Metro in normal watch mode. Never `CI=1` while you iterate. Why: CI mode turns off file watching. Reloads kept
  showing a stale screen, and a new route showed "Unmatched Route" through two relaunches.
- Expo Router's typed routes regenerate only while the dev server runs. A temporary cast on a new route is fine until
  then.
- After adding a native module, rebuild the dev client on every simulator and emulator in use. Why: "RNCNetInfo is
  null" came from an emulator dev build made before the module was added.
- Do a full reload, not Fast Refresh, before deciding a watcher or listener "didn't fire". Why: a doorbell pop-up test
  failed only because Fast Refresh hadn't remounted the alert watcher.
- For a run of small visual tweaks, put a Debug build on the simulator (`npx expo run:ios`) so edits hot-reload. A
  Release build embeds its JS and ignores Metro even while Metro is running. Why: every pixel nudge cost a 3-minute
  rebuild, and one change went to a phone unpreviewed because the simulator "didn't pick up changes".
- A temporary preview build (one that forces a card to show, say) needs expo-updates turned off for that build only
  (`updates.enabled: false`, reverted right after). Put the device back on the normal build afterwards. Why: the
  emulator loaded the last published update instead of the preview code, and the screenshot showed the old screen.

## Proving it builds

Lint and typecheck passing is not "done".

- After touching gesture, Reanimated worklet or animation code, run a real bundle: load it in the simulator, or
  `npx expo export --platform ios` (and `android`). Why: a swipe change used syntax the worklet compiler rejects. Lint
  and typecheck passed, the bundle failed, and the app stopped running.
- Release builds hide the red error box. After changing gesture settings, open every screen that uses them in a Debug
  build. Why: a chart's gesture threw a red-screen error that was already in committed code and may have shipped unseen
  (see `ui-behavior.md`, gestures).
- When you delete or rename a function, grep for every caller. Take extra care with names that also exist as globals
  (`open`, `close`, `name`, `status`, `find`, `print`), and consider dropping `dom` from the tsconfig `lib` so such
  calls fail to compile. Why: a removed `open` helper was still called by the idle screen. tsc resolved it to
  `window.open`, passed, and the docked panel crashed at runtime for most of a day.

## Tests worth having

- **The empty case of every aggregate** (a combined pill, a summary row, a count): a unit test with nothing to show.
  Why: a combined "garages open" pill built its label even with no garage open. It was only ever tried with one open,
  so the update crashed every phone at launch once both closed (recovery is in `ota.md`).
- **Time tests on fixed dates away from daylight-saving changes**, or a deliberate test for the change. Why: a "left
  15 h ago" test failed on the day clocks fell back. The code was right; an extra hour really had passed.
- **JavaScript that lives in a string** (map or page code injected into a WebView) isn't type-checked. Add a test that
  parses the generated script (`new Function(src)`). When one page is embedded inside another inline `<script>`, escape
  `</script>` as `<\/script>`. Why: an embedded map page ended its outer script early and showed raw code; the parse
  test caught syntax errors typecheck couldn't see.

## Formatting

Format only with the project's own setup (`npx expo lint --fix`, or Prettier with the repo's config), and check the
diff touches only your change. Never run a bare formatter with its defaults. If one reflows a file, restore the
project's style before publishing. Why: bare Prettier runs switched files to double quotes and reflowed text, twice in
one week, which also broke the next exact-string edit.

## Images

- When a bundled image changes, give the file a new name instead of overwriting it. Why: the simulator kept showing
  the old picture until the files were renamed.
- After replacing bundled images, clear Metro's cache (`npx expo start --clear`) before a release build, then check the
  installed build points at the new files. Why: Metro had cached the old images' content hashes, and the tablet build
  asked for files that no longer existed and drew no picture at all. Android has a second cache; see `android.md`.
- If a swapped image source keeps drawing the old picture, log the chosen source first, then key the component by
  source or use React Native's `Image`. Why: the app picked the day photo, but expo-image kept drawing the night photo
  (same size and framing) until it was swapped for RN `Image`.

## Disk space

Check free space before any native build. The iOS platform alone is about 8.5 GB, `ios/build` grows to about 8 GB, and
each build adds several more; Android adds `android/app/build`. After an install, offer to delete regenerable outputs
(build folders, test recordings), and ask first. Why: back-to-back iOS and Android builds filled the Mac's disk
mid-session, and no command could run until the owner deleted files.

Don't open the Xcode app just to nudge something. Use `xcodebuild -downloadPlatform iOS` and `xcrun devicectl` from the
command line, and quit Xcode if you had to open it. Why: Xcode offered an optional 10.6 GB platform download on every
launch, and the owner nearly started it with 5 GB free.
