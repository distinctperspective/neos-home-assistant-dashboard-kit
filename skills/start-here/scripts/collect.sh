#!/usr/bin/env bash
# Read-only snapshot of a running Home Assistant, for analyze.py. Sends only `get`/`list` commands.
#
# Two ways in:
#   collect.sh ssh <ssh-target>      through the Advanced SSH & Web Terminal add-on (uses its SUPERVISOR_TOKEN)
#   collect.sh url <ws-url>          from this machine, e.g. ws://homeassistant.local:8123/api/websocket,
#                                    with a long-lived token in HA_TOKEN (never pass it on the command line)
#
# Writes ~/.ha-dashboard-kit/inventory.raw.jsonl (outside any repo: it lists your devices and entity ids).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
ws="$here/../../ha-backend/scripts/ha_ws.py"
out_dir="${HA_KIT_DIR:-$HOME/.ha-dashboard-kit}"
mkdir -p "$out_dir"
chmod 700 "$out_dir"
out="$out_dir/inventory.raw.jsonl"

msgs=(
  '{"type":"get_config"}'
  '{"type":"get_states"}'
  '{"type":"config_entries/get"}'
  '{"type":"config/device_registry/list"}'
  '{"type":"config/entity_registry/list"}'
  '{"type":"config/area_registry/list"}'
  '{"type":"config/floor_registry/list"}'
  '{"type":"energy/get_prefs"}'
  '{"type":"hacs/repositories/list"}'
  '{"type":"marketplace/repositories/list"}'
)

case "${1:-}" in
  ssh)
    [ -n "${2:-}" ] || { echo "usage: collect.sh ssh <ssh-target>" >&2; exit 2; }
    # The helper runs on HA from stdin; nothing is copied there. Failed calls (no HACS, not admin) are recorded, not fatal.
    # ssh joins its arguments into one remote shell line, which strips JSON's quotes: quote each one for that shell.
    remote="python3 -"
    for m in "${msgs[@]}"; do remote+=" $(printf '%q' "$m")"; done
    ssh "$2" "$remote" < "$ws" > "$out" || true
    # Add-ons come from the Supervisor's REST API: the SSH add-on's token can't list them over Core's websocket.
    ssh "$2" 'curl -s -H "Authorization: Bearer $SUPERVISOR_TOKEN" http://supervisor/addons' \
      | python3 -c 'import json,sys
try: d=json.load(sys.stdin)["data"]; print(json.dumps({"type":"supervisor/addons","result":{"addons":[{"slug":a["slug"],"name":a["name"],"state":a.get("state")} for a in d["addons"]]}}))
except Exception as e: print(json.dumps({"type":"supervisor/addons","error":str(e)}))' >> "$out" || true
    ;;
  url)
    [ -n "${2:-}" ] || { echo "usage: HA_TOKEN=... collect.sh url <ws-url>" >&2; exit 2; }
    [ -n "${HA_TOKEN:-}" ] || { echo "set HA_TOKEN to a long-lived access token first" >&2; exit 2; }
    # Admin tokens can list add-ons through Core's websocket.
    HA_WS_URL="$2" python3 "$ws" "${msgs[@]}" '{"type":"supervisor/api","endpoint":"/addons","method":"get"}' > "$out" || true
    ;;
  *)
    echo "usage: collect.sh ssh <ssh-target> | collect.sh url <ws-url>" >&2
    exit 2
    ;;
esac

lines=$(grep -c . "$out" || true)
[ "$lines" -ge 2 ] || { echo "Couldn't read Home Assistant (got $lines answers). Check the address and token." >&2; exit 1; }
chmod 600 "$out"
echo "Saved $lines answers to $out"
