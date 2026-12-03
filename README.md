# KikiOS 1.0

<div align="center">
  <img src="branding/logo/610ce4fe-8aca-4b2a-9631-802557469274.png" alt="KikiOS logo" width="190">
  <h3>A modern, dark-themed Debian live desktop</h3>
  <p>
    <img src="https://img.shields.io/badge/Debian-13%20Trixie-A81D33?logo=debian&logoColor=white" alt="Debian 13">
    <img src="https://img.shields.io/badge/Desktop-XFCE-blue?logo=xfce&logoColor=white" alt="XFCE">
    <img src="https://img.shields.io/badge/Architecture-amd64-informational" alt="amd64">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg" alt="GPL 3.0 license"></a>
    <a href="https://github.com/mikasa33-creator/KikiOs/actions/workflows/build-kikios.yml"><img src="https://github.com/mikasa33-creator/KikiOs/actions/workflows/build-kikios.yml/badge.svg" alt="KikiOS ISO build"></a>
  </p>
  <p><em>Simple, customizable, and built for everyday desktop use.</em></p>
</div>

---

KikiOS is an independent, community-built live Linux distribution based on **Debian 13 (Trixie)**. It brings together the XFCE desktop, a dark visual style, system monitoring, and a collection of gaming-related utilities in an amd64 image.

> **Project status:** KikiOS is under active development. The repository contains the build configuration and scripts; check the Actions page for the latest ISO build result.

## Contents

- [Highlights](#highlights)
- [System targets](#system-targets)
- [Build requirements](#build-requirements)
- [Build KikiOS](#build-kikios)
- [Testing checklist](#testing-checklist)
- [Gaming tools](#gaming-tools)
- [KikiFetch and KikiMonitor](#kikifetch-and-kikimonitor)
- [Support the project](#support-the-project)
- [License and acknowledgements](#license-and-acknowledgements)

## Highlights

| Component | Description |
| --- | --- |
| **Base system** | Debian 13 (Trixie) |
| **Desktop** | XFCE with dark XFCE/GTK defaults |
| **Display manager** | LightDM |
| **Installer** | Calamares, when available from configured repositories |
| **Boot image** | Hybrid ISO target for USB and optical media |
| **Init system** | systemd |
| **Branding** | KikiOS logo, Fastfetch profile, and desktop monitor |

### Desktop tools

- **KikiFetch** — branded system information using Fastfetch.
- **KikiMonitor** — lightweight Conky widget for system and network readings.
- **Gaming utilities** — Lutris, Wine, Winetricks, GameMode, MangoHud, and Mesa utilities.

## System targets

- **Architecture:** amd64 / x86_64
- **Desktop environment:** XFCE
- **Firmware:** BIOS/legacy and UEFI targets, subject to successful image build and hardware compatibility
- **Hardware:** 64-bit PCs; 32-bit-only systems are not supported

## Build requirements

A clean **Debian 13 amd64** installation or virtual machine is recommended as the build host.

Suggested resources:

- 4 CPU threads
- 8 GB RAM or more
- At least 30 GB free disk space recommended
- Stable internet connection

Install the build dependencies:

```bash
sudo apt update
sudo apt install -y \
  live-build debootstrap xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin isolinux syslinux-common \
  mtools dosfstools git ca-certificates
```

## Build KikiOS

Clone the repository and run the build script:

```bash
git clone https://github.com/mikasa33-creator/KikiOs.git
cd KikiOs
sudo ./build-kikios.sh
```

The generated ISO file is copied into the `output/` directory. Its exact filename is determined by `live-build`.

**Important:** `auto/build` is an internal live-build hook. Use `build-kikios.sh` as the project entry point.

### Build with GitHub Actions

1. Open the repository's **Actions** tab.
2. Select **Build KikiOS ISO**.
3. Choose **Run workflow**.
4. After completion, download the `KikiOS-ISO` artifact. If the build fails, inspect the `KikiOS-Build-Log` artifact.

The workflow badge at the top reflects the latest workflow status.

## Testing checklist

Before installing KikiOS on physical hardware, test the ISO in QEMU or VirtualBox.

- [ ] Live desktop starts successfully.
- [ ] Networking works.
- [ ] Keyboard, audio, graphics, and storage are detected.
- [ ] Calamares launches and completes an installation, if included in the image.
- [ ] The installed system boots from disk.
- [ ] BIOS/legacy and UEFI boot are tested where supported.

Hardware support varies. Test important devices before relying on the system.

## Gaming tools

The image configuration includes Lutris, Wine, Winetricks, GameMode, MangoHud, and Mesa utilities. An optional 32-bit gaming hook attempts to install 32-bit libraries and the Steam package; availability depends on the enabled Debian repositories and current package metadata.

- **Intel HD 4000:** OpenGL through WineD3D is the recommended compatibility path; Vulkan support is limited on this GPU.
- **GPU setup helper:** on a supported Vulkan-capable GPU, run `sudo kiki-gpu-setup install`, then restart and configure DXVK/VKD3D in Lutris.
- **Check helper status:** `kiki-gpu-setup status`.

## KikiFetch and KikiMonitor

### KikiFetch

Run the KikiOS-branded system information display:

```bash
fastfetch
# or
kikifetch
```

The KikiOS wrapper loads `/etc/kikios/fastfetch.jsonc`. To run the upstream Fastfetch defaults directly:

```bash
/usr/bin/fastfetch
```

### KikiMonitor

KikiMonitor uses Conky and starts automatically for new XFCE user profiles. It can display:

- CPU and RAM usage
- Swap and root filesystem usage
- Network interface and transfer speeds
- Kernel and uptime
- Temperature, when a supported `lm-sensors` reading is available

The widget refreshes every 2 seconds. Hardware-dependent readings may show `N/A`.

Control it from a terminal:

```bash
# Stop it for the current session
pkill conky

# Start it again
kiki-monitor
```

To disable automatic startup, open **Settings → Session and Startup → Application Autostart** and uncheck **KikiMonitor**.

## Support the project

If you find KikiOS useful and want to help support its continued development, you can support the project here:

<div align="center">
  <a href="https://ko-fi.com/rickyraditya">
    <img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support KikiOS on Ko-fi">
  </a>
  <p><a href="https://ko-fi.com/rickyraditya">ko-fi.com/rickyraditya</a></p>
</div>

Support is completely optional. Thank you for checking out KikiOS!

## License and acknowledgements

The KikiOS project-authored build scripts, configuration, and related source code are released under the **GNU General Public License v3.0 (GPL-3.0-only)**. See [LICENSE](LICENSE) for the complete license text.

KikiOS includes or builds upon third-party projects and packages. Those components remain under their respective licenses and copyrights; this repository's license does not replace them. KikiOS branding assets are project identity materials and should not be assumed to be third-party software.

KikiOS is an independent project and is **not affiliated with or endorsed by the Debian project**. Debian and the Debian logo are trademarks of Software in the Public Interest, Inc.

---

<div align="center">
  <sub>Made for curious desktop users • KikiOS Project</sub>
</div>
