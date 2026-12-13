# How skills in this kit are written

Every skill in `skills/` follows these rules so the kit reads as one thing.

## Shape

```
skills/<name>/
  SKILL.md          lean: when to use, the rules, the workflow, pointers into references/
  references/*.md   the detail, loaded only when needed
  scripts/*         code that gets run as-is (helpers, build/install, queries)
```

- `SKILL.md` frontmatter: `name` (kebab-case, matches the folder) and `description` (third person: "This skill should
  be used when ..."). The description is what makes Claude pick the skill, so name the concrete tasks and words a user
  would say. Keep it to 2-4 sentences.
- `SKILL.md` under ~2,500 words. Push tables, long procedures and examples into `references/`.
- No duplicated content between skills. Point to the other skill instead ("see the `ha-backend` skill").

## Voice

- Imperative, plain English. Short sentences. No marketing.
- **Every rule carries its why**: the failure that taught it, in one line. "Never set
  `automaticallyWaitsToMinimizeStalling = false`: the player jumped to the live edge, ran out of video and froze on one
  frame." A rule without its failure gets dropped by the next person.
- Prefer "Do X" over "You might consider X".
- Code blocks only for things meant to be copied or run.

## Generic, not one house

This kit is shared, so nothing in it identifies a person or a home:

- **Never** include: tokens, passwords, API keys, webhook ids, long-lived access tokens, IP addresses, hostnames,
  MAC addresses, serial numbers, VINs, street addresses, coordinates, email addresses, people's names, pet/car names,
  phone models tied to a person, cloud project ids, device UUIDs.
- Replace real entity ids with neutral examples (`lock.front_door`, `cover.garage_door_1`, `camera.driveway`,
  `person.alex`, `sensor.<person>_phone_battery`). Where a skill needs the user's own ids, say "put them in
  `config.yaml`" (see `templates/config.example.yaml`).
- Names of products and integrations are fine (Home Assistant, UniFi Protect, go2rtc, Tesla Fleet API, Expo, EAS,
  TrueNAS, Ecobee, Aqara, Nabu Casa).
- Dates are fine when they explain when something was learned ("as of HA 2026.12").
- Copy code from the source project only after stripping the above. Shorten it to the essential pattern.

## What to keep

The valuable part is what wasn't obvious: the gotchas, the order of operations, the numbers that worked (timeouts,
segment lengths, offsets), and the things that looked right but failed. Skip anything any model already knows.
