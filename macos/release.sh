#!/bin/bash
# Build both Mac downloads on the Mac that holds the Developer ID Application key.
set -euo pipefail

if [[ $# -lt 3 ]]; then
  echo "Usage: MAC_SIGN_IDENTITY='Developer ID Application: …' bash macos/release.sh APP OUTPUT_DIR --keychain-profile PROFILE" >&2
  exit 2
fi
: "${MAC_SIGN_IDENTITY:?Set MAC_SIGN_IDENTITY to your Developer ID Application identity}"
source_app=$1
mkdir -p "$2"
output=$(cd "$2" && pwd)
shift 2
scripts=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d "$output/.mac-release.XXXXXXXX")
mount="$work/mounted"
app="$work/One Billion Tokens.app"
dmg="$work/OneBillionTokens-Mac.dmg"
zip="$work/OneBillionTokens-Mac.zip"

cleanup() {
  if mountpoint_device=$(stat -f %d "$mount" 2>/dev/null) && [[ "$mountpoint_device" != "$(stat -f %d "$work")" ]]; then
    hdiutil detach "$mount" || return
  fi
  rm -rf "$work"
}
trap cleanup EXIT

notarize() {
  local file=$1 id status
  shift
  xcrun notarytool submit "$file" "$@" --output-format plist > "$work/submission.plist"
  id=$(plutil -extract id raw -o - "$work/submission.plist")
  echo "Submitted $(basename "$file") to Apple ($id)"
  if ! xcrun notarytool wait "$id" "$@" --output-format plist > "$work/result.plist"; then
    xcrun notarytool log "$id" "$@" >&2 || true
    return 1
  fi
  status=$(plutil -extract status raw -o - "$work/result.plist")
  if [[ "$status" != Accepted ]]; then
    echo "Apple returned $status for $id" >&2
    xcrun notarytool log "$id" "$@" >&2 || true
    return 1
  fi
}

ditto "$source_app" "$app"
python3 "$scripts/sign_app.py" "$app" "$MAC_SIGN_IDENTITY"
ditto -c -k --keepParent "$app" "$work/game.zip"
notarize "$work/game.zip" "$@"
xcrun stapler staple "$app"
xcrun stapler validate "$app"

ditto -c -k --sequesterRsrc --keepParent "$app" "$zip"
uv run --script "$scripts/installer.py" "$app" "$dmg"
codesign --force --timestamp --identifier com.nearbycoder.onebilliontokens.dmg --sign "$MAC_SIGN_IDENTITY" "$dmg"
notarize "$dmg" "$@"
xcrun stapler staple "$dmg"
xcrun stapler validate "$dmg"
codesign --verify --strict "$dmg"
spctl --assess --type open --context context:primary-signature --verbose=2 "$dmg"

mkdir "$mount"
hdiutil attach -readonly -nobrowse -mountpoint "$mount" "$dmg"
test "$(readlink "$mount/Applications")" = /Applications
installed="$mount/One Billion Tokens.app"
codesign --verify --deep --strict --all-architectures "$installed"
xcrun stapler validate "$installed"
spctl --assess --type execute --verbose=2 "$installed"
hdiutil detach "$mount"

mv -f "$zip" "$dmg" "$output/"
echo "Mac downloads are ready in $output"
