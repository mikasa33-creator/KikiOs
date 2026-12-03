# KikiFetch and KikiMonitor

## KikiFetch
- Config: `/etc/kikios/fastfetch.jsonc`
- ASCII identity: `/usr/share/kikios/fastfetch/kikios.txt` (Sharkbyte shark mark with KikiOS Prism Edition wordmark)
- Commands: `fastfetch`, `kikifetch`
- The wrapper invokes `/usr/bin/fastfetch` with the KikiOS config.

## KikiMonitor
- Conky config: `/etc/kikios/conky.conf`
- Launcher: `/usr/local/bin/kiki-monitor`
- XFCE autostart: `/etc/xdg/autostart/kiki-monitor.desktop`
- Package: `conky-all`
- Sensor utility: `lm-sensors`

The widget is intentionally conservative: 2-second refresh, transparent desktop
window, and no always-running external GPU polling. GPU-specific monitoring is
not universal across Intel, AMD and NVIDIA hardware; add vendor-specific modules
only after testing on representative devices.
