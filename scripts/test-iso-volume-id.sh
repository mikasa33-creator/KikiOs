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
long="$(sh "$ROOT/scripts/iso-volume-id.sh" 12345678901234567890.0.0 12345678901234567890-attempt-123)"
long_other="$(sh "$ROOT/scripts/iso-volume-id.sh" 12345678901234567890.0.0 12345678901234567890-attempt-124)"
[ "${#long}" -eq 32 ]
[ "${#long_other}" -eq 32 ]
[ "$long" != "$long_other" ]
if sh "$ROOT/scripts/iso-volume-id.sh" "" 1 >/dev/null 2>&1; then
  echo "Empty version should fail." >&2
  exit 1
fi
echo "PASS: ISO volume IDs stay within 32 characters and distinguish build identities."
