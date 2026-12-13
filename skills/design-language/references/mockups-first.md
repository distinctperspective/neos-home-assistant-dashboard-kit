# Mockups first

**Nothing visible gets built until its mockup has been made and the owner has approved it.** This is a gate, not a
suggestion: no screen, card, component or restyle on any surface, and none of the Home Assistant work that exists
only to feed it, before the owner has looked at a mockup and said yes to one.

Why: screens built straight from a description were rebuilt again and again ("why did you change the style?", "stop
the grey", "you went way too low"). Every one of those rounds cost a build, an install and a screenshot on each
surface. The same disagreement costs a minute in a mockup.

## Use one of these two tools

| | Google Stitch | A Claude Code artifact |
| --- | --- | --- |
| What it is | Google's design tool (`https://stitch.google.com`), driven from Claude Code through its MCP server | A private web page Claude writes and publishes for you to open on any device |
| Best for | A new screen or a new look from a blank page; several directions quickly | Extending an app that exists: mockups drawn with the app's real colors, type and components; options side by side |
| Needs | A Google account, a Stitch API key, the MCP server connected | Nothing extra |
| Where the design goes | To Google's service | Stays in your Claude account, private by default |

Pick one per feature and say which. Don't mock up in the app's own code "to save time": that is building first.

### Connecting Stitch

Follow Stitch's own page, which is the authority and changes: `https://stitch.google.com/docs/mcp/setup`. As
commonly documented at the time of writing:

1. In Stitch, open your profile, then Stitch settings, then API key, and create a key.
2. Add the server to Claude Code at user scope, so the key never lands in a project:
   ```bash
   claude mcp add stitch --transport http https://stitch.googleapis.com/mcp \
     --header "X-Goog-Api-Key: <your key>" -s user
   ```
3. Restart Claude Code and run `/mcp` to confirm the server is connected.

The key is a secret: never in a repository, a mockup or a screenshot. Check the steps against the official page
before relying on them: that page renders only in a browser, so this kit could not read it directly, and Stitch was
not used in the project this kit came from (its mockups were artifacts).

### Using an artifact

Ask Claude for the mockup as an artifact. It gets a private link, opens on a phone or a TV browser as well as the
desk, and can be updated in place as you react. Build it from `tokens.md` and `components.md`, at the real size of
the surface it is for.

## What a mockup has to show

- **The real size and shape of each surface** it will appear on. A phone mockup says nothing about the TV.
- **The kit's tokens and components**, not new ones: the same colors, type, spacing and icons the apps use.
- **Real-looking content at its worst**: the longest room name, five warnings at once, no data yet, a device offline.
- **Every state that looks different**: locked and unlocked, charging and not, empty and full.
- **Two or three labelled options (A, B, C) when the look is open**; one when the owner has already said what they
  want.
- **Every surface that will show the feature**, side by side, so a difference between them is chosen, not an accident.

## Rules

1. **Look at it rendered before describing it.** Open or screenshot the mockup and check it yourself first. Why:
   dozens of replies said "I haven't seen it rendered" while the owner kept finding controls on top of the house and
   labels missing their targets.
2. **Reuse the app's real pieces.** Why: the first idle-screen mockups invented new avatar and lock styles, and the
   owner's first question was why the style had changed.
3. **When the owner picks one option, change only that one.** Why: "on C…" was applied to all three.
4. **No live data in a mockup.** Use fixed, made-up values. Why: time went into wiring real Home Assistant data into
   a throwaway page.
5. **Approval is explicit.** "A", "the second one", "yes, build that". Silence, or praise for one detail, is not a
   yes. Ask.
6. **Keep the approved mockup.** Save its link or a screenshot in the project next to the feature (a `docs/mockups/`
   folder works). After building, put the device screenshot beside it (`verify-on-device` skill).
7. **Keep the house out of shared designs.** A mockup sent to an outside service or shared with anyone uses
   stand-in names, places and pictures: no camera stills, faces, floor plans, addresses or maps of where you live.

## What doesn't need a mockup

A bug fix, a value that was wrong, or a change the owner described exactly ("make those icons larger", "left-align
the header"). Anything that adds a screen or a card, moves things around, or introduces a new look does.

## What Claude does

- Before writing any UI code, asks: is there an approved mockup for this? If not, makes one and stops for the answer.
- Offers Stitch or an artifact, with a recommendation: an artifact when the app already exists, Stitch for a new
  look.
- Says plainly when it skipped the mockup under the exception above, and why.
