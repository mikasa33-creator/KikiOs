# KikiOS Control Center

KikiOS Control Center is a small GTK4 settings hub for the native Labwc/Wayland
session. It is launched on demand with **Super+I**, from the Labwc Settings menu,
or from the application launcher.

## What it manages

- **Appearance:** switch between the floating Dock and compact Panel layouts;
  open qt6ct for Qt 6 application styling.
- **Display:** adjust hardware backlight through brightnessctl when the
  machine exposes a brightness device.
- **Audio:** open pavucontrol for output, input, and profile settings; toggle
  the default output mute state.
- **Network:** open NetworkManager's connection editor and show its reported
  connection state.
- **Devices:** shortcuts to Thunar, Foot, SharkPlay, and the power menu.
- **System:** show the operating system, CPU, memory summary, kernel, machine
  architecture, and session type.

The Control Center uses the GTK4 runtime already included for KikiShell and
SharkPlay. It does not install a second settings daemon, start in the background,
or run privileged commands. Buttons open the existing desktop utilities.

## Workspace and window switching

Waybar displays running application buttons; clicking a task button activates
that window. Labwc provides the built-in Alt+Tab window switcher and the
Super+1…4 workspace shortcuts. This avoids relying on a workspace protocol
newer than the Waybar package in Debian 13 and avoids a separate thumbnail
overview daemon.

## Known limits

Display resolution, advanced color profiles, Bluetooth pairing, printer setup,
and per-device power policies are not yet managed by this Control Center.
Availability of brightness controls depends on the hardware and kernel driver.
The interface has static source checks in CI; a live ISO boot and hands-on
testing are still required before calling the experience complete.
