#!/bin/sh
# Stage the read-only SharkPlay application into live-build's chroot includes.
set -eu
REPO_ROOT="${1:-$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)}"
INCLUDES_ROOT="${2:-$REPO_ROOT/config/includes.chroot}"
SOURCE="$REPO_ROOT/products/game-assistant/src/kiki_game_assistant"
PROFILE="$REPO_ROOT/products/game-assistant/data/game-profiles/profiles.json"
DESKTOP="$REPO_ROOT/products/game-assistant/data/kiki-game-assistant.desktop"
LOGO="$REPO_ROOT/branding/logo/610ce4fe-8aca-4b2a-9631-802557469274.png"
LICENSE_FILE="$REPO_ROOT/products/game-assistant/LICENSE"
if ! grep -Fq "KIKIOS-ISO-REDISTRIBUTION: ALLOWED" "$LICENSE_FILE"; then
  echo "Refusing to stage SharkPlay: its current license does not explicitly permit ISO redistribution." >&2
  exit 3
fi
DEST="$INCLUDES_ROOT/usr/share/kikios/sharkplay/lib/kiki_game_assistant"
[ -d "$SOURCE" ] || { echo "SharkPlay source package not found: $SOURCE" >&2; exit 1; }
[ -s "$PROFILE" ] || { echo "SharkPlay profile catalog missing: $PROFILE" >&2; exit 1; }
[ -s "$DESKTOP" ] || { echo "SharkPlay desktop entry missing: $DESKTOP" >&2; exit 1; }
[ -s "$LOGO" ] || { echo "KikiOS brand logo missing: $LOGO" >&2; exit 1; }
rm -rf "$DEST"
install -d "$DEST" "$INCLUDES_ROOT/usr/share/kikios/sharkplay/game-profiles" "$INCLUDES_ROOT/usr/local/bin" "$INCLUDES_ROOT/usr/share/applications" "$INCLUDES_ROOT/usr/share/icons/hicolor/256x256/apps"
find "$SOURCE" -maxdepth 1 -type f -name '*.py' -exec install -m 0644 {} "$DEST/" \;
install -m 0644 "$PROFILE" "$INCLUDES_ROOT/usr/share/kikios/sharkplay/game-profiles/profiles.json"
install -m 0644 "$DESKTOP" "$INCLUDES_ROOT/usr/share/applications/kiki-game-assistant.desktop"
# GTK applications resolve their window icon through the application ID.
ICON_256="$REPO_ROOT/branding/logo/kikios-icon-256.png"
if [ -s "$ICON_256" ]; then
  install -m 0644 "$ICON_256" "$INCLUDES_ROOT/usr/share/icons/hicolor/256x256/apps/id.kikios.GameAssistant.png"
else
  install -m 0644 "$LOGO" "$INCLUDES_ROOT/usr/share/icons/hicolor/256x256/apps/id.kikios.GameAssistant.png"
fi
cat > "$INCLUDES_ROOT/usr/local/bin/kiki-game-assistant" <<'LAUNCHER'
#!/bin/sh
export PYTHONPATH="/usr/share/kikios/sharkplay/lib${PYTHONPATH:+:$PYTHONPATH}"
exec /usr/bin/python3 -m kiki_game_assistant "$@"
LAUNCHER
chmod 0755 "$INCLUDES_ROOT/usr/local/bin/kiki-game-assistant"
echo "SharkPlay staged: Python package, desktop entry, shark application icon, and offline profile catalog."
