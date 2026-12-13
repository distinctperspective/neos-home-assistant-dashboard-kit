# Security

## Reporting a problem

If you find something in this kit that could expose someone's home — a skill that leads Claude to open a port, print a
credential, weaken an account, or skip a confirmation on a lock or garage door — please report it privately to the
repository owner through GitHub rather than in a public issue. Include the skill, the file and what could go wrong.

## If you leaked something

- **MCP URL:** delete the HA-MCP Server entry (or regenerate its secret) in Home Assistant, then re-add it to Claude
  Code with the new URL.
- **Long-lived access token:** your Home Assistant profile → Security → delete the token, create a new one.
- **A committed secret:** rotate it first (it is compromised the moment it was pushed), then remove it from history.

## Built-in protections in this repository

- `scripts/scrub-check.sh` runs before every commit (`scripts/install-hooks.sh`) and blocks IPs, tokens, API keys,
  passwords with values, emails, VINs, MAC addresses, UUIDs, Nabu Casa addresses and the words in your git-ignored
  `.scrub-denylist`.
- Skills store secrets only in git-ignored files or the keychain, and write inventories outside any repository.
