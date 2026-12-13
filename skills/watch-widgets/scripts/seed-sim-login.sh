#!/bin/zsh
# Writes a Home Assistant login into an iOS Simulator's app group, so the widgets show live data, then reboots the
# simulator (cfprefsd caches the plist; without a reboot the widget keeps reading the old, empty values).
#
# Usage: HA_TOKEN=<long-lived token> seed-sim-login.sh <sim udid> <app bundle id> <app group> <ha url>
#   e.g. HA_TOKEN=... seed-sim-login.sh <udid> com.example.home group.com.example.home http://homeassistant.local:8123
#
# The app must already be installed on the simulator (the group container exists only after that).
# The token is read from the environment and never printed.
set -euo pipefail

SIM=${1:?sim udid}
BUNDLE=${2:?app bundle id}
GROUP=${3:?app group id}
URL=${4:?home assistant url}
: "${HA_TOKEN:?set HA_TOKEN in the environment}"

# `get_app_container ... groups` prints "<group id>\t<path>" for each group the app has.
DIR=$(xcrun simctl get_app_container "$SIM" "$BUNDLE" groups | awk -F'\t' -v g="$GROUP" '$1 == g { print $2 }')
if [[ -z "$DIR" ]]; then
  echo "No container for $GROUP; is the app installed and does it have that app group?" >&2
  exit 1
fi
PREFS="$DIR/Library/Preferences/$GROUP"
mkdir -p "$DIR/Library/Preferences"

# Same keys the app writes (ha.kind / ha.url / ha.token); clear any OAuth leftovers.
for k in ha.access ha.refresh ha.expires ha.client; do defaults delete "$PREFS" "$k" 2>/dev/null || true; done
defaults write "$PREFS" ha.kind -string token
defaults write "$PREFS" ha.url -string "$URL"
defaults write "$PREFS" ha.token -string "$HA_TOKEN"

xcrun simctl shutdown "$SIM" 2>/dev/null || true
xcrun simctl boot "$SIM"
open -a Simulator
echo "Seeded $GROUP on $SIM and rebooted it."
