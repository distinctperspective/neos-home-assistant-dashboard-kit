# Testing a tvOS app in the simulator

## Launch arguments as test switches

`simctl launch <sim> <bundle id> -tvPage 4 -tvEventsTest YES` sets `UserDefaults` for that launch. Build switches for
anything a remote or the house would trigger, gated so they do nothing unless passed:

| Switch | Does |
|---|---|
| `-tvPage N` | open on page N |
| `-tvActions YES` | quick-actions row already up |
| `-tvEventsTest YES` | raise the events row at 10 s, pick the 2nd, play it at 20 s |
| `-tvSlideTest YES` | page right, right, left, 3 s apart (record it to check transitions) |
| `-tvFakeCharging YES` | car shows charging (beam animation) |
| `-tvPipTest YES` | request picture in picture at 12 s (won't work in the simulator — PiP is unsupported there) |

## Remote presses from the Mac

```bash
osascript -e 'tell application "Simulator" to activate' -e 'delay 0.3' \
          -e 'tell application "System Events" to key code 125'   # 125 down, 126 up, 123 left, 124 right, 36 select
```

Activate before **every** press; when the Simulator isn't frontmost the keys go elsewhere and nothing tells you.
Screenshot after each press and confirm the highlight moved before reading anything into the result.

## Capturing

```bash
xcrun simctl io <sim> screenshot shot.png
xcrun simctl io <sim> recordVideo --codec h264 --force run.mp4 &   # stop with kill -INT
ffmpeg -i run.mp4 -vf "fps=6,scale=480:-1,tile=8x10" -frames:v 1 sheet.png   # contact sheet of a transition
```

Crop to the part you're checking before looking (`ffmpeg -vf crop=w:h:x:y`) — a 4K frame scaled down hides small
text. And check the whole frame before concluding something is missing: a crop once "showed" a row out of view that
was simply below the crop.

## Telling a crash from a slow launch

A screenshot right after `simctl launch --terminate-running-process` can show the tvOS home screen while the app is
still coming up. Before calling it a crash:

```bash
xcrun simctl spawn <sim> launchctl list | grep <bundle id>      # still running?
xcrun simctl spawn <sim> log show --last 3m --predicate 'process == "<app>" AND messageType == fault'
```
