#!/bin/sh
set -eu

ISO="${1:-}"
if [ -z "$ISO" ] || [ ! -f "$ISO" ]; then
  echo "Usage: $0 path/to/KikiOS.iso" >&2
  exit 2
fi

for tool in xorriso grub-file unsquashfs; do
  command -v "$tool" >/dev/null 2>&1 || {
    echo "Install $tool first." >&2
    exit 1
  }
done

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT HUP INT TERM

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
  echo "ERROR: UEFI/GRUB boot entry is missing." >&2
  exit 1
fi

echo
echo "Reading the kernel and initrd paths from the ISO GRUB menu..."
xorriso -osirrox on -indev "$ISO" \
  -extract /boot/grub/grub.cfg "$TMP_DIR/grub.cfg"

KERNEL_PATH="$(sed -nE 's/^[[:space:]]*linux[[:space:]]+([^[:space:]]+).*/\1/p' "$TMP_DIR/grub.cfg" | head -n 1)"
INITRD_PATH="$(sed -nE 's/^[[:space:]]*initrd[[:space:]]+([^[:space:]]+).*/\1/p' "$TMP_DIR/grub.cfg" | head -n 1)"

case "$KERNEL_PATH" in
  /live/vmlinuz*) ;;
  *)
    echo "ERROR: GRUB does not reference an expected /live/vmlinuz kernel path: $KERNEL_PATH" >&2
    exit 1
    ;;
esac

case "$INITRD_PATH" in
  /live/initrd.img*) ;;
  *)
    echo "ERROR: GRUB does not reference an expected /live/initrd.img path: $INITRD_PATH" >&2
    exit 1
    ;;
esac

KERNEL_FILE="$TMP_DIR/kernel"
INITRD_FILE="$TMP_DIR/initrd"

xorriso -osirrox on -indev "$ISO" -extract "$KERNEL_PATH" "$KERNEL_FILE"
xorriso -osirrox on -indev "$ISO" -extract "$INITRD_PATH" "$INITRD_FILE"

if [ ! -s "$KERNEL_FILE" ]; then
  echo "ERROR: Kernel extracted from $KERNEL_PATH is empty." >&2
  exit 1
fi

if [ ! -s "$INITRD_FILE" ]; then
  echo "ERROR: Initrd extracted from $INITRD_PATH is empty." >&2
  exit 1
fi

echo
echo "Validating Linux x86 kernel boot protocol..."
if ! grub-file --is-x86-linux "$KERNEL_FILE"; then
  echo "ERROR: GRUB does not recognize $KERNEL_PATH as an x86 Linux kernel." >&2
  echo "Kernel file details:"
  if command -v file >/dev/null 2>&1; then
    file "$KERNEL_FILE" || true
  fi
  od -An -tx1 -N32 "$KERNEL_FILE" || true
  echo "The ISO must not be published until the kernel image is corrected." >&2
  exit 1
fi

echo
echo "Inspecting the live root filesystem payload..."
SQUASHFS_PATH="/live/filesystem.squashfs"
SQUASHFS_FILE="$TMP_DIR/filesystem.squashfs"
xorriso -osirrox on -indev "$ISO" -extract "$SQUASHFS_PATH" "$SQUASHFS_FILE"

if [ ! -s "$SQUASHFS_FILE" ]; then
  echo "ERROR: $SQUASHFS_PATH is missing or empty." >&2
  exit 1
fi

ROOTFS_LIST="$TMP_DIR/rootfs-files.txt"
if ! unsquashfs -ll "$SQUASHFS_FILE" > "$ROOTFS_LIST"; then
  echo "ERROR: The live filesystem.squashfs cannot be read by unsquashfs." >&2
  exit 1
fi

require_rootfs_path() {
  relative_path="$1"
  if ! grep -Fq "squashfs-root/$relative_path" "$ROOTFS_LIST"; then
    echo "ERROR: Required KikiOS payload is missing from filesystem.squashfs: /$relative_path" >&2
    exit 1
  fi
  echo "  OK /$relative_path"
}

echo "Checking essential KikiOS Wayland desktop and installer payloads..."
require_rootfs_path "usr/share/backgrounds/kikios/kikios-default.png"
require_rootfs_path "usr/share/pixmaps/kikios-logo.png"
require_rootfs_path "usr/share/plymouth/themes/kikios/kikios.script"
require_rootfs_path "etc/calamares/settings.conf"
require_rootfs_path "usr/share/applications/calamares-install-debian.desktop"
require_rootfs_path "usr/local/bin/kiki-game-assistant"
require_rootfs_path "usr/share/kikios/sharkplay/lib/kiki_game_assistant/__main__.py"
require_rootfs_path "etc/greetd/config.toml"
require_rootfs_path "usr/sbin/greetd"
require_rootfs_path "usr/bin/tuigreet"
require_rootfs_path "usr/lib/systemd/system/greetd.service"
require_rootfs_path "etc/systemd/system/graphical.target.wants/greetd.service"
require_rootfs_path "etc/systemd/system/display-manager.service"
require_rootfs_path "usr/share/wayland-sessions/kikios-wayland.desktop"
require_rootfs_path "etc/skel/.config/labwc/autostart"
require_rootfs_path "etc/skel/.config/waybar/style-dock.css"
require_rootfs_path "etc/skel/.config/waybar/style-panel.css"
require_rootfs_path "usr/local/bin/kikios-wayland-session"
require_rootfs_path "usr/local/bin/kikios-layout-switch"
require_rootfs_path "usr/local/bin/kikishell-hub"
require_rootfs_path "usr/local/bin/kikios-about-system"
require_rootfs_path "usr/share/kikios/kikishell/kikishell.py"
require_rootfs_path "usr/local/bin/kikios-control-center"
require_rootfs_path "usr/share/kikios/control-center/control-center.py"
require_rootfs_path "usr/share/applications/kikios-control-center.desktop"
require_rootfs_path "usr/share/applications/kikios-about.desktop"
reject_rootfs_path() {
  relative_path="$1"
  if grep -Fq "squashfs-root/$relative_path" "$ROOTFS_LIST"; then
    echo "ERROR: Legacy X11 desktop payload must not be present: /$relative_path" >&2
    exit 1
  fi
  echo "  OK absent /$relative_path"
}
reject_rootfs_path "usr/lib/xorg/Xorg"
reject_rootfs_path "usr/sbin/lightdm"
reject_rootfs_path "usr/bin/xfce4-session"
reject_rootfs_path "usr/bin/xfce4-panel"
reject_rootfs_path "usr/bin/conky"
require_rootfs_path "etc/skel/.config/labwc/rc.xml"
require_rootfs_path "etc/skel/.config/waybar/config-dock.jsonc"
require_rootfs_path "etc/skel/.config/waybar/config-panel.jsonc"

echo
echo "PASS: ISO has BIOS and UEFI boot entries, a valid Linux kernel, a non-empty initrd, a readable SquashFS root, and the required KikiOS desktop/installer payloads."
echo "Note: structural checks do not replace real BIOS/UEFI boot, desktop-session, or installer tests."
