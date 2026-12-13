# Guarded controls: locks, garages, car doors

The rule on every surface: anything that makes the house less secure (unlock, open a garage, open a car's frunk, turn
a car's climate on or off) takes a deliberate second step. Securing (lock, close) may be one step where the surface
allows. How the second step looks differs per surface:

| Surface | Unlock / open | Lock / close |
| --- | --- | --- |
| Phone app | slide to confirm | slide to confirm |
| iOS widget | tap to arm, tap again (Face ID if locked) | same two taps |
| iOS / watch Control Center | opens the app at that door's slide | same |
| Watch app | slide screen, never a single tap | slide screen |
| Shortcuts / Siri / Action button | `requestConfirmation` dialog | runs at once |

## Widget: two taps plus Face ID

```swift
enum Arm {
  static let window: TimeInterval = 10
  static func current() -> String? {
    guard let t = d.string(forKey: "widget.armed"),
          now - d.double(forKey: "widget.armedAt") < window else { return nil }
    return t
  }
  static var justArmed: Bool { current() != nil && now - d.double(forKey: "widget.armedAt") < 2 }
  static var expires: Date { Date(timeIntervalSince1970: d.double(forKey: "widget.armedAt") + window) }
  static func disarm() { d.removeObject(forKey: "widget.armed") }
}

struct ArmIntent: AppIntent {                       // first tap
  static var title: LocalizedStringResource = "Arm"
  @Parameter(title: "Target") var target: String
  init() {}
  init(target: String) { self.target = target }
  func perform() async throws -> some IntentResult {
    Arm.d.set(target, forKey: "widget.armed"); Arm.d.set(Date().timeIntervalSince1970, forKey: "widget.armedAt")
    return .result()
  }
}

struct ConfirmIntent: AppIntent {                   // second tap
  static var title: LocalizedStringResource = "Confirm"
  static var authenticationPolicy: IntentAuthenticationPolicy = .requiresAuthentication
  @Parameter(title: "Target") var target: String
  @Parameter(title: "Open") var open: Bool
  init() {}
  init(target: String, open: Bool) { self.target = target; self.open = open }
  func perform() async throws -> some IntentResult {
    guard Arm.current() == target else { return .result() }   // expired or another control: do nothing
    Arm.disarm()
    Arm.expect(entity(target), opening: open)
    _ = await HA.call(/* lock.unlock / cover.open_cover / ... */)
    return .result()
  }
}
```

The view wraps each guarded control:

```swift
if snap.armed == target {
  Button(intent: ConfirmIntent(target: target, open: opening)) {
    label().hidden().overlay { RoundedRectangle(cornerRadius: 12).fill(T.alert)
      .overlay(Text("Tap to \(verb)")) }               // same size as the normal control, so nothing jumps
  }.accessibilityLabel("Tap again to \(verb)")
} else {
  Button(intent: ArmIntent(target: target)) { label() }
}
```

- The action is decided from the current state ("secure" = locked/closed → the action opens). The verb on the armed
  control says exactly what the next tap does.
- `requiresAuthentication` makes iOS ask for Face ID or the passcode when the phone is locked; on an unlocked phone the
  second tap runs straight away. That's why the first tap exists: a pocket tap can't unlock anything.
- The timeline provider draws the armed state at once (no network) and schedules a second entry at `Arm.expires`, so
  the red "Tap to …" disappears on its own after 10 s.

## Control Center (iOS 18, watchOS 26)

Controls can't confirm, so door controls open the app at the slide instead:

```swift
@available(iOS 18.0, *)
struct OpenDoorControlIntent: AppIntent {           // in targets/widgets/_shared/ so the app has it too
  static var title: LocalizedStringResource = "Open Door Controls"
  static var openAppWhenRun = true
  static var isDiscoverable = false
  @Parameter(title: "Door") var target: String
  init() {}
  init(target: String) { self.target = target }
  @MainActor func perform() async throws -> some IntentResult & OpensIntent {
    .result(opensIntent: OpenURLIntent(URL(string: "home:///?confirm=\(target)")!))
  }
}
```

The app's home screen reads `confirm` from the route params and opens that door's slide. Because `openAppWhenRun`
runs the intent in the app process, the intent type must be compiled into the app: put it in `_shared/`. On the
watch, the complications target's intent writes `watch.openTarget` into the app group, and the watch app's own copy of
the same intent (same name and parameter) sets the navigation path; the app also reads `watch.openTarget` (valid for
30 s) when it comes forward.

Lights and scenes run straight from the control with no confirmation.

## Watch app

- Home list: each door shows its state; tapping opens a full-screen slide-to-confirm for that door. Never act on the
  list tap itself.
- After a call, keep the asked-for state as pending and re-fetch at 2, 5, 10 and 20 s; locks and garage doors take
  several seconds and the first fetch usually shows the old state.
- Whole-room light buttons can act at once.

## Shortcuts and Siri

```swift
struct UnlockFrontDoorIntent: AppIntent {
  static var title: LocalizedStringResource = "Unlock Front Door"
  @MainActor func perform() async throws -> some IntentResult & ProvidesDialog {
    try await requestConfirmation(result: .result(dialog: "Unlock the front door?"),
      confirmationActionName: .custom(acceptLabel: "Unlock", acceptAlternatives: [], denyLabel: "Cancel", denyAlternatives: []))
    try await run("lock", "unlock", ["entity_id": Config.frontDoor])
    return .result(dialog: "Unlocking the front door.")
  }
}
```

- Use an `AppEnum` parameter for "which garage", so one intent covers both and Siri can ask.
- Throw an error with a readable message when HA can't be reached ("Open the app on your iPhone if the watch isn't
  signed in"); a bare failure gives Siri nothing to say.
- `AppShortcutsProvider` phrases must include `\(.applicationName)`.
- Ship the same intents in the iPhone intents extension and the watch app with identical names, so they sync to the
  watch and can sit on the Ultra's Action button.
