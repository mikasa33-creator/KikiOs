# KikiFetch and KikiMonitor

## KikiFetch
- Config: `/etc/kikios/fastfetch.jsonc`
- ASCII identity: `/usr/share/kikios/fastfetch/kikios.txt` (Sharkbyte shark mark with KikiOS Prism Edition wordmark)
- Commands: `fastfetch`, `kikifetch`
- The wrapper invokes `/usr/bin/fastfetch` with the KikiOS config.

## KikiMonitor — Tiger Shark Cyan HUD

KikiMonitor is a lightweight Conky desktop HUD for the KikiOS XFCE session.

### Installed paths

- Conky configuration: `/etc/kikios/conky.conf`
- Launcher: `/usr/local/bin/kiki-monitor`
- XFCE autostart entry: `/etc/xdg/autostart/kiki-monitor.desktop`
- Package: `conky-all`

### Visual design

The HUD uses a deep-sea navy translucent panel, Tiger Shark Cyan separators,
compact typography, CPU and memory history graphs, and clear storage usage.
It is aligned to the upper-right with spacing intended to keep clear of the
top XFCE panel. The layout avoids external polling commands and vendor-specific
GPU probes.

### Runtime behavior

- Refresh interval: 3 seconds.
- Uses Conky's built-in CPU, memory, filesystem, uptime, and gateway-interface
  variables.
- Does not run a shell command every refresh.
- Does not assume an Intel, AMD, or NVIDIA GPU sensor interface.
- Starts only in XFCE through the desktop autostart entry.
- The launcher exits cleanly when Conky is unavailable or already running.

### Validation on a live ISO

After booting KikiOS and waiting for the desktop session to settle:

```sh
pgrep -a conky
conky -c /etc/kikios/conky.conf -t 'KikiMonitor config check' >/dev/null
free -h
ps -C conky -o pid,comm,rss,%cpu,%mem
```

The final command checks the monitor's actual resource use on the test machine.
Do not infer a fixed RAM or CPU target from static CI; verify on real hardware.
