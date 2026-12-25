# KikiOS Wayland desktop

KikiOS uses a native Wayland desktop stack: **greetd + tuigreet** for login,
**Labwc** for the compositor, and **Waybar** for the Dock/Panel layouts.
LightDM, Xorg, and the XFCE desktop session are not installed in the live image.

## Login flow

1. The system starts greetd on virtual terminal 7.
2. tuigreet displays the KikiOS login prompt and discovers sessions from
   `/usr/share/wayland-sessions/`.
3. Choose **KikiOS Wayland**, then sign in with the live account.
4. greetd starts `/usr/local/bin/kikios-wayland-session`, which prepares the
   Wayland environment and starts Labwc inside a D-Bus session.

The live account is `kiki` with password `live`. The installed system uses
the account and password created during installation.

The login prompt is a terminal-based TUI rather than an X11 greeter. This keeps
the login manager independent of Xorg and avoids the LightDM-to-Wayland
handoff that was used in earlier builds.

## Session architecture

- **Compositor:** Labwc (Wayland/wlroots).
- **Panel and dock:** Waybar with Dock and Panel layouts.
- **Application launcher:** KikiShell (Super+Space) with Fuzzel as the Alt+Space fallback.
- **Control Center:** GTK4 settings hub (Super+I) for layout, display brightness, audio, network, devices, and system information.
- **Task switching:** Waybar's native taskbar plus Labwc's built-in Alt+Tab window switcher. Labwc workspaces remain available through Super+1…4.
- **Notifications:** Mako.
- **Terminal:** Foot.
- **Wallpaper:** Swaybg.
- **Power menu:** Wlogout.
- **Legacy application support:** XWayland only. There is no Xorg desktop or
  X11 session entry in the ISO.

The session launcher exports Wayland-aware defaults for GTK, Qt, Firefox, and
Electron. It keeps XWayland available for older applications. When there is no
DRM render node, it enables wlroots' software-renderer fallback; this is a
startup compatibility path and can be slower than hardware acceleration.

## Dock and Panel layouts

The two Waybar layouts are seeded into `/etc/skel/.config/waybar/`:

- **Dock** uses a slim top bar and a floating application dock at the bottom.
- **Panel** uses one compact bottom bar.

Press **Super+L** to switch layouts, or click the layout control in the bar.
The selected layout is stored in `~/.config/kikios/layout`. The switcher is
`/usr/local/bin/kikios-layout-switch`. KikiShell discovers installed desktop
applications and uses Foot for terminal entries. The **About KikiOS** app
shows system, hardware, memory, and storage information.

Other default shortcuts:

| Shortcut | Action |
| --- | --- |
| Super+Space | KikiShell application palette |
| Alt+Space | Fuzzel application launcher |
| Super+Enter | Foot terminal |
| Super+E | Thunar file manager |
| Super+B | Browser |
| Super+G | SharkPlay |
| Super+I | KikiOS Control Center |
| Super+Escape | Wlogout power menu |
| Print | Capture the screen with Grim |

## Session services

Labwc's autostart starts the wallpaper, Mako notifications, the PolicyKit
authentication agent, NetworkManager's tray applet, and the selected Waybar
layout. PipeWire provides audio; pavucontrol remains available for audio
devices. greetd is enabled through
`config/hooks/live/0150-kikios-greetd.hook.chroot`.

## Diagnostics

From a text terminal, these commands help identify a failed login:

```sh
systemctl status greetd --no-pager
journalctl -b -u greetd --no-pager
journalctl -b | grep -Ei 'labwc|wlroots|tuigreet|greetd'
```

A successful graphical login still needs to be tested from a built ISO on
physical hardware and in a virtual machine. Static CI verifies the configuration
and required ISO payload paths; it cannot prove that every GPU/driver can start
the compositor or deliver hardware acceleration.

## KikiOS Control Center

The GTK4 Control Center is opened on demand with **Super+I** or from the desktop's
Settings menu. It groups the existing lightweight tools instead of duplicating
their system services: Dock/Panel layout switching, Qt theme settings, hardware
brightness (when exposed by the device), pavucontrol, NetworkManager connection
editing, SharkPlay, file manager, terminal, power options, and a compact system
summary. It is not started in the background, so it adds no always-on desktop
process. See [the Control Center guide](KIKIOS-CONTROL-CENTER.md).

Waybar exposes running applications through its taskbar. Labwc provides the
built-in Alt+Tab window switcher and the configured Super+1…4 workspace
shortcuts. No separate thumbnail-overview daemon is installed.
