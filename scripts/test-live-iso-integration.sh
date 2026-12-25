#!/bin/sh
# Static integration checks for the KikiOS Wayland-only live desktop.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

fail() { echo "FAIL: $*" >&2; exit 1; }
has() { grep -Fq -- "$2" "$1" || fail "$1 does not contain: $2"; }
line() { grep -Fqx -- "$2" "$1" || fail "$1 does not contain exact entry: $2"; }
absent() { if grep -Fqx -- "$2" "$1"; then fail "$1 must not contain package: $2"; fi; }

echo "[1/6] GRUB EFI + BIOS boot configuration"
has auto/config '--bootloaders "syslinux grub-efi"'
has config/bootloaders/grub-pc/live-theme/theme.txt 'KIKIOS  •  TIGER SHARK'
has config/bootloaders/grub-pc/live-theme/theme.txt 'selected_item_color = "#55EAF2"'
has build-kikios.sh 'GRUB_TEMPLATE_DIR="/usr/share/live/build/bootloaders/grub-pc"'
has build-kikios.sh 'cp -aL "${GRUB_TEMPLATE_DIR}/." "$LOCAL_GRUB_DIR/"'
has build-kikios.sh 'install -m 0644 "$CUSTOM_GRUB_BG" "${GRUB_THEME_DIR}/background.png"'
test -s "config/bootloaders/grub-pc/live-theme/Hiu Neon di Lautan Digital.png" || fail "GRUB artwork missing"

echo "[2/6] Plymouth animation is selected and embedded"
line config/package-lists/kiki-desktop.list.chroot plymouth
line config/package-lists/kiki-desktop.list.chroot plymouth-themes
line config/package-lists/kiki-desktop.list.chroot librsvg2-bin
has auto/config 'quiet splash'
has config/hooks/live/0200-kikios-plymouth.hook.chroot 'plymouth-set-default-theme kikios'
has config/hooks/live/0200-kikios-plymouth.hook.chroot 'update-initramfs -u -k all'
has config/includes.chroot/usr/share/plymouth/themes/kikios/kikios.script 'Plymouth.SetRefreshFunction(refresh_callback)'

echo "[3/6] Calamares launcher and runtime dependencies"
for pkg in calamares calamares-settings-debian pkexec mate-polkit squashfs-tools grub-efi-amd64-bin grub-pc-bin parted dosfstools efibootmgr btrfs-progs; do
  line config/package-lists/kiki-desktop.list.chroot "$pkg"
done
has config/includes.chroot/usr/share/kikios/calamares/usr/share/applications/calamares-install-debian.desktop 'Exec=calamares-install-debian'
has config/includes.chroot/usr/share/kikios/calamares/etc/calamares/settings.conf 'modules-search: [ local, /usr/lib/calamares/modules ]'
has config/hooks/live/0250-kikios-calamares-overlay.hook.chroot 'cp -a "${SOURCE}/etc/calamares/." /etc/calamares/'

echo "[4/6] KikiOS wallpaper and Labwc autostart"
for wallpaper in kikios-default.png kikios-gaming.png kikios-minimal.png; do
  test -s "config/includes.chroot/usr/share/backgrounds/kikios/$wallpaper" || fail "Installed wallpaper missing: $wallpaper"
done
LABWC_AUTOSTART="config/includes.chroot/etc/skel/.config/labwc/autostart"
test -x "$LABWC_AUTOSTART" || fail "Labwc autostart is not executable"
has "$LABWC_AUTOSTART" 'swaybg -m fill'
has "$LABWC_AUTOSTART" 'mako'
has "$LABWC_AUTOSTART" 'nm-applet --indicator'
has "$LABWC_AUTOSTART" '/usr/local/bin/kikios-layout-switch apply'

echo "[5/6] Wayland layout and application configuration"
for pkg in labwc waybar xwayland greetd tuigreet fuzzel swaybg mako-notifier wlogout foot xdg-desktop-portal-wlr grim slurp wl-clipboard brightnessctl dbus-daemon pipewire-audio pulseaudio-utils pavucontrol network-manager-gnome; do
  line config/package-lists/kiki-desktop.list.chroot "$pkg"
done
for pkg in xorg lightdm lightdm-gtk-greeter xfce4 xfce4-panel xfce4-whiskermenu-plugin xfce4-docklike-plugin; do
  absent config/package-lists/kiki-desktop.list.chroot "$pkg"
done
SESSION_ENTRY="config/includes.chroot/usr/share/wayland-sessions/kikios-wayland.desktop"
SESSION_LAUNCHER="config/includes.chroot/usr/local/bin/kikios-wayland-session"
LAYOUT_SWITCH="config/includes.chroot/usr/local/bin/kikios-layout-switch"
test -s "$SESSION_ENTRY" || fail "KikiOS Wayland session entry missing"
test -x "$SESSION_LAUNCHER" || fail "KikiOS Wayland session launcher is not executable"
test -x "$LAYOUT_SWITCH" || fail "KikiOS layout switcher is not executable"
has "$SESSION_ENTRY" 'Exec=/usr/local/bin/kikios-wayland-session'
has "$SESSION_ENTRY" 'TryExec=/usr/local/bin/kikios-wayland-session'
has "$SESSION_LAUNCHER" 'export XDG_SESSION_TYPE="wayland"'
has "$SESSION_LAUNCHER" 'export GDK_BACKEND="wayland,x11"'
has "$SESSION_LAUNCHER" 'exec dbus-run-session -- labwc'
has config/includes.chroot/etc/skel/.config/labwc/rc.xml '<labwc_config>'
has config/includes.chroot/etc/skel/.config/waybar/config-dock.jsonc '"modules-left"'
has config/includes.chroot/etc/skel/.config/waybar/config-panel.jsonc '"modules-left"'

echo "[6/6] greetd login configuration and boot enablement"
GREETD_CONF="config/includes.chroot/etc/greetd/config.toml"
GREETD_HOOK="config/hooks/live/0150-kikios-greetd.hook.chroot"
test -s "$GREETD_CONF" || fail "greetd configuration missing"
test -s "$GREETD_HOOK" || fail "greetd enablement hook missing"
has "$GREETD_CONF" 'vt = 7'
has "$GREETD_CONF" 'tuigreet --time'
has "$GREETD_CONF" '--sessions /usr/share/wayland-sessions'
has "$GREETD_CONF" '--cmd /usr/local/bin/kikios-wayland-session'
has "$GREETD_CONF" 'user = "_greetd"'
has "$GREETD_HOOK" '/usr/lib/systemd/system/greetd.service'
has "$GREETD_HOOK" 'graphical.target.wants/greetd.service'
has "$GREETD_HOOK" 'display-manager.service'
sh -n "$SESSION_LAUNCHER"
sh -n "$LAYOUT_SWITCH"
sh -n "$LABWC_AUTOSTART"
sh -n "$GREETD_HOOK"
sh -n config/hooks/live/0200-kikios-plymouth.hook.chroot
sh -n config/hooks/live/0250-kikios-calamares-overlay.hook.chroot

python3 - <<'PY'
import json
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ET.parse("config/includes.chroot/etc/skel/.config/labwc/rc.xml")
ET.parse("config/includes.chroot/etc/skel/.config/labwc/menu.xml")
for name in ("config-dock.jsonc", "config-panel.jsonc"):
    path = Path("config/includes.chroot/etc/skel/.config/waybar") / name
    json.loads(path.read_text(encoding="utf-8"))
config = tomllib.loads(Path("config/includes.chroot/etc/greetd/config.toml").read_text(encoding="utf-8"))
assert config["terminal"]["vt"] == 7
assert config["default_session"]["user"] == "_greetd"
assert "tuigreet" in config["default_session"]["command"]
assert "/usr/share/wayland-sessions" in config["default_session"]["command"]
print("Valid Labwc, Waybar, and greetd configuration")
PY

echo "[7/7] KikiShell command palette and About KikiOS"
for pkg in python3-gi gir1.2-gtk-3.0 gir1.2-gtk-4.0 pciutils; do
  line config/package-lists/kiki-desktop.list.chroot "$pkg"
done
test -s config/includes.chroot/usr/share/kikios/kikishell/kikishell.py || fail "KikiShell GTK4 application missing"
test -s config/includes.chroot/usr/local/bin/kikishell-hub || fail "KikiShell launcher missing"
test -s config/includes.chroot/usr/local/bin/kikios-about-system || fail "About KikiOS helper missing"
test -s config/includes.chroot/usr/share/applications/kikios-about.desktop || fail "About KikiOS desktop entry missing"
has config/includes.chroot/etc/skel/.config/labwc/rc.xml 'command="/usr/local/bin/kikishell-hub"'
has config/includes.chroot/usr/share/applications/kikios-about.desktop 'Exec=/usr/local/bin/kikios-about-system'
has config/includes.chroot/usr/share/kikios/kikishell/kikishell.py 'terminal = shutil.which("foot")'
has config/includes.chroot/usr/share/kikios/kikishell/kikishell.py '("Terminal", ["foot"])'
has config/includes.chroot/usr/share/kikios/kikishell/kikishell.py 'wlogout'
python3 -m py_compile config/includes.chroot/usr/share/kikios/kikishell/kikishell.py config/includes.chroot/usr/local/bin/kikios-about-system
sh -n config/includes.chroot/usr/local/bin/kikishell-hub
sh -n config/includes.chroot/usr/local/bin/kikios-layout-switch

echo "[8/8] KikiOS GTK4 Control Center"
test -s config/includes.chroot/usr/share/kikios/control-center/control-center.py || fail "KikiOS Control Center application missing"
test -x config/includes.chroot/usr/local/bin/kikios-control-center || fail "KikiOS Control Center launcher missing or not executable"
test -s config/includes.chroot/usr/share/applications/kikios-control-center.desktop || fail "KikiOS Control Center desktop entry missing"
has config/includes.chroot/etc/skel/.config/labwc/rc.xml 'command="kikios-control-center"'
has config/includes.chroot/etc/skel/.config/labwc/menu.xml 'command="kikios-control-center"'
has config/includes.chroot/etc/skel/.config/waybar/config-dock.jsonc 'wlr/workspaces'
has config/includes.chroot/etc/skel/.config/waybar/config-panel.jsonc 'wlr/workspaces'
has config/includes.chroot/etc/skel/.config/waybar/config-dock.jsonc 'custom/settings'
has config/includes.chroot/etc/skel/.config/waybar/config-panel.jsonc 'custom/settings'
has config/includes.chroot/usr/share/applications/kikios-control-center.desktop 'Exec=/usr/local/bin/kikios-control-center'
python3 -m py_compile config/includes.chroot/usr/share/kikios/control-center/control-center.py
sh -n config/includes.chroot/usr/local/bin/kikios-control-center

echo "PASS: KikiOS Wayland live ISO integration checks passed."
