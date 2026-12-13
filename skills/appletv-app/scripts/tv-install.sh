#!/usr/bin/env bash
# Release build signed with your team, install and launch on a paired Apple TV.
# Usage: tv-install.sh <tv project dir> <scheme> <bundle id> <devicectl device id>
# Find the id with `xcrun devicectl list devices` (pick the one shown as connected/available).
set -euo pipefail
dir=$1 scheme=$2 bundle=$3 device=$4
cd "$dir"
xcodegen -q
xcodebuild -project "$scheme.xcodeproj" -scheme "$scheme" -configuration Release \
  -destination "generic/platform=tvOS" -derivedDataPath build -allowProvisioningUpdates build 2>&1 | grep -E "error|BUILD (SUCCEEDED|FAILED)"
app=$(ls -d build/Build/Products/Release-appletvos/*.app | head -1)
xcrun devicectl device install app --device "$device" "$app" | grep -E "bundleID|ERROR" || true
xcrun devicectl device process launch --terminate-existing --device "$device" "$bundle" | tail -1
