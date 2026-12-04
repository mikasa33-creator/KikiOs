#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
"$ROOT/scripts/stage-sharkplay.sh" "$ROOT" "$TMP/includes"
test -x "$TMP/includes/usr/local/bin/kiki-game-assistant"
test -s "$TMP/includes/usr/share/kikios/sharkplay/game-profiles/profiles.json"
test -s "$TMP/includes/usr/share/applications/kiki-game-assistant.desktop"
for module in __init__.py __main__.py app.py hardware.py profile_manager.py scanner.py; do
  test -s "$TMP/includes/usr/share/kikios/sharkplay/lib/kiki_game_assistant/$module"
done
python3 -m py_compile "$TMP/includes/usr/share/kikios/sharkplay/lib/kiki_game_assistant/"*.py
echo "PASS: SharkPlay staging and launcher layout."
