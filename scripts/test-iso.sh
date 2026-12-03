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

echo "Inspecting ISO metadata..."
xorriso -indev "$ISO" -toc

echo
echo "Inspecting El Torito boot catalog..."
REPORT="$(xorriso -indev "$ISO" -report_el_torito as_mkisofs 2>&1)" || {
  printf '%s\n' "$REPORT" >&2
  echo "Unable to read the ISO boot catalog." >&2
  exit 1
}
printf '%s\n' "$REPORT"

if ! printf '%s\n' "$REPORT" | grep -Eq '(^|[[:space:]])-b[[:space:]]'; then
  echo "ERROR: BIOS/ISOLINUX boot entry is missing." >&2
  exit 1
fi

if ! printf '%s\n' "$REPORT" | grep -Eq '(^|[[:space:]])-e[[:space:]]'; then
  echo "ERROR: UEFI/GRUB boot entry is missing. Rebuild with syslinux and grub-efi enabled." >&2
  exit 1
fi

echo
echo "PASS: ISO contains both BIOS and UEFI El Torito boot entries."
echo "Note: this structural check does not replace a real BIOS/UEFI boot test."
