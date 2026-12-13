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
| Needs | A Google account. For Claude to drive it: a Stitch API key (or OAuth) and the MCP server connected. Or use it yourself in the browser | Nothing extra |
| Where the design goes | To Google's service | Stays in your Claude account, private by default |

Pick one per feature and say which. Don't mock up in the app's own code "to save time": that is building first.

### Connecting Stitch

From Stitch's own setup page (`https://stitch.google.com/docs/mcp/setup`), which is the authority if these steps
change. Stitch is a remote MCP server: it runs in Google's cloud, so it needs a key or a sign-in.

**With an API key (the easy way, and what the docs recommend for most cases):**

1. Open your Stitch Settings page, scroll to API Keys, click "Create API Key", and copy it somewhere safe.
2. Add the server to Claude Code:
   ```bash
   claude mcp add stitch --transport http https://stitch.googleapis.com/mcp \
     --header "X-Goog-Api-Key: <your key>" -s user
   ```
   `-s user` saves it to your own Claude config (`~/.claude.json`). Don't use `-s project`: that writes the key into
   the project's `.mcp.json`, where it can be committed.
3. Restart Claude Code and run `/mcp` to confirm the server is connected.

The key lasts until you delete it in Stitch Settings. Never put it in a repository, a mockup or a screenshot.

**With OAuth (only if you can't store a key on disk):** it needs the Google Cloud SDK, two `gcloud` logins, a Google
Cloud project with the Stitch API enabled, and an access token that expires about every hour and has to be pasted
into the config again each time. Follow the official page for it; for a home project the API key is the practical
choice.

### What Stitch can do through MCP

| Tool | Use it for |
| --- | --- |
| `create_project`, `list_projects`, `get_project` | One Stitch project per app or per feature |
| `generate_screen_from_text` | A new screen from a written description (`modelId`: `GEMINI_3_FLASH` for speed, `GEMINI_3_1_PRO` for quality) |
| `generate_variants` | Options A, B and C of a screen, with how many and how far they may stray |
| `edit_screens` | Changing chosen screens with a written instruction ("move the doors under the house") |
| `list_screens`, `get_screen` | Fetching what was made, to look at it and show the owner |
| `create_design_system`, `update_design_system`, `list_design_systems`, `apply_design_system` | Giving Stitch this kit's tokens once, then applying them to every screen |

How to use it here:

1. Create a project, then **create a design system from `tokens.md` first** (the dark ground, the status colors, the
   type scale, the icon set) and apply it to every screen. Why: without it each generated screen invents its own
   look, which is the drift this kit exists to prevent.
2. Describe the screen with its real content and its worst cases, and say which surface it is for and its size.
3. Ask for variants when the look is open, fetch the screens, look at them, and show the owner.
4. Edit only the option the owner picks.

In the project this kit came from, Stitch was used in the browser, not through MCP. So Stitch itself is tried here;
the MCP workflow above is the documented one, not a tested one. The owner's experience: Stitch did noticeably
better at mobile screens, Android ones in particular, than at the other surfaces.

### Using Stitch in the browser, without MCP

This works too, and needs no setup: design the screen yourself at `https://stitch.google.com`, then give Claude the
result as a screenshot or an export and say which option you picked. That counts as the approved mockup. Claude
builds from it and keeps it in the project like any other.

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
- Offers Stitch (through MCP, or the owner's own design from the browser) or an artifact, with a recommendation
  (lean to Stitch for a phone screen, Android especially, where it did best here): an artifact when the app already exists, Stitch for a new
  look.
- Says plainly when it skipped the mockup under the exception above, and why.
