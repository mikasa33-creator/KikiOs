# KikiOS 1.0 — Modern Dark XFCE

KikiOS is an unofficial Debian 13 (Trixie)-based live Linux distribution project.

## Target
- amd64 / x86_64 PCs
- XFCE desktop
- LightDM login
- Calamares installer (when available from configured repositories)
- Hybrid ISO for USB and optical media
- Dark XFCE/GTK defaults

## Build host
Use a clean Debian 13 amd64 installation or Debian 13 VM. Building inside a VM is recommended.

Minimum practical build-host suggestion:
- 4 CPU threads
- 8 GB RAM (more is better)
- 30 GB free disk space
- Working internet connection

## Build
```bash
sudo apt update
sudo apt install -y live-build debootstrap xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin mtools dosfstools \
  git ca-certificates
git clone <your-kikios-repository>
cd KikiOS
sudo ./auto/build
```

The resulting ISO should appear in the project directory. Exact filename depends on live-build.

## Test before installing
Boot the ISO in QEMU/VirtualBox first. Test:
1. Live desktop starts and networking works.
2. Keyboard, audio, graphics and storage are detected.
3. Calamares launches and completes an installation.
4. Installed system boots from disk.
5. Test both UEFI and legacy BIOS where supported.

## Important
This repository is a starter build configuration, not a prebuilt ISO. The ISO must be built on a Debian 13 build host. Hardware support varies; very old 32-bit-only machines are not supported by this amd64 image.

KikiOS is an independent community project and is not affiliated with Debian.

## Gaming
Terpasang: Lutris, Wine (64+32 bit), Winetricks, Steam, GameMode, MangoHud, driver Mesa.
- Intel HD 4000: pakai OpenGL (WineD3D). Tidak ada Vulkan yang cukup untuk DXVK.
- Setelah ganti GPU Vulkan: `sudo kiki-gpu-setup install`, restart, lalu di Lutris aktifkan DXVK/VKD3D.
- Cek status: `kiki-gpu-setup status`.


## KikiFetch and KikiMonitor

KikiOS includes a branded Fastfetch profile and a lightweight Conky desktop widget.

### KikiFetch
Run either:
```bash
fastfetch
# or
kikifetch
```
The KikiOS wrapper loads `/etc/kikios/fastfetch.jsonc`. To run upstream defaults directly:
```bash
/usr/bin/fastfetch
```

### KikiMonitor (Conky)
Conky starts automatically for new XFCE user profiles. It displays CPU, RAM, swap,
root filesystem, network interface/speeds, kernel and uptime. Temperature is shown
when a supported `lm-sensors` reading is available.

To stop it for the current session:
```bash
pkill conky
```
To disable autostart, open **Settings → Session and Startup → Application Autostart**
and uncheck **KikiMonitor**. To start it again:
```bash
kiki-monitor
```

The widget uses a 2-second refresh interval and a transparent desktop window.
Hardware-dependent readings can show N/A or be unavailable on some machines.
On older PCs, disable KikiMonitor from Session and Startup if you prefer the
lowest possible background resource usage.
