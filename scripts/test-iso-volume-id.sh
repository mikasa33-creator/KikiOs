#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
one="$(sh "$ROOT/scripts/iso-volume-id.sh" 1.0.0 38-A1)"
two="$(sh "$ROOT/scripts/iso-volume-id.sh" 1.0.0 39-A1)"
three="$(sh "$ROOT/scripts/iso-volume-id.sh" 1.0.1 38-A1)"
for value in "$one" "$two" "$three"; do
  [ "${#value}" -le 32 ]
  case "$value" in *[!A-Z0-9_]*) echo "Invalid volume ID: $value" >&2; exit 1;; esac
done
[ "$one" != "$two" ]
[ "$one" != "$three" ]
if sh "$ROOT/scripts/iso-volume-id.sh" "" 1 >/dev/null 2>&1; then
  echo "Empty version should fail." >&2
  exit 1
fi
echo "PASS: ISO volume IDs stay within 32 characters and distinguish build identities."
