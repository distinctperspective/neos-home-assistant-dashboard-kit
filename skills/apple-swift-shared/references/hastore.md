# HAStore: one connection to Home Assistant, shared by the Mac and the TV

One `@MainActor final class HAStore: ObservableObject` owns the WebSocket, every entity's state, and the HTTP
helpers. Views read `ha.e("lock.front_door")` / `ha.state(id)` and call `ha.call(...)` / `ha.act(...)`; nothing else
opens its own connection.

## Published surface

| Member | What it's for |
| --- | --- |
| `status` | `.signedOut / .connecting / .connected / .failed(String)`; the sign-in screen and a header dot read it |
| `entities: [String: Entity]` | every state; `Entity` keeps `state`, raw `attributes`, `lastChanged`, `lastUpdated` |
| `userId`, `userName`, `isAdmin` | from `auth/current_user`; admin gates editors (zones, helpers) |
| `pending: [String: String]` | optimistic states while a lock/cover moves |
| `pushes: PassthroughSubject` | custom alert events (a `<prefix>_push` event fired by the HA push script) for desktop notifications |
| `connectedAt` | bumped after each (re)connect so features can re-report their own state |
| `viaRemote` | connected through Nabu Casa; show it in the UI so slow clips have an obvious explanation |

Keep `lastUpdated` as well as `lastChanged`: a phone's GPS tracker often changes only attributes, so `lastChanged`
stays old while the fix is fresh.

## Connecting

```swift
private func pickURL(_ saved: String) async -> String {
  #if os(tvOS)
  return Config.homeURL              // the TV's HA user is local-only; the cloud would refuse it
  #endif
  for candidate in [Config.homeURL, saved] where candidate != Config.remoteURL {
    if await answers(candidate, timeout: 2.5) { return candidate }   // GET /manifest.json == 200
  }
  return Config.remoteURL
}
```

Then:

1. `URLSession.shared.webSocketTask(with: ws(s)://.../api/websocket)`, `maximumMessageSize = 32 * 1024 * 1024`.
2. Receive `auth_required`, send `{"type":"auth","access_token":...}`, expect `auth_ok`; anything else is
   "Home Assistant didn't accept that token" (stop, don't retry a bad token in a loop).
3. Start the read loop, then `get_states`, then `subscribe_events` for `state_changed`.
4. Platform-only subscriptions inside `#if os(macOS)`, each in its own `do/catch` so one refusal doesn't fail sign-in.
5. `auth/current_user` for id, name, admin.
6. If connected via the cloud, start the 30 s home watcher; when home answers, cancel the socket and reconnect.

On a read error: fail every waiting continuation (otherwise `await command(...)` hangs forever), set
`.failed("Reconnecting…")`, retry in 5 s. Guard the read loop with `while socket === task` so an old socket's loop
exits after a reconnect instead of feeding stale events.

A slow first answer after launch is normal (Wi-Fi waking, HA busy). That is why the check is 2.5 s, not 1.5 s, and why
the home watcher exists: whichever URL wins at launch must not be final.

## Commands and subscriptions

```swift
@discardableResult
func command(_ body: [String: Any]) async throws -> [String: Any] {
  guard let task = socket else { throw NSError(domain: "HA", code: 0) }
  let id = nextId; nextId += 1
  var b = body; b["id"] = id
  return try await withCheckedThrowingContinuation { cont in
    waiting[id] = cont
    Task { do { try await sendJSON(task, b) } catch { waiting.removeValue(forKey: id)?.resume(throwing: error) } }
  }
}
```

- `handle(_:)` resumes `waiting[id]` on `type == "result"`, throwing HA's `error.message` when `success == false`.
- Streaming commands (`camera/webrtc/offer`, `subscribe_trigger`) register `listeners[id]` before sending; events with
  that `id` go to the listener. `unsubscribe(id)` sends `unsubscribe_events` with `subscription: id`.
- `call(domain, service, data, failure:)` wraps `call_service` and shows a toast on failure; pass `failure: ""` for
  calls that should fail quietly (background reports).

## Batched updates

```swift
private static let urgent = ["lock.", "cover.", "binary_sensor.", "event.", "alarm_control_panel."]

private func stage(_ id: String, _ e: Entity?) {
  staged[id] = .some(e)
  if Self.urgent.contains(where: { id.hasPrefix($0) }) || pending[id] != nil { flush() }
  else if !flushQueued {
    flushQueued = true
    DispatchQueue.main.asyncAfter(deadline: .now() + (panelVisible ? 1 : 5)) { [weak self] in self?.flush() }
  }
}
```

`flush()` copies `entities`, applies every staged change, assigns once (one publish), then clears any `pending[id]`
whose entity reached the expected state. Set `panelVisible` from the window's occlusion state and flush immediately
when it becomes visible, so the window never opens on 5-second-old data.

## Optimistic lock and cover moves

```swift
func act(_ id: String, open: Bool) {
  let isLock = id.hasPrefix("lock.")
  pending[id] = isLock ? (open ? "unlocking" : "locking") : (open ? "opening" : "closing")
  call(isLock ? "lock" : "cover", isLock ? (open ? "unlock" : "lock") : (open ? "open_cover" : "close_cover"), ["entity_id": id])
  call("script", "report_action", ["message": "...", "device": deviceName], failure: "")   // traceability
  Task { try? await Task.sleep(for: .seconds(60)); pending[id] = nil }
}
func displayState(_ id: String) -> String? { pending[id] ?? entities[id]?.state }
```

Views use `displayState`, never `state`, for anything that moves. Guarded actions (unlock, open) are confirmed in the
view before `act` is called; the store never decides that.

## HTTP helpers

- `request(path)` builds a `URLRequest` on the current base URL with `Authorization: Bearer <token>` and
  `.reloadIgnoringLocalCacheData`. Every REST call goes through it, so a move from cloud to home moves everything.
- `image(path) async -> PlatformImage?` for `/api/camera_proxy/<entity>`, Protect thumbnails, person pictures.
- `json(path)` for REST reads (`/api/history/period/...`).
- `postState(id, state:attributes:)` (`POST /api/states/<id>`) when the device itself is the source of a fact
  (for example "this Mac is locked"). Log non-2xx; it fails silently otherwise.

## Keeping data on screen

- Keep the last good result of every fetch (forecast, history, calendar) in memory and never clear it on a failure.
  Treat an empty but successful reply as a failure too: retry about every 6 s for a minute, then every 30 s, until
  data arrives. Why: the Mac opened Weather during a short HA dropout, got an empty forecast, called that fine and
  didn't ask again for 30 minutes, so the owner kept pressing refresh.
- Draw each field on its own. Why: one missing temperature hid the condition text on the same line.
- Cache each detail sheet's last history reply and draw it the moment the sheet opens, then swap in the fresh reply
  quietly. No spinner for a refetch. Why: charts "took a long time" because every open refetched behind a spinner,
  while HA answered the history call in 13 ms. The server-side half (HA keeping its last good value) is in the
  `ha-backend` and `server-services` skills.

## Reverse geocoding (place names)

HA has no geocoder, so the apps name places that aren't zones (see the `tesla` skill, `references/trips-and-costs.md`).
Apple's geocoder allows about one request a second:

- Queue lookups and run them one at a time. Give each about 12 s, then cancel it and put it back in the queue.
- Retry a refused lookup after a pause (longer after a network error) and give up after 3 tries.
- Cache names on disk keyed by rounded coordinates.

Why: firing one lookup per trip end at once left most names stuck on "…" for good, and one lookup that never answered
blocked the whole queue. Some take up to 15 s.

## Acting when the signed-in person leaves ("lock this Mac")

Device-side actions that fire on departure need guards, or HA's own restarts trigger them:

- Act only on a real `home` → `not_home` change of the signed-in person. Ignore `unavailable` and `unknown`, and a
  launch while already away. Act once per departure.
- Wait about 60 s, then check they're still away before acting. Why: every HA restart flips presence home → away →
  home within half a second, and the Mac locked the owner's laptop on both restarts that day. With the wait, the log
  read "back home within 60 s, not locking".
- Publish the result to HA as a sensor (`postState`) so phones can show it. Allow a remote "lock" for admins only,
  never a remote unlock.
- Never call the real lock API to test it. Why: it would have locked the screen the owner was working on. Test the
  decision with a logged dry run.

## Alert routing (`isForMe`)

HA's push script fires a custom event alongside the phone push, with `to` = the push helpers it was sent to. The
desktop subscribes and decides per alert:

```swift
func isForMe(_ to: [String]) -> Bool {
  if to.isEmpty { return true }                         // for everyone
  guard let userId, let me = entities.values.first(where: {
    $0.id.hasPrefix("person.") && ($0.attributes["user_id"] as? String) == userId }) else { return false }
  let first = me.friendlyName.split(separator: " ").first.map { $0.lowercased() } ?? ""
  return to.contains { $0.lowercased() == "input_text.<prefix>_push_\(first)" }
}
```

Use the same check for anything per-person drawn from HA data (an alerts timeline, camera event names), so the desktop
shows exactly the alerts its signed-in person would get on their phone. The helper naming convention lives in HA; put
the prefix in `config.yaml`.

## Credentials

`Credentials { url, token }` as JSON in one Keychain generic-password item (service = bundle id, account `"ha"`).
`signIn` normalises the URL (strip trailing `/`, add `http://` if missing), connects, and saves only after `auth_ok`, so
a typo never overwrites a working login. `signOut` deletes the item, cancels the socket and clears `entities`.
