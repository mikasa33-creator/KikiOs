#!/bin/sh
set -eu
ISO="${1:-}"
if [ -z "$ISO" ] || [ ! -f "$ISO" ]; then
  echo "Usage: $0 path/to/KikiOS.iso" >&2
  exit 2
fi
command -v xorriso >/dev/null 2>&1 || {
  echo "Install xorriso first." >&2
  exit 1
}
xorriso -indev "$ISO" -toc
echo
echo "ISO metadata inspected. This does not replace boot testing in a VM."
