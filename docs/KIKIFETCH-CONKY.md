# KikiFetch and KikiMonitor

## KikiFetch

- Config: `/etc/kikios/fastfetch.jsonc`
- ASCII identity: `/usr/share/kikios/fastfetch/kikios.txt`
- Commands: `fastfetch`, `kikifetch`
- The KikiOS wrapper invokes `/usr/bin/fastfetch` with the KikiOS config.

## KikiMonitor

KikiMonitor is a compact Conky monitor for the X11/XFCE compatibility
session. It is **not** autostarted in the default KikiOS Wayland (Labwc)
session; the desktop entry is explicitly limited to `OnlyShowIn=XFCE;`.

### Installed paths

- Conky configuration: `/etc/kikios/conky.conf`
- Launcher: `/usr/local/bin/kiki-monitor`
- XFCE autostart entry: `/etc/xdg/autostart/kiki-monitor.desktop`
- Package: `conky-all`

### Current display and runtime behavior

- Midnight Indigo palette with compact CPU, RAM, root filesystem, gateway
  interface, and uptime readings.
- Alignment: upper-right, with a 24-pixel horizontal and 58-pixel vertical gap.
- Refresh interval: 2.5 seconds.
- Uses Conky's built-in CPU, memory, filesystem, uptime, and gateway-interface
  variables; it does not run shell polling commands on each refresh.
- Does not display network transfer rates, temperature, or GPU telemetry.
- Starts only in XFCE through the desktop autostart entry.
- The launcher exits cleanly when Conky is unavailable or already running.

### Validation on a live ISO

Choose **KikiOS Minimal** from LightDM to test the X11/XFCE compatibility
session and its monitor. After the desktop has settled:

```sh
pgrep -a conky
conky -c /etc/kikios/conky.conf -t 'KikiMonitor config check' >/dev/null
free -h
ps -C conky -o pid,comm,rss,%cpu,%mem
```

The final command checks the monitor's actual resource use on the test machine.
Do not infer a fixed RAM or CPU target from static CI; verify on real hardware.
