# Talking to Home Assistant

Put the house's addresses in `config.yaml` (`home_assistant.local_url`, `home_assistant.remote_url`) and read them
into one config module. Never hard-code them in screens.

## Signing in

- Each family member signs in with their own HA account. Person entities link to users through
  `person.*.attributes.user_id`; that's how the app knows whose phone it is.
- OAuth through HA's own login page needs a `client_id` that is a URL HA can fetch, and that page must declare the
  app's `redirect_uri` with `<link rel="redirect_uri" href="yourapp://auth-callback">` (IndieAuth). Host that page
  first. A long-lived token from the HA profile page is the simple fallback.
- Store tokens with `expo-secure-store`, `keychainAccessible: AFTER_FIRST_UNLOCK`. Why: the background location task
  and lock-screen widgets read them while the phone is locked; the default accessibility returned nothing there.
- Keep values under ~2 KB per SecureStore key (Expo warns past 2048 bytes). Split bigger data over numbered keys.

## Picking the address

```ts
/** The house's home address when it answers, otherwise Nabu Casa. Two tries: one slow answer is not "away". */
export async function pickUrl(saved: string): Promise<string> {
  const home = saved === REMOTE_URL ? HOME_URL : saved;
  return (await reachable(home, 1500)) || (await reachable(home, 2500)) ? home : REMOTE_URL;
}
// reachable(url, ms) = fetch(`${url}/manifest.json`) with an AbortController timeout, true on res.ok
```

- Try home even when the saved address is Nabu Casa. Why: one phone signed in away from home, saved Nabu Casa, and
  sent every camera clip through the relay (minutes instead of about a second).
- Two probes, not one. Why: one slow answer at start-up sent the docked tablet to Nabu Casa while it sat on the home
  Wi-Fi.
- Every sign-in method (HA's login page and a long-lived token) goes through this one function. Test each on cellular.
  Why: the token path had the fallback, the login-page path tried only home, and away from home the app just spun.
- Show the connection in Settings ("Home network" or "Nabu Casa, tap to try home"). When video is slow, check that line
  before blaming HA or the cameras.
- Re-check when the app returns to the front and switch if the other address is now right.
- Until the first states load, show the current step ("Finding Home Assistant", "Connecting at home / remotely",
  "Loading the house"), a seconds counter after 3 s, and Retry after 10 s on one step. On Retry, close any older attempt
  that finishes late instead of letting it take over. Why: the app opened to a blank screen with no crash log, HA saw
  the client silent for 27 s, and nothing said which step was stuck.

## Always-open panels need a heartbeat

A docked tablet never leaves the front, so "re-check on return to the front" never runs. Ping HA about once a minute;
with no answer within ~10 s, drop the socket and reconnect. While on the remote address, re-probe home every minute and
move back when it answers. Why: the tablet's websocket died at 3 AM with no close event, and its timeline, mode and
camera stills (signed URLs that expire) froze on the last good frame while its clock kept running.
- iOS needs `NSAllowsLocalNetworking` and `NSLocalNetworkUsageDescription` for a plain-http home address; Android
  needs `usesCleartextTraffic` through `expo-build-properties`.

## The store

One `createConnection` + `subscribeEntities` feeding a zustand store (`status`, `auth`, `conn`, `userId`, `isAdmin`,
`entities`, `call`). Batch entity updates (~250 ms) before setting state.

- A selector that returns a new object or array each render needs `useShallow` or, better, a JSON string key plus
  `useMemo`. Why: an object selector re-rendered endlessly and crashed iOS (`ErrorRecovery.crash`), and `useShallow`
  over an array of *new* objects still hit "Maximum update depth".
- Wait for HA's states before acting on them (a `loaded` flag). Why: starting background tracking before knowing
  which of a person's two phones should share made the wrong phone start.
- Do locks and covers optimistically: show progress until HA reports the target state, and fail only after a
  per-device timeout (lock 15 s, garage 30 s, car 45 s). The confirmation card and why those numbers are in
  `ui-behavior.md`.

## mobile_app registration

```ts
POST {hassUrl}/api/mobile_app/registrations   (Bearer token)
{ app_id, app_name, app_version, device_id: <random uuid>, device_name: "<app> <First>'s <model>",
  manufacturer, model, os_name, os_version, supports_encryption: false }
→ { webhook_id }
```

- Save `{ hassUrl, deviceId, webhookId }` in SecureStore (AFTER_FIRST_UNLOCK). Reuse it for the home and the Nabu Casa
  address; they're the same HA.
- HA creates `device_tracker.<device_name slug>` and adds it to the user's person. If a person already has their own
  presence setup, an admin session can take the tracker back off the person with `person/update` (wait for it to
  appear first, up to ~10 s).
- Put the owner's first name in `device_name`. Why: that's how the app finds a phone tracker that isn't on its
  owner's person.
- Forget the registration on sign-out, so the next user gets their own tracker.

## Webhooks

`POST {base}/api/webhook/{webhookId}` with `{ type, data }`. Types used: `update_location`, `register_sensor`,
`update_sensor_states`, `fire_event`.

- **Location: both addresses at once, first OK wins.** Why: in the driveway the phone is on a weak cell signal or the
  edge of the house Wi-Fi. Trying home first wasted 3 s of a short window and an arrival point never got out. A point
  that lands twice is harmless.
- Home gets ~5 s, Nabu Casa ~30 s for location. Why: on a weak signal a send took 10-20 s but did get through; a
  15 s cap dropped it.
- Other calls (sensors, events): home first with a short timeout, then Nabu Casa.
- Home first means the house's home address even if the saved one is Nabu Casa. Why: when Nabu Casa's Remote UI went
  off for a security issue, phones at home that had saved the Nabu Casa address went silent for hours.
- **`410 Gone` = the registration was deleted in HA.** Clear it so the next run re-registers, and count it as done in
  the "first OK" race so it doesn't look like a failure forever.

```ts
export function firstOk(tries: Promise<void>[]): Promise<void> {
  return new Promise((resolve, reject) => {
    let left = tries.length;
    for (const t of tries) t.then(resolve, (e) => (e instanceof Gone ? resolve() : --left === 0 && reject(e)));
  });
}
```

## Phone sensors (charging)

Only the phone knows if it is plugged in, so it reports it as a mobile_app binary sensor:

```ts
const sensor = { type: 'binary_sensor', unique_id: 'charging', state: name !== 'unplugged',
  icon: name === 'unplugged' ? 'mdi:power-plug-off-outline' : 'mdi:battery-charging',
  attributes: { battery_state: name } }; // charging | full | unplugged
// first send after each app start: register (registering again just updates it; it may be new or deleted in HA)
postWebhook(reg, { type: 'register_sensor', data: { ...sensor, name: 'Charging', device_class: 'battery_charging' } });
// afterwards
postWebhook(reg, { type: 'update_sensor_states', data: [sensor] });
```

- Neither iOS nor Android wakes an app when it's plugged in. Send it with each location send and while the app is open
  (`expo-battery` state listener + app-active), and only when it changed or every 30 minutes, so it adds nothing to an
  ordinary location send.
- HA then publishes one sensor listing every plugged-in phone for all front ends.

## Remote debugging from a phone

- `system_log.write` (logger `<app>.location`, level warning) for one-line notes: which phone shares, its permission
  ("always+precise"), its update id. Read them in HA's log.
- A `fire_event` like `<app>_location_debug {device, what, ...}` for anything you need to read back from a drive.
  The recorder keeps events, so a whole trip can be replayed. Check those before explaining a failure; never state a
  guessed cause as fact.
