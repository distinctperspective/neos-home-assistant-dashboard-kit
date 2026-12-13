#!/usr/bin/env bash
# Blocks a commit that would publish anything identifying or secret. Run by the git pre-commit hook (scripts/install-hooks.sh)
# and before any push. Generic patterns live here; words specific to one house (people, places, device names) live in
# .scrub-denylist, one per line, which is git-ignored so the list itself is never published.
set -u
cd "$(git rev-parse --show-toplevel)"
files=$(git ls-files -co --exclude-standard | grep -v -E '^(scripts/scrub-check\.sh|\.scrub-denylist)$')
fail=0
check() { # label, extended regex, [grep flags]
  local hits
  # 127.0.0.1 and 0.0.0.0 are "this machine" / "any address", never someone's network.
  hits=$(echo "$files" | xargs grep -n -E ${3:-} "$2" 2>/dev/null | grep -v 'scrub-ok' \
    | { if [ "$1" = "IPv4 address" ]; then grep -v -E '(^|[^0-9])(127\.0\.0\.1|0\.0\.0\.0)([^0-9]|$)'; else cat; fi; } | head -20)
  if [ -n "$hits" ]; then echo "✗ $1:"; echo "$hits" | sed 's/^/    /'; fail=1; fi
}
# Not a version pin like ==4.10.0.84 (preceded by = . - or a letter).
check "IPv4 address" '(^|[^=.0-9A-Za-z-])(1[0-9]{0,2}|2[0-4][0-9]|25[0-5]|[2-9][0-9]?)\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}([^.0-9]|$)'
check "JWT / long-lived HA token" 'eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}'
check "API key / secret-looking string" '(gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|sk-[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})'
check "password/token assignment with a value" '(password|passwd|token|secret|api_key)["'"'"' ]*[:=] *["'"'"'][^"'"'"'<>{}$ ]{8,}' -i
check "email address" '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
check "Tesla VIN" '\b[5LX7][A-HJ-NPR-Z0-9]{16}\b'
check "MAC address" '\b([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b'
check "UUID (device / project id)" '\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b'
check "Nabu Casa / DuckDNS address" '[a-z0-9]{20,}\.ui\.nabu\.casa|\.duckdns\.org'
# Images: read their text (macOS Vision) and check it like any other file. A screenshot leaked provider names, device
# names, a room named after a child and a gateway address that no text check could see.
images=$(git ls-files -co --exclude-standard | grep -i -E '\.(png|jpe?g|webp|gif)$' || true)
if [ -n "$images" ]; then
  if command -v swift >/dev/null 2>&1 && [ "$(uname)" = "Darwin" ]; then
    ocr=$(mktemp -t scrub-ocr); echo "$images" | tr '\n' '\0' | xargs -0 swift scripts/ocr-images.swift > "$ocr" 2>/dev/null
    files="$files
$ocr"
    echo "(read the text in $(echo "$images" | grep -c .) image(s); lines below from $(basename "$ocr") are image text)"
    echo "! images also need a look by eye: OCR can't tell whether a MAP shows a real neighborhood"
  else
    echo "✗ $(echo "$images" | grep -c .) image(s) can't be checked here (needs macOS + swift). Check them on a Mac before committing."; fail=1
  fi
fi
if [ -f .scrub-denylist ]; then
  while IFS= read -r w; do
    [ -z "$w" ] && continue; case "$w" in \#*) continue;; esac
    check "house-specific word" "$w" -i
  done < .scrub-denylist
else
  echo "! no .scrub-denylist: add your people, places, car, device and house names (one per line) so they're checked too"
fi
[ $fail -eq 0 ] && echo "✓ nothing identifying or secret found" || { echo "Fix these (or mark a deliberate generic example with the word scrub-ok on that line)."; exit 1; }
