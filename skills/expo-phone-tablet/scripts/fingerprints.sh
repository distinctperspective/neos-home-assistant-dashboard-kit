#!/usr/bin/env bash
# Print the native fingerprint (runtime) of the current source for iOS and Android, and whether each matches a
# runtime your installed apps run. Run from the app's root. Reads nothing remote.
#
#   scripts/fingerprints.sh                      # just print the hashes
#   scripts/fingerprints.sh a1b2c3d4 e5f6a7b8    # also say which known runtimes (hash prefixes) match
#
# Why: an EAS update only reaches installs whose runtime equals this hash. Editing the root .gitignore, declaring a
# package that was only linked transitively, or touching app.json / a config plugin / modules/* changes it, and the
# update then lands on no device.
set -euo pipefail

known=("$@")

hash_for() {
  npx --yes expo-updates fingerprint:generate --platform "$1" 2>/dev/null |
    node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{try{console.log(JSON.parse(s).hash)}catch{console.log("?")}})'
}

for p in ios android; do
  h=$(hash_for "$p")
  note=""
  for k in "${known[@]+"${known[@]}"}"; do
    [[ "$h" == "$k"* ]] && note="  matches $k"
  done
  [[ ${#known[@]} -gt 0 && -z "$note" ]] && note="  NO MATCH: new runtime, needs a native build"
  printf '%-8s %s%s\n' "$p" "$h" "$note"
done

# What the last local builds were made for, if they're around.
apk=android/app/build/outputs/apk/release/app-release.apk
[[ -f "$apk" ]] && printf '%-8s %s  (built APK, %s)\n' apk "$(unzip -p "$apk" assets/fingerprint 2>/dev/null || echo '?')" "$(date -r "$apk" '+%b %d %H:%M')"
app=$(find ios/build -path '*Release-iphoneos/*.app/EXUpdates.bundle/fingerprint' 2>/dev/null | head -1 || true)
[[ -n "$app" ]] && printf '%-8s %s  (built iOS app)\n' ios-app "$(cat "$app")"
exit 0
