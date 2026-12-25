# KikiFetch and legacy KikiMonitor assets

## KikiFetch

- Config: `/etc/kikios/fastfetch.jsonc`
- ASCII identity: `/usr/share/kikios/fastfetch/kikios.txt`
- Commands: `fastfetch`, `kikifetch`
- The KikiOS wrapper invokes `/usr/bin/fastfetch` with the KikiOS config.

## KikiMonitor

KikiMonitor's existing implementation uses Conky and is an **archived X11-era
asset**. The current KikiOS ISO is Wayland-only and does not package Conky or
start KikiMonitor. Its previous configuration and launcher remain in the
repository for reference while a native Wayland monitor is considered.

The archived source paths are:

- Conky configuration: `config/includes.chroot/etc/kikios/conky.conf`
- Launcher: `config/includes.chroot/usr/local/bin/kiki-monitor`
- Former XFCE autostart entry: `config/includes.chroot/etc/xdg/autostart/kiki-monitor.desktop`

Do not use this archived Conky profile as evidence of current ISO runtime
behavior. A future KikiMonitor port should use a Wayland-compatible
implementation and be validated on real hardware before it is advertised as
part of the ISO.
