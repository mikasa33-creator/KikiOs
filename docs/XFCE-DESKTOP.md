# KikiOS XFCE compatibility profile

The default LightDM session is **KikiOS Wayland (Labwc + Waybar)**. The XFCE
configuration described here is retained as a compatibility profile and for
the separate **KikiOS Minimal** X11 session; it is not the default Wayland
desktop.

## Shipped XFCE configuration

- The package list installs the Whisker Menu and Docklike panel plugins without
  pulling in the broad `xfce4-goodies` metapackage.
- The panel XML and Whisker configuration are seeded under
  `/etc/skel/.config/xfce4/`.
- Docklike defaults are placed under
  `/etc/xdg/xfce4/panel/docklike.rc`.
- The KikiOS wallpaper is
  `/usr/share/backgrounds/kikios/kikios-default.png` and is applied by
  `/usr/local/bin/kikios-xfce-defaults`.
- KikiMonitor's Conky launcher is
  `/usr/local/bin/kiki-monitor`; its autostart entry uses
  `OnlyShowIn=XFCE;`, so it does not start in the default Labwc session.
- The KikiOS logo is installed at
  `/usr/share/pixmaps/kikios-logo.png`.

The separate LightDM X11 entry is named **KikiOS Minimal** and starts
`/usr/local/bin/kikishell-session`. It starts selected XFCE components and
KikiShell utilities; it should not be described as the default Wayland desktop
or as a full conventional `startxfce4` session.

## Memory validation

A single RAM number is not enough to judge an idle Linux desktop: filesystem
cache and buffers are reclaimable, and live sessions can differ by graphics
driver and hardware. Do not treat a fixed idle-RAM target as guaranteed.

For a repeatable comparison, boot the selected session, wait about two minutes
without opening applications, then capture:

```sh
free -h
ps -eo pid,comm,rss,%mem --sort=-rss | head -n 20
systemctl --user --type=service --state=running --no-pager
```

Compare `available` memory from `free -h`, not just the headline `used`
number. Record whether the test used KikiOS Wayland or KikiOS Minimal X11,
the GPU/driver, and whether software rendering was enabled. CI validates
configuration files; it does not measure compositor performance or idle RAM.
