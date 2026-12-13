#!/bin/zsh
# Builds <App>.app from the Swift package into build/, optionally installs it to /Applications.
# Usage: ./build.sh [--install]
# Copy next to Package.swift with fixed-uuid.py, then fill in the values below from config.yaml.
set -euo pipefail
cd "$(dirname "$0")"

TARGET=HomeMac                      # the executableTarget name in Package.swift
EXEC=Home                           # the executable name inside the bundle; also what pkill matches
APP_NAME=Home                       # what Finder and the Dock show
BUNDLE_ID=com.example.home.mac      # Keychain, UserDefaults and notification permission hang off this
FIXED_UUID=00000000-0000-0000-0000-000000000000   # `uuidgen` once per app, then never change it (scrub-ok: placeholder)
SIGN_IDENTITY="Apple Development"   # or the full identity name from `security find-identity -v -p codesigning`

swift build -c release
BIN=$(swift build -c release --show-bin-path)
APP="build/$APP_NAME.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$BIN/$TARGET" "$APP/Contents/MacOS/$EXEC"
# Same UUID every build so the Local Network permission survives rebuilds. Must run before codesign.
./fixed-uuid.py "$APP/Contents/MacOS/$EXEC" "$FIXED_UUID"

cp Sources/$TARGET/Resources/* "$APP/Contents/Resources/"

cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>$APP_NAME</string>
  <key>CFBundleDisplayName</key><string>$APP_NAME</string>
  <key>CFBundleIdentifier</key><string>$BUNDLE_ID</string>
  <key>CFBundleExecutable</key><string>$EXEC</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>0.1</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>LSMinimumSystemVersion</key><string>14.0</string>
  <key>NSUserActivityTypes</key><array><string>INSendMessageIntent</string></array>
  <key>NSMicrophoneUsageDescription</key><string>$APP_NAME uses the microphone while you hold Talk, to speak through the doorbell.</string>
  <key>NSLocalNetworkUsageDescription</key><string>$APP_NAME talks to Home Assistant on your home network.</string>
  <key>NSAppTransportSecurity</key>
  <dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict>
</plist>
PLIST

# Communication notifications (alerts with a person's photo) need a development profile for this bundle id.
# Without one the app still builds and runs; alerts just show without the photo.
SIGN=(--force --deep -s "$SIGN_IDENTITY")
if [[ -f signing/app.provisionprofile ]]; then
  cp signing/app.provisionprofile "$APP/Contents/embedded.provisionprofile"
  SIGN+=(--entitlements signing/App.entitlements)
fi
codesign "${SIGN[@]}" "$APP"
echo "Built $APP"

if [[ "${1:-}" == "--install" ]]; then
  # The running copy keeps the old code until it quits.
  pkill -x "$EXEC" 2>/dev/null || true
  rm -rf "/Applications/$APP_NAME.app"
  cp -R "$APP" /Applications/
  open "/Applications/$APP_NAME.app"
  echo "Installed and opened /Applications/$APP_NAME.app"
fi
