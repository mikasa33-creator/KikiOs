# KikiFetch and KikiMonitor

## KikiFetch

- Config: `/etc/kikios/fastfetch.jsonc`
- ASCII identity: `/usr/share/kikios/fastfetch/kikios.txt`
- Commands: `fastfetch`, `kikifetch`
- The KikiOS wrapper invokes `/usr/bin/fastfetch` with the KikiOS config.

## KikiMonitor — Tiger Shark Cyan HUD

KikiMonitor is a compact Conky overlay for the default KikiOS Abyssal session.

### Installed paths

- Conky configuration: `/etc/kikios/conky.conf`
- Launcher: `/usr/local/bin/kiki-monitor`
- Session startup: `/usr/local/bin/kikishell-session`
- Fallback XFCE autostart entry: `/etc/xdg/autostart/kiki-monitor.desktop`
- Package: `conky-all`

### Visual design

The current HUD uses a deep-sea navy translucent surface, cyan separators,
compact DejaVu Sans Mono typography, and a fixed 186-pixel width. It is aligned
to the lower-right so it stays clear of KikiShell's upper-corner pods. CPU and
memory are shown as simple bars; root filesystem usage and the default gateway
interface are listed without vendor-specific GPU probes.

### Runtime behavior

- Refresh interval: 2.5 seconds.
- Uses Conky's built-in CPU, memory, filesystem, uptime, and gateway-interface
  variables.
- Does not run a shell command every refresh.
- Does not assume an Intel, AMD, or NVIDIA GPU sensor interface.
- Starts once from the standalone KikiShell session. The launcher checks for an
  existing Conky process to avoid duplicate instances.
- The standard XFCE autostart file remains available when using a standard
  XFCE session instead of KikiShell.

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
