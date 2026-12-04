#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
LICENSE="$ROOT/products/game-assistant/LICENSE"
if grep -Fq 'KIKIOS-ISO-REDISTRIBUTION: ALLOWED' "$LICENSE"; then
  "$ROOT/scripts/stage-sharkplay.sh" "$ROOT" "$TMP/includes"
  test -x "$TMP/includes/usr/local/bin/kiki-game-assistant"
  test -s "$TMP/includes/usr/share/kikios/sharkplay/game-profiles/profiles.json"
  test -s "$TMP/includes/usr/share/applications/kiki-game-assistant.desktop"
  for module in __init__.py __main__.py app.py hardware.py profile_manager.py scanner.py; do
    test -s "$TMP/includes/usr/share/kikios/sharkplay/lib/kiki_game_assistant/$module"
  done
  python3 -m py_compile "$TMP/includes/usr/share/kikios/sharkplay/lib/kiki_game_assistant/"*.py
  echo "PASS: SharkPlay staging is permitted by its explicit redistribution marker."
else
  if "$ROOT/scripts/stage-sharkplay.sh" "$ROOT" "$TMP/includes"; then
    echo "ERROR: SharkPlay staging unexpectedly succeeded without redistribution permission." >&2
    exit 1
  fi
  echo "PASS: SharkPlay ISO staging is blocked under the current evaluation license."
fi
