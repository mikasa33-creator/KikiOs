# KikiOS desktop profile — XFCE + KikiShell Abyssal

KikiOS uses XFCE as its X11/window-management foundation and starts the
KikiShell Abyssal desktop as the default LightDM session. KikiShell is a small
GTK4 shell written for KikiOS; it is not a replacement desktop environment or
a second full window manager.

## Default session

LightDM selects `kikios-abyssal`, which runs
`/usr/local/bin/kikishell-session`. The session starts:

- **XFCE settings daemon:** applies GTK, icon, font, and window-manager settings.
- **XFWM4:** handles windows and the four-workspace layout.
- **XFdesktop:** provides the wallpaper layer; desktop icons are disabled in
  the Abyssal profile.
- **Fin Pod:** compact KikiOS launcher and workspace switcher at the upper-left.
- **Depth Capsule:** CPU/RAM/clock readout and the Control Drawer at the upper-right.
- **Command Hub:** searchable application launcher, shortcuts, and SharkPlay entry.
- **Sonar Overview:** window switcher with per-window close controls.
- **KikiMonitor:** compact Conky telemetry panel at the lower-right.

The shell keeps the screen edges mostly clear and does not start the classic
XFCE panel. The panel XML, Whisker settings, Docklike defaults, and GTK panel
CSS remain packaged as a lightweight fallback profile for a standard XFCE
session; they are not the active launcher/taskbar in the default Abyssal session.

## Startup services

KikiShell is a standalone session and does not run `xfce4-session`. Therefore
it explicitly starts the services normally provided by XFCE session
autostart:

- MATE PolicyKit authentication agent for `pkexec` and Calamares launchers.
- Network settings launcher in the Control Drawer, using `nm-connection-editor` without requiring a system-tray host.
- Audio settings launcher in the Control Drawer, using `pavucontrol`.
- XFCE notification daemon.
- XFCE power manager for laptop power and display behavior.
- Session logout through `loginctl terminate-session`, since the standalone session does not run `xfce4-session`.

The services are started only when their executables are present and no matching
per-user process is already running.

## Branding and configuration paths

- **Wallpaper:** `/usr/share/backgrounds/kikios/kikios-default.png`.
- **Wallpaper helper:** `/usr/local/bin/kikios-xfce-defaults`.
- **KikiShell app:** `/usr/share/kikios/kikishell/kikishell.py`.
- **Session entry:** `/usr/share/xsessions/kikios-abyssal.desktop`.
- **Session launcher:** `/usr/local/bin/kikishell-session`.
- **KikiMonitor config:** `/etc/kikios/conky.conf`.
- **KikiOS logo:** `/usr/share/pixmaps/kikios-logo.png`.

The maintained path map is available in
[KikiOS desktop structure diagram](KIKIOS-DESKTOP-STRUCTURE.svg).

## Memory validation

A single RAM number is not enough to judge an idle Linux desktop: filesystem
cache and buffers are reclaimable, and live sessions can differ by graphics
driver and hardware. Do not treat a fixed idle-RAM target as guaranteed.

For a repeatable comparison, boot the ISO, wait about two minutes without
opening applications, then capture:

```sh
free -h
ps -eo pid,comm,rss,%mem --sort=-rss | head -n 20
systemctl --type=service --state=running --no-pager
```

Compare `available` memory from `free -h`, not just the headline `used`
number. Repeat after opening and closing the same applications. This separates
desktop baseline use from temporary application and filesystem cache use.

## Live-session checklist

- [ ] LightDM opens the KikiOS Abyssal session.
- [ ] Fin Pod and Depth Capsule appear without covering application controls.
- [ ] Command Hub opens with Alt+Space and Super+Space.
- [ ] Super+Tab opens the Sonar Overview.
- [ ] Network applet, notifications, and PolicyKit authentication are available.
- [ ] KikiMonitor appears once and does not cover windows or panel controls.
- [ ] Wallpaper is correct on each connected monitor.
- [ ] Test on both 4 GB and higher-memory systems; record `free -h` and process RSS.
