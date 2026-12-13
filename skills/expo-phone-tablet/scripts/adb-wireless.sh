#!/usr/bin/env bash
# Connect adb to an Android phone or tablet over Wi-Fi when you don't know its current wireless-debugging port.
#
#   scripts/adb-wireless.sh <device-ip>
#
# Why: Android 11+ wireless debugging picks a new random port every time debugging restarts (toggle, reboot, Wi-Fi
# change), so yesterday's `adb connect ip:port` fails. Tries mDNS first, then scans 30000-50000 for open ports and
# tries `adb connect` on each. The device must already be paired with this computer (`adb pair ip:pairing-port`).
set -euo pipefail

ip=${1:?usage: adb-wireless.sh <device-ip>}

try() {
  local out
  out=$(adb connect "$ip:$1" 2>&1 || true)
  if [[ "$out" == *"connected to"* ]]; then
    echo "$out"
    adb devices -l | grep "$ip" || true
    exit 0
  fi
}

# 1. mDNS (works when the network passes multicast).
port=$(adb mdns services 2>/dev/null | awk -v ip="$ip" '$0 ~ /_adb-tls-connect/ && index($0, ip":") {split($NF, a, ":"); print a[2]; exit}')
[[ -n "${port:-}" ]] && try "$port"

# 2. Port scan.
if ! ping -c 1 -t 2 "$ip" >/dev/null 2>&1 && ! ping -c 1 -W 2 "$ip" >/dev/null 2>&1; then
  echo "No answer from $ip. Check it's on the same network; client isolation or two access points that don't pass" >&2
  echo "traffic between clients can block this. A USB cable always works." >&2
fi
echo "Scanning $ip:30000-50000 for the wireless-debugging port..." >&2
if command -v nmap >/dev/null; then
  ports=$(nmap -Pn -p 30000-50000 --open -T4 "$ip" 2>/dev/null | awk -F/ '/open/ {print $1}')
else
  ports=$(seq 30000 50000 | xargs -P 128 -I{} sh -c "nc -z -w 1 $ip {} >/dev/null 2>&1 && echo {}" || true)
fi
for p in $ports; do try "$p"; done

echo "No wireless-debugging port found on $ip. Is Wireless debugging on, and is this computer paired?" >&2
exit 1
