# KikiOS Wayland desktop

KikiOS boots to **KikiOS Wayland** by default. The session uses Labwc as its
Wayland compositor, Waybar for the panel/dock, Fuzzel for application search,
Mako for notifications, Foot as its terminal, and Swaybg for the wallpaper.

## LightDM session selection

The default is set in:

- `/etc/lightdm/lightdm.conf.d/50-kikios-session.conf`
- `/usr/share/wayland-sessions/kikios-wayland.desktop`
- `/usr/local/bin/kikios-wayland-session`

The LightDM seat configuration selects `user-session=kikios-wayland`.
LightDM's greeter remains the existing GTK greeter; after authentication it
starts the Labwc user session. The X11 compatibility entry named **KikiOS
Minimal** remains available in the session selector.

The launcher sets Wayland-aware defaults for Firefox, Electron, GTK, and Qt.
It prefers Wayland while leaving XWayland available for older X11 applications.
It also starts a private D-Bus session with `dbus-run-session` when one is not
already provided by the login environment.

## Dock and Panel layouts

The two Waybar layouts are seeded into `/etc/skel/.config/waybar/`:

- **Dock** uses a slim top bar and a floating application dock at the bottom.
- **Panel** uses one compact bottom bar.

Press **Super+L** to switch layouts, or click the layout control in the bar.
The selected layout is stored in `~/.config/kikios/layout`. The switcher is
`/usr/local/bin/kikios-layout-switch`.

Other default shortcuts:

| Shortcut | Action |
| --- | --- |
| Super+Space or Alt+Space | Fuzzel application launcher |
| Super+Enter | Foot terminal |
| Super+E | Thunar file manager |
| Super+B | Browser |
| Super+G | SharkPlay |
| Super+Escape | Wlogout power menu |
| Print | Capture the screen with Grim |

## Session services and packages

Labwc's autostart starts the wallpaper, Mako notifications, the PolicyKit
authentication agent, NetworkManager's tray applet, and the selected Waybar
layout. The ISO explicitly includes the D-Bus session daemon, XWayland,
PipeWire audio stack, PulseAudio-compatible control utilities, and the
Wayland utilities used by screenshots and brightness controls.

The optional software-renderer fallback is enabled when no DRM render node is
available. This is a startup-compatibility fallback, not a promise of good
graphics performance: software rendering can be much slower than hardware
acceleration. QEMU and older GPUs still need to be tested on the actual
machine and driver.

KikiMonitor is currently an X11/Conky utility and its desktop autostart is
limited to XFCE. It is not started by this default Wayland session.

## Live-ISO test checklist

After booting the ISO and selecting **KikiOS Wayland** in LightDM:

- [ ] Confirm `echo "$XDG_SESSION_TYPE"` returns `wayland`.
- [ ] Confirm Labwc and Waybar start and the wallpaper appears.
- [ ] Open Fuzzel with Super+Space and launch both a Wayland app and an X11 app.
- [ ] Switch Dock and Panel with Super+L and the Waybar layout control.
- [ ] Confirm Mako notifications and the PolicyKit prompt can appear.
- [ ] Confirm NetworkManager shows connection state and can open its editor.
- [ ] Confirm volume control works through the Waybar PulseAudio module and pavucontrol.
- [ ] Test screenshot capture with Print and verify the resulting file.
- [ ] Test on real Intel/AMD hardware and in QEMU; record GPU, driver, session type,
  `free -h`, and process RSS after the desktop settles.

Static CI verifies the session files, XML/JSON syntax, package declarations,
and ISO payload paths. It does not prove a successful graphical login, correct
display output, hardware acceleration, or real-world idle memory use.
