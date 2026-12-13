# OTA updates, runtimes and the fingerprint

## Setup that works

`app.json`:

```json
{
  "expo": {
    "runtimeVersion": { "policy": "fingerprint" },
    "updates": {
      "url": "https://u.expo.dev/<eas-project-id>",
      "requestHeaders": { "expo-channel-name": "production" },
      "checkAutomatically": "ON_LOAD",
      "fallbackToCacheTimeout": 0
    }
  }
}
```

`eas.json` gives the production build profile `"channel": "production"`. Builds can be local (Gradle / xcodebuild);
EAS Update works the same either way.

- `fallbackToCacheTimeout: 0`: launch never waits on the network. Why: a phone on a weak signal sat on the splash
  screen waiting for the update server.
- Publish: `npx eas-cli@latest update --channel production --environment production --message "..."`.
  Add `--platform ios` or `--platform android` when only one side changed or when targeting an older runtime.

## What changes the fingerprint

The fingerprint hashes everything native: `package.json` native deps, `app.json` (all of it, including Android-only
plugin settings), config plugins, `modules/*`, Apple targets (`targets/*/expo-target.config.js`), and the root
`.gitignore`.

- **Root `.gitignore`**: editing it gives every update a new runtime no installed app accepts. Put ignore rules in a
  folder-level `.gitignore` (`mac/.gitignore`, `.claude/.gitignore`).
- **Declaring a transitive package**: `expo-asset` and `expo-keep-awake` ship inside `expo`. Importing them works.
  Declaring them in `package.json` adds their config plugin and changes the runtime. Why: declaring `expo-asset` for
  the tablet's 3D plan would have stranded every installed app.
- **One platform's settings move the other's runtime**: Android widget plugin options in `app.json` changed the iOS
  fingerprint, and adding an iOS widget target changed the Android one. After any such change, rebuild and install
  both platforms or OTA stops on the one you didn't rebuild.
- **Optional Android-only modules can stay out**: a module whose JS loads it with `requireOptionalNativeModule` (null
  when missing) can be excluded in `fingerprint.config.js`, so older installs keep taking updates. Never exclude a
  module the JS requires.

```js
// fingerprint.config.js: leave optional Android-only modules out of the runtime
const SKIP = ['tablet-rotation', 'panel-screen', 'location-service'];
const entry = (name) => new RegExp(`\\{"packageName":"${name}","projects":\\[.*?\\],"packageVersion":""\\},?`);

/** @type {import('expo/fingerprint').Config} */
module.exports = {
  ignorePaths: SKIP.map((m) => `modules/${m}/**/*`),
  fileHookTransform: (source, chunk) => {
    if (source.type === 'contents' && source.id === 'expoAutolinkingConfig:android' && typeof chunk === 'string') {
      return SKIP.reduce((s, m) => s.replace(entry(m), ''), chunk);
    }
    return chunk;
  },
};
```

## Checking before a publish

```bash
npx expo-updates fingerprint:generate --platform ios
npx expo-updates fingerprint:generate --platform android
```

Compare the `hash` with what installed apps run:

- iOS build output: `<App>.app/EXUpdates.bundle/fingerprint`
- Android APK: `unzip -p app-release.apk assets/fingerprint`
- Keep a short list of live runtimes (which device runs which) in your notes. `scripts/fingerprints.sh` prints both.

If the hash changed, don't publish to "production" and walk away: the update lands on no device. Native rebuilds are
needed, and family phones need someone to install and open the app. Ask the owner first.

## Publishing to more than one live runtime

Phones that weren't reinstalled stay on older runtimes and still need JS fixes. To reach one:

1. Put the native files back the way that runtime had them (copy the old versions of the changed native files from
   git or a saved folder), or set a temporary `ios.runtimeVersion` override in `app.json` equal to the old hash.
2. Run `fingerprint:generate` and confirm it prints the old hash exactly.
3. `eas update --platform ios` (only the affected platform).
4. Restore the current files and confirm the fingerprint is back to the current hash.

Why step 2 and 4: restoring the wrong revision of a native file once produced the current hash again, and the
"old runtime" update went to the new runtime instead.

## When updates apply

- `checkForUpdateAsync` + `fetchUpdateAsync` download; the update runs at the next **full app start**.
- Phones keep an app alive in the background for days (background location), so "next cold start" can be far off.
  Check for updates when the app comes to the front, every ~10 minutes while open, and at most hourly from the
  background location task.
- Don't `reloadAsync()` a phone in place. Why: after one in-place restart a phone sent every parked point 6-12 times
  and lost 4 minutes of a drive, most likely from the location task being registered twice. Let phones switch at the
  next cold start.
- The wall tablet never cold-starts. Restart it into a waiting update only when it goes idle, and remember the update
  id you restarted into so a failed update can't loop.
- Let the person drive it: "Update available → Download (with progress) → Restart", plus "Check for update" and the
  running update in Settings ("Update Dec 3, 11:09 PM (1a2b3c4d)" or "Built-in version"). Why: iPhones resumed the app
  from the background for many hours, checked only on a cold start, and screenshots of "it's not fixed" came from
  outdated code.
- Changing the launch-time automatic download (`checkAutomatically`) is native config: it waits for the next rebuild.
- Before telling anyone how to get an update, check how *this* app applies one (silent at next cold start, or the
  Download/Restart prompt) and give exactly those steps. Why: for days people were told to "close and reopen twice"
  while the app only applied updates after the prompt's Restart, and fixes sat unapplied while new bugs were chased.
- Bump the iOS build number and Android `versionCode` on every native build and show it next to the update id in
  Settings. Why: every build said 1.0.0, so whether a family phone had the new build could only be guessed from a
  burst of start-up events in HA.

## A broken update

A JS update that crashes at launch takes two launches to recover: the phone starts the cached broken update again
before it fetches the fix. Publish the fix, then tell people the app may close once more before it runs. Why: a
combined pill crashed every phone at launch once its empty case was hit (the test that would have caught it is in
`dev-loop.md`).

JS can reach a binary that lacks a native module (an optional module left out of the fingerprint, an older dev
client). Load a newly added native module with a `require` at the moment it's used, inside try/catch, and show "Needs the newest
app" when it's missing. Never import it at the top of a screen that loads at start-up. Why: a clip screen imported the
photo-library module at load, and a binary built before that module existed crashed on launch.

## Trying a branch on one phone

Don't publish unfinished work to production to let the owner try it: the update reaches every phone on that runtime.
Build the branch and install it on their device only (see `ios.md` / `android.md`); on the same runtime they stay
signed in. Why: there was no way to confirm the owner's phone was the only one on that runtime.

## Diagnosing "it didn't work"

Report the running update id from the device to HA (with the location task's start report, or a `system_log.write`
line). Then:

1. Which update did that phone start on? If it's older than the publish, the feature isn't broken, the phone hasn't
   restarted. Why: the charging report "didn't work" until it turned out no phone had restarted since the publish.
2. Is that phone's runtime one you published to? An install on an old runtime gets nothing.
3. Only then look at the code.

```ts
import * as Updates from 'expo-updates';
/** First 8 characters of the running update, or 'built-in'. Send it with the location task's start report. */
export const runningUpdateId = () =>
  Updates.isEnabled && !Updates.isEmbeddedLaunch ? (Updates.updateId ?? '').slice(0, 8) : 'built-in';
```

## Testing the update prompt

Publishing a no-change update is the only way to see the "update found" prompt or an automatic update happen, and it
reaches every phone on that runtime. Say so before doing it, and don't use it to try unfinished work (install that on
one device instead; see `dev-loop.md`).
