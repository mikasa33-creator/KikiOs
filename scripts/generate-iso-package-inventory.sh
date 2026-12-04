#!/bin/sh
# Extract Debian package metadata and copyright notices from a built live ISO.
set -eu
ISO="${1:-}"
OUT="${2:-}"
if [ -z "$ISO" ] || [ ! -f "$ISO" ] || [ -z "$OUT" ]; then
  echo "Usage: $0 path/to/KikiOS.iso output-directory" >&2
  exit 2
fi
for tool in xorriso unsquashfs python3; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Install $tool first." >&2; exit 1; }
done
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
mkdir -p "$OUT"
xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$TMP/filesystem.squashfs"
unsquashfs -f -d "$TMP/rootfs" "$TMP/filesystem.squashfs" >/dev/null
python3 "$ROOT/scripts/generate-iso-package-inventory.py" "$TMP/rootfs" "$OUT"
echo "Package inventory and copyright notices written to: $OUT"
