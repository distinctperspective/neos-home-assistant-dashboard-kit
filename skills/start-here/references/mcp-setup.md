# Connecting Claude Code to Home Assistant with ha-mcp

ha-mcp (github.com/homeassistant-ai/ha-mcp) exposes ~90 tools: states, registries, integrations, automations,
scripts, helpers, dashboards, add-ons, energy, history, logs. Claude Code loads them on demand, so the large catalog
costs nothing until used. Check the project's README for the current install steps before following these; it moves
fast (as of v9.5, December 2026).

## Pick one way to run it

| Way | When | Notes |
|---|---|---|
| **HA-MCP integration** (in-process) | Home Assistant 2026.12.1+ | Settings → Marketplace → HA-MCP → Install, restart, then Settings → Devices & Services → Add Integration → **HA-MCP Server**. Adds an admin-only sidebar panel for tools and settings. |
| **ha-mcp app (add-on)** | HA OS / Supervised | Add the repository, install, start. No token to manage. |
| uvx / Docker | anything else | Needs the HA URL and a token in its environment; bind to `127.0.0.1` if Claude runs on the same machine. |

Run **one**. Two servers against one Home Assistant, or two client entries for the same server, cause connection
hangs.

## The account it acts as

Make a person just for it: Settings → People → Add person, **Allow login**, **Local access only**, **Administrator**.
Its changes then show under that name in logbooks, and a leaked credential can't be used from outside the house.
Never hand it the owner's own login.

## How clients reach it

- **Local network** access on, remote off, unless the person wants Claude away from home. The local URL looks like
  `http://<ha-ip>:<port>/private_<random>`; the random path is the credential.
- **Use the IP or local hostname**, not a public domain. A public name only works through a router port forward,
  and an open MCP port is exactly what a network scan should flag. When the forward was closed, every call through the
  public name timed out while the server was healthy on the LAN.
- Remote, if needed: the integration's webhook URL through Nabu Casa or an existing reverse proxy, preferably with
  **Home Assistant sign-in** instead of the secret URL alone.

## Add it to Claude Code

```bash
claude mcp add --transport http -s user home-assistant "http://<ha-ip>:<port>/private_<secret>"
# inventory only, nothing can be changed:
claude mcp add --transport http -s user home-assistant-readonly "http://<ha-ip>:<port>/private_<secret>/readonly"
```

Then `/mcp` in Claude Code to connect. `-s user` keeps the URL in the user's own config, out of every project repo.
The URL is a password: don't echo it, don't paste it into chat, don't commit a `.mcp.json` that contains it.

## Check it

1. `ha_get_overview(fields=["system_info"])` returns the version and time zone.
2. It also reports `ha_mcp_update`; tell the person when an update is available.
3. If calls time out: from the same machine, `nc -z <host> <port>`. Closed through the configured host but open on
   the HA IP means the client is using an address that no longer routes (see above). Fix the URL; the server is fine.
4. An MCP timeout doesn't mean Home Assistant is down. Query HA's REST API directly (`GET /api/` with a token) before
   reporting an outage. Why: the MCP tool hung while HA answered normally over REST.

## Restarts drop the session

Restarting Home Assistant (or the VM it runs in) ends the ha-mcp session, and Claude Code doesn't reconnect on its
own. Plan restarts near the end of a task, tell the person they may need to reconnect with `/mcp`, and keep a REST or
SSH fallback for anything after the restart. Why: after a VM restart that fixed Matter commissioning, every MCP call
failed until the owner reconnected by hand.
