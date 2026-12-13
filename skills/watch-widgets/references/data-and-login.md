# How widgets and the watch get Home Assistant data

## App group keys

All in `UserDefaults(suiteName: "group.com.example.home")`. The app writes the login; widgets and complications
write their caches.

| Key | Written by | Meaning |
| --- | --- | --- |
| `ha.kind` | app | `token` or `oauth`; absent = signed out |
| `ha.url` | app | the HA address the app signed in with (home first) |
| `ha.token` | app | long-lived token (`kind = token`) |
| `ha.access`, `ha.refresh`, `ha.expires`, `ha.client` | app, then widgets on refresh | OAuth tokens; `expires` in ms |
| `widget.appSnap` | app | JSON of the states the widgets show, with `at` (ms), written when they change |
| `widget.snap` | widget | the widget's own last fetch (Codable) |
| `widget.armed`, `widget.armedAt` | ArmIntent | the armed guarded control and when |
| `widget.want.<entity>`, `widget.wantAt.<entity>` | ConfirmIntent | the state asked for, for the "moving" display |
| `watch.states`, `watch.statesAt` | watch app / complications | the watch's last fetch, shared with its complications |
| `watch.openTarget`, `watch.openTargetAt` | watch Control Center intent | which door's slide screen to open |

Camera stills and person pictures go in the group container as files
(`FileManager.containerURL(forSecurityApplicationGroupIdentifier:)`), not in UserDefaults.

The cloud fallback URL is a constant in each target (keep it in one place per target). Don't put tokens anywhere but
the group defaults and, on the phone, secure storage.

## The app side (TypeScript)

```ts
const GROUP = 'group.com.example.home';
let storage: Storage | null | undefined;
let Klass: StorageClass | null = null;

function store(): Storage | null {
  if (storage !== undefined) return storage;
  storage = null;
  if (Platform.OS !== 'ios') return null;
  try {
    // Lazily: the native module only exists in builds that include a target.
    Klass = require('@bacons/apple-targets').ExtensionStorage;
    storage = new Klass(GROUP);
  } catch {
    storage = null;
  }
  return storage;
}

export function shareLogin(login: SharedLogin) {
  sendToWatch(login);
  const s = store();
  if (!s) return;
  try {
    for (const k of ['ha.kind', 'ha.url', 'ha.token', 'ha.access', 'ha.refresh', 'ha.expires', 'ha.client']) s.remove(k);
    if (login) { /* set ha.kind, ha.url, and the token fields for the kind */ }
    Klass?.reloadWidget();
  } catch {
    // Widgets are a nice-to-have; never let them break sign-in.
  }
}
```

- Call `shareLogin` on every sign-in, token refresh by the app, and sign-out (`null` clears the keys).
- In the state store, build a key string from exactly the states the widgets show (and person states); when it
  changes, write `widget.appSnap` and call `reloadWidget()`. Reloading on every state change wastes the widgets'
  refresh budget, which iOS rations.

## The watch login

```ts
function sendToWatch(login: SharedLogin) {
  const sentAt = Date.now();   // always different, so iOS never skips the context as unchanged
  bridge.sendContext(login ? { kind: login.kind, url: login.hassUrl, /* token fields */, sentAt } : { kind: 'none', sentAt });
}
// and again from AppState 'active', so a newly installed watch app gets it
```

On the watch (`WCSessionDelegate`): read `session.receivedApplicationContext` in `activationDidCompleteWith` (the
context that arrived while the app wasn't running) and handle `didReceiveApplicationContext`. Copy the fields into the
watch's own app group under the same `ha.*` keys, so the complications read the same login. `kind: "none"` removes
them.

## Tokens in an extension

```swift
static func token(base: String) async -> String? {
  guard let kind = d.string(forKey: "ha.kind") else { return nil }
  if kind == "token" { return d.string(forKey: "ha.token") }
  if let access = d.string(forKey: "ha.access"),
     d.double(forKey: "ha.expires") > Date().timeIntervalSince1970 * 1000 + 60_000 { return access }
  // POST <base>/auth/token, form-encoded: grant_type=refresh_token&refresh_token=...&client_id=...
  // store the new access token and now + expires_in (default 1800 s) in ms
}
```

Refresh a minute early so a request never goes out with a token that expires in flight. Percent-encode the refresh
token and client id with only `A-Za-z0-9-._~` allowed; `+` or `/` in a URL-style client id otherwise breaks the form.

## Fetching

```swift
for (i, base) in [d.string(forKey: "ha.url"), cloudURL].compactMap({ $0 }).enumerated() {
  guard let token = await token(base: base) else { continue }
  // GET <base>/api/states, Authorization: Bearer; timeout 3 s for home, 12–15 s for the cloud
  // index by entity_id, read only the ids this widget needs, save the snapshot, return
}
```

- One `/api/states` call, filtered locally. Fast enough for a widget's budget and returns attributes too (thermostat
  targets, `hvac_action`, `entity_picture`).
- Fetch camera stills in a task group after the states; a slow camera keeps its last saved picture.
- Prefer a dedicated stills entity when the house has one (`camera.<name>_stills`), the same rule the app uses; a
  Protect camera's own snapshot was once frozen on an old frame.
- Save person pictures once, small (96 px); they rarely change.
- Calls (`POST /api/services/<domain>/<service>`) try home first with a 3 s timeout, then the cloud.

## Timeline provider

```swift
func getTimeline(in context: Context, completion: @escaping (Timeline<Entry>) -> Void) {
  Task {
    let editing = now - thermoWantAt < 10
    let fresh = Arm.justArmed || editing ? nil : await HA.fetch()   // just tapped: draw now, skip the network
    var snap = fresh ?? best() ?? .sample                            // best() = newer of widget.snap and widget.appSnap
    var entries = [Entry(date: .now, snap: snap)]
    if let armed = Arm.current() {
      entries = [Entry(date: .now, snap: snap.with(armed: armed)), Entry(date: Arm.expires, snap: snap)]  // disarm at +10 s
    }
    completion(Timeline(entries: entries, policy: .after(.now.addingTimeInterval(15 * 60))))
  }
}
```

- `placeholder` and a failed fetch use `.sample`; `getSnapshot` (the gallery) uses the cache or `.sample`.
- Complications: if the watch app's `watch.states` is under 2 minutes old, use it without fetching.
- The watch app calls `WidgetCenter.shared.reloadAllTimelines()` when it goes to the background, so complications
  pick up what it just fetched.
- An entry dated in the future is how a widget changes without running code (the armed state ending, a "desired"
  thermostat number returning to the measured one 10 s after the last tap).

## Optimistic state after a tap

```swift
static func expect(_ entity: String, opening: Bool) {      // in ConfirmIntent, before the service call
  d.set(entity.hasPrefix("lock.") ? (opening ? "unlocked" : "locked") : (opening ? "open" : "closed"), forKey: "widget.want.\(entity)")
  d.set(Date().timeIntervalSince1970, forKey: "widget.wantAt.\(entity)")
}
static func moving(_ entity: String, real: String?) -> String? {   // applied to every fetch
  guard let want = d.string(forKey: "widget.want.\(entity)"),
        now - d.double(forKey: "widget.wantAt.\(entity)") < 45, real != want else { return real }
  return ["unlocked": "unlocking", "locked": "locking", "open": "opening"][want] ?? "closing"
}
```

Thermostat and car-climate taps store their wanted value the same way and win for 60 s.
