#!/bin/sh
# Remove all known SharkPlay ISO staging paths when redistribution is not allowed.
set -eu

INCLUDES_ROOT="${1:-}"
if [ -z "$INCLUDES_ROOT" ]; then
  echo "Usage: $0 path/to/config/includes.chroot" >&2
  exit 2
fi

rm -rf -- "$INCLUDES_ROOT/usr/share/kikios/sharkplay"
rm -f -- \
  "$INCLUDES_ROOT/usr/local/bin/kiki-game-assistant" \
  "$INCLUDES_ROOT/usr/share/applications/kiki-game-assistant.desktop" \
  "$INCLUDES_ROOT/usr/share/icons/hicolor/256x256/apps/id.kikios.GameAssistant.png"

echo "SharkPlay staging paths removed."
