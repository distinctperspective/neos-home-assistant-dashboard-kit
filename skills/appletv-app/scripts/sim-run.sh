#!/usr/bin/env bash
# Build the tvOS app for the simulator, install, launch with test arguments, and screenshot.
# Usage: sim-run.sh <tv project dir> <scheme> <bundle id> <simulator udid> [launch args...]
# Example: sim-run.sh tv HomeTV com.example.home.tv <udid> -tvPage 2
set -euo pipefail
dir=$1 scheme=$2 bundle=$3 sim=$4; shift 4
cd "$dir"
xcodegen -q
xcodebuild -project "$scheme.xcodeproj" -scheme "$scheme" -configuration Debug \
  -destination "generic/platform=tvOS Simulator" -derivedDataPath build build 2>&1 | grep -E "error|BUILD (SUCCEEDED|FAILED)"
app=$(ls -d build/Build/Products/Debug-appletvsimulator/*.app | head -1)
xcrun simctl boot "$sim" 2>/dev/null || true
xcrun simctl install "$sim" "$app"
xcrun simctl launch --terminate-running-process "$sim" "$bundle" "$@" >/dev/null
sleep 10   # give live video a moment to start
xcrun simctl io "$sim" screenshot "sim-$(date +%H%M%S).png"
