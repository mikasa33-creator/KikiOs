#!/bin/sh
# Static integration checks for KikiOS live ISO boot, installer, and desktop assets.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

fail() { echo "FAIL: $*" >&2; exit 1; }
has() { grep -Fq -- "$2" "$1" || fail "$1 does not contain: $2"; }
line() { grep -Fqx -- "$2" "$1" || fail "$1 does not contain exact entry: $2"; }

echo "[1/6] GRUB EFI + BIOS boot configuration"
has auto/config '--bootloaders "syslinux grub-efi"'
has config/bootloaders/grub-pc/live-theme/theme.txt 'KIKIOS  •  TIGER SHARK'
has config/bootloaders/grub-pc/live-theme/theme.txt 'selected_item_color = "#55EAF2"'
has build-kikios.sh 'GRUB_TEMPLATE_DIR="/usr/share/live/build/bootloaders/grub-pc"'
has build-kikios.sh 'cp -aL "${GRUB_TEMPLATE_DIR}/." "$LOCAL_GRUB_DIR/"'
has build-kikios.sh 'install -m 0644 "$CUSTOM_GRUB_BG" "${GRUB_THEME_DIR}/background.png"'
has build-kikios.sh 'log INFO "Tema GRUB KikiOS Tiger Shark Cyan siap digunakan."'
test -s "config/bootloaders/grub-pc/live-theme/Hiu Neon di Lautan Digital.png" || fail "GRUB artwork missing"
# BIOS uses Syslinux/ISOLINUX; keep its own template override present and validated.
has build-kikios.sh 'LOCAL_ISOLINUX_DIR="${SCRIPT_DIR}/config/bootloaders/isolinux"'
has build-kikios.sh 'cp -aL "${LIVE_ISOLINUX_DIR}/." "$LOCAL_ISOLINUX_DIR/"'
has build-kikios.sh 'log INFO "Local override aktif: config/bootloaders/isolinux"'

echo "[2/6] Plymouth animation is selected and embedded"
line config/package-lists/kiki-desktop.list.chroot plymouth
line config/package-lists/kiki-desktop.list.chroot plymouth-themes
line config/package-lists/kiki-desktop.list.chroot librsvg2-bin
has auto/config 'quiet splash'
has config/hooks/live/0200-kikios-plymouth.hook.chroot 'plymouth-set-default-theme kikios'
has config/hooks/live/0200-kikios-plymouth.hook.chroot 'update-initramfs -u -k all'
has config/hooks/live/0200-kikios-plymouth.hook.chroot 'lsinitramfs'
has config/hooks/live/0200-kikios-plymouth.hook.chroot 'usr/share/plymouth/themes/kikios/shark.png'
has config/includes.chroot/usr/share/plymouth/themes/kikios/kikios.script 'Plymouth.SetRefreshFunction(refresh_callback)'

echo "[3/6] Calamares launcher and runtime dependencies"
for pkg in calamares calamares-settings-debian pkexec mate-polkit x11-xserver-utils squashfs-tools grub-efi-amd64-bin grub-pc-bin parted dosfstools efibootmgr btrfs-progs; do
  line config/package-lists/kiki-desktop.list.chroot "$pkg"
done
has config/includes.chroot/usr/share/kikios/calamares/usr/share/applications/calamares-install-debian.desktop 'TryExec=calamares-install-debian'
has config/includes.chroot/usr/share/kikios/calamares/usr/share/applications/calamares-install-debian.desktop 'Exec=calamares-install-debian'
has config/includes.chroot/usr/share/kikios/calamares/etc/calamares/settings.conf 'modules-search: [ local, /usr/lib/calamares/modules ]'
has config/hooks/live/0250-kikios-calamares-overlay.hook.chroot 'cp -a "${SOURCE}/etc/calamares/." /etc/calamares/'
has config/includes.chroot/usr/share/kikios/calamares/etc/calamares/modules/packages.conf "'calamares-settings-debian'"

echo "[4/6] XFCE compatibility wallpaper is shipped and applied"
for wallpaper in kikios-default.png kikios-gaming.png kikios-minimal.png; do
  test -s "config/includes.chroot/usr/share/backgrounds/kikios/$wallpaper" || fail "Installed wallpaper missing: $wallpaper"
done
test -s config/includes.chroot/etc/xdg/autostart/00-kikios-xfce-defaults.desktop || fail "XFCE defaults autostart missing"
has config/includes.chroot/etc/xdg/autostart/00-kikios-xfce-defaults.desktop 'Exec=/bin/sh /usr/local/bin/kikios-xfce-defaults'
has config/includes.chroot/usr/local/bin/kikios-xfce-defaults 'WALLPAPER="/usr/share/backgrounds/kikios/kikios-default.png"'
has config/includes.chroot/usr/local/bin/kikios-xfce-defaults 'xfdesktop --reload'
has config/includes.chroot/usr/local/bin/kikios-xfce-defaults 'did not retain the KikiOS wallpaper setting'

echo "[5/6] XFCE fallback panel and dock defaults"
line config/package-lists/kiki-desktop.list.chroot xfce4-whiskermenu-plugin
line config/package-lists/kiki-desktop.list.chroot xfce4-docklike-plugin
if grep -Fqx 'xfce4-goodies' config/package-lists/kiki-desktop.list.chroot; then
  fail "Broad xfce4-goodies metapackage must stay out of the lightweight desktop"
fi
PANEL_XML="config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
WHISKER_RC="config/includes.chroot/etc/skel/.config/xfce4/panel/whiskermenu-1.rc"
DOCK_RC="config/includes.chroot/etc/xdg/xfce4/panel/docklike.rc"
GTK_CSS="config/includes.chroot/etc/skel/.config/gtk-3.0/gtk.css"
test -s "$PANEL_XML" || fail "KikiOS XFCE panel layout missing"
test -s "$WHISKER_RC" || fail "KikiOS Whisker Menu settings missing"
test -s "$DOCK_RC" || fail "KikiOS Docklike defaults missing"
test -s "$GTK_CSS" || fail "KikiOS Docklike CSS missing"
has "$PANEL_XML" 'value="whiskermenu"'
has "$PANEL_XML" 'value="docklike"'
has "$WHISKER_RC" 'button-title=KikiOS'
has "$WHISKER_RC" 'button-icon=/usr/share/pixmaps/kikios-logo.png'
has "$DOCK_RC" 'showPreviews=false'
has "$DOCK_RC" 'pinned=/usr/share/applications/thunar.desktop'
has "$DOCK_RC" 'org.xfce.mousepad.desktop'
has "$DOCK_RC" 'org.xfce.ristretto.desktop'
has "$DOCK_RC" 'indicatorColor=rgb(50,230,242)'
has "$GTK_CSS" '#docklike-plugin .active_group'
has "$GTK_CSS" '#32e6f2'
python3 - <<'PY'
import xml.etree.ElementTree as ET
ET.parse("config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml")
print("Valid KikiOS XFCE panel XML")
PY

bash -n build-kikios.sh
bash -n auto/config
sh -n config/hooks/live/0200-kikios-plymouth.hook.chroot
sh -n config/hooks/live/0250-kikios-calamares-overlay.hook.chroot
sh -n config/includes.chroot/usr/local/bin/kikios-xfce-defaults
echo "[6/6] LightDM Wayland default session and runtime integration"
LIGHTDM="config/includes.chroot/etc/lightdm/lightdm.conf.d/50-kikios-session.conf"
SESSION_ENTRY="config/includes.chroot/usr/share/wayland-sessions/kikios-wayland.desktop"
SESSION_LAUNCHER="config/includes.chroot/usr/local/bin/kikios-wayland-session"
LAYOUT_SWITCH="config/includes.chroot/usr/local/bin/kikios-layout-switch"
LABWC_AUTOSTART="config/includes.chroot/etc/skel/.config/labwc/autostart"
LABWC_RC="config/includes.chroot/etc/skel/.config/labwc/rc.xml"

test -s "$LIGHTDM" || fail "LightDM session selection missing"
test -s "$SESSION_ENTRY" || fail "KikiOS Wayland session entry missing"
test -x "$SESSION_LAUNCHER" || fail "KikiOS Wayland session launcher is not executable"
test -x "$LAYOUT_SWITCH" || fail "KikiOS layout switcher is not executable"
test -x "$LABWC_AUTOSTART" || fail "Labwc autostart is not executable"
has "$LIGHTDM" 'user-session=kikios-wayland'
has "$LIGHTDM" 'greeter-session=lightdm-gtk-greeter'
has "$SESSION_ENTRY" 'Exec=/usr/local/bin/kikios-wayland-session'
has "$SESSION_ENTRY" 'TryExec=/usr/local/bin/kikios-wayland-session'
has "$SESSION_LAUNCHER" 'export XDG_SESSION_TYPE="wayland"'
has "$SESSION_LAUNCHER" 'export GDK_BACKEND="wayland,x11"'
has "$SESSION_LAUNCHER" 'exec dbus-run-session -- labwc'
if grep -Fq 'SDL_VIDEODRIVER="wayland,x11"' "$SESSION_LAUNCHER"; then
  fail "SDL_VIDEODRIVER must not be set to an invalid multi-driver value"
fi
has "$LABWC_AUTOSTART" 'swaybg -m fill'
has "$LABWC_AUTOSTART" 'mako'
has "$LABWC_AUTOSTART" 'nm-applet --indicator'
has "$LABWC_AUTOSTART" '/usr/local/bin/kikios-layout-switch apply'

for pkg in labwc waybar fuzzel xwayland swaybg mako-notifier wlogout foot \
  xdg-desktop-portal-wlr grim slurp wl-clipboard brightnessctl libnotify-bin \
  network-manager-gnome mate-polkit dbus-daemon pipewire-audio pulseaudio-utils \
  pavucontrol xfce4-power-manager; do
  line config/package-lists/kiki-desktop.list.chroot "$pkg"
done

python3 - <<'PY'
import json
import xml.etree.ElementTree as ET

ET.parse("config/includes.chroot/etc/skel/.config/labwc/rc.xml")
ET.parse("config/includes.chroot/etc/skel/.config/labwc/menu.xml")
for path in (
    "config/includes.chroot/etc/skel/.config/waybar/config-dock.jsonc",
    "config/includes.chroot/etc/skel/.config/waybar/config-panel.jsonc",
):
    with open(path, encoding="utf-8") as stream:
        json.load(stream)
print("Valid KikiOS Labwc and Waybar configuration")
PY

sh -n "$SESSION_LAUNCHER"
sh -n "$LAYOUT_SWITCH"
sh -n "$LABWC_AUTOSTART"

echo "PASS: all KikiOS live ISO integration checks passed."
