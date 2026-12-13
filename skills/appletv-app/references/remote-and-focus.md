# Remote input and focus on tvOS

## The pager pattern

```swift
struct Pager: View {
  @State private var page = UserDefaults.standard.integer(forKey: "tvPage")   // `-tvPage N` at launch
  @State private var forward = true
  @FocusState private var focused: Bool

  var body: some View {
    // One big button so Select reaches the page; it draws nothing of its own.
    Button(action: select) { pages }
      .buttonStyle(Bare())
      .focused($focused)
      .onAppear { focused = true }
      .onMoveCommand { dir in
        switch dir {
        case .right: forward = true; page = (page + 1) % count
        case .left: forward = false; page = (page - 1 + count) % count
        default: break
        }
      }
      .onExitCommand(perform: exit)          // nil on the home page: Back leaves the app
      .onPlayPauseCommand { /* picture in picture on camera pages */ }
  }

  /// Decided when pressed, not when drawn.
  private var exit: (() -> Void)? {
    if page == 0 && !rowUp { return nil }
    return { if rowUp { rowUp = false } else if clipPlaying { stopClip() } else { page = 0 } }
  }
}

private struct Bare: ButtonStyle {
  func makeBody(configuration: Configuration) -> some View { configuration.label }
}
```

Why each piece:

- `Button` + `Bare` style: `.focusable()` alone receives moves but not Select. The style removes tvOS's focus lift and
  shadow so the page doesn't grow and glow.
- `exit` returns a closure that decides when pressed. An earlier version computed the action in `body`; a clip started
  inside a child view didn't redraw the pager, so Back went home instead of back to live.
- Returning `nil` on the home page is what lets Back exit the app normally.

## Order of cases in `onMoveCommand`

Put the contextual cases first, paging last, so a raised row captures left/right:

```swift
case .down where page == 0 && !actionsUp:      actionsUp = true
case .up where actionsUp:                      actionsUp = false
case .right where actionsUp:                   pick = min(pick + 1, last)
case .left where actionsUp:                    pick = max(pick - 1, 0)
case .down where isCameraPage && !eventsUp:    eventsUp = true
// ...
case .right: page += 1
case .left:  page -= 1
```

Watch page-number ranges when you add a page: "page >= 3 means a camera" broke the moment a Family page was added
after the cameras. Name the ranges (`isCamera`, `familyPage`) instead of comparing numbers inline.

## Things that steal or block focus

- `Map` (MapKit SwiftUI): focusable. `.disabled(true)` and `.focusable(false)`, also on small maps inside cards.
- `ScrollView` with focusable children: tvOS scrolls by focus. If the pager drives selection, keep children
  unfocusable, set `.scrollDisabled(true)` and move with `ScrollViewReader.scrollTo`.
- System alerts take focus while open; that's fine, but pause any auto-hide timers while one is open.

## Selection by id

```swift
@State private var pick: String?            // a person's id, not an index
func step(_ by: Int) {
  let list = Family.order(ha)                // the same steady order the view draws
  let at = list.firstIndex { $0.id == pick } ?? 0
  pick = list[max(0, min(list.count - 1, at + by))].id
}
```

Scroll to it whenever the pick, the order, or the available height changes:

```swift
.onChange(of: "\(pick ?? "")|\(list.map(\.id))|\(hasTripCard)", initial: true) { _, _ in
  withAnimation { proxy.scrollTo(pick, anchor: .center) }
  DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {   // after the card below finishes resizing
    withAnimation { proxy.scrollTo(pick, anchor: .center) }
  }
}
```

The second scroll exists because the card under the list changed height with an animation; scrolling once computed
against the old height and left the last row below the edge.
