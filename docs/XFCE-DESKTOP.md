# KikiOS XFCE desktop profile

KikiOS uses a deliberately small XFCE panel setup instead of the broad
\`xfce4-goodies\` metapackage. The desktop profile explicitly installs the
Whisker Menu and Docklike panel plugins used by the default layout.

## Default layout

- **Top panel:** KikiOS-branded Whisker Menu, expanding task list, system tray,
  and a compact 24-hour clock.
- **Bottom dock:** Docklike Taskbar, centered and styled with Tiger Shark Cyan.
  Thunar, XFCE Terminal, Mousepad, and Ristretto are pinned by default.
- **Dock previews:** disabled by default to avoid continuous thumbnail work.
- **KikiMonitor:** keeps the existing \`/etc/kikios/conky.conf\` HUD; it does not
  poll vendor-specific GPU sensors in the background.
- **Wallpaper:** the existing KikiOS XFCE defaults helper applies the packaged
  Tiger Shark Cyan wallpaper at session startup.

The panel and Whisker defaults are seeded through \`/etc/skel\`, while
Docklike's distribution defaults are placed under
\`/etc/xdg/xfce4/panel/docklike.rc\`.

## Memory validation

A single RAM number is not enough to judge an idle Linux desktop: filesystem
cache and buffers are reclaimable, and live sessions can differ by graphics
driver and hardware. Do not treat a fixed idle-RAM target as guaranteed.

For a repeatable comparison, boot the ISO, wait about two minutes without
opening applications, then capture:

\`\`\`sh
free -h
ps -eo pid,comm,rss,%mem --sort=-rss | head -n 15
systemctl --type=service --state=running --no-pager
\`\`\`

Compare \`available\` memory from \`free -h\`, not just the headline \`used\`
number. Repeat after opening and closing the same applications. This separates
desktop baseline use from temporary application and filesystem cache use.
