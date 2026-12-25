# KikiOS — Development

<div align="center">
  <img src="branding/logo/610ce4fe-8aca-4b2a-9631-802557469274.png" alt="KikiOS logo" width="190">
  <h3>A modern, dark-themed Debian live desktop</h3>
  <p>
    <img src="https://img.shields.io/badge/Debian-13%20Trixie-A81D33?logo=debian&logoColor=white" alt="Debian 13">
    <img src="https://img.shields.io/badge/Desktop-Wayland%20%2F%20Labwc-4F46E5?logo=wayland&logoColor=white" alt="Wayland / Labwc">
    <img src="https://img.shields.io/badge/Architecture-amd64-informational" alt="amd64">
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg" alt="GPL 3.0 license"></a>
    <a href="https://github.com/mikasa33-creator/KikiOs/actions/workflows/build-kikios.yml"><img src="https://github.com/mikasa33-creator/KikiOs/actions/workflows/build-kikios.yml/badge.svg" alt="KikiOS ISO build"></a>
  </p>
  <p><em>Simple, customizable, and built for everyday desktop use.</em></p>
</div>

---

KikiOS is an independent, community-built live Linux distribution based on **Debian 13 (Trixie)**. Its default desktop is a lightweight **Labwc Wayland session** with Waybar, Fuzzel, and a live Dock/Panel layout switch. An X11 compatibility session and XFCE configuration remain available in the amd64 image.

> **Project status:** KikiOS is under active development and is not approved for a public stable release. ISO builds are evaluation artifacts only. Do not publish a stable release, stable tag, or public mirror until the maintainer explicitly approves it.

## Contents

- [Highlights](#highlights)
- [Changelog](CHANGELOG.md)
- [System targets](#system-targets)
- [Build requirements](#build-requirements)
- [Build KikiOS](#build-kikios)
- [Testing checklist](#testing-checklist)
- [Gaming tools](#gaming-tools)
- [Project roadmap](#project-roadmap)
- [KikiFetch and KikiMonitor](#kikifetch-and-kikimonitor)
- [Support the project](#support-the-project)
- [Website deployment](docs/WEBSITE-DEPLOYMENT.md)
- [Open-core licensing plan](OPEN_CORE.md)
- [Third-party licensing checklist](docs/LICENSING.md)
- [License and acknowledgements](#license-and-acknowledgements)

## Highlights

| Component | Description |
| --- | --- |
| **Base system** | Debian 13 (Trixie) |
| **Desktop** | Labwc (Wayland) + Waybar; KikiOS Minimal X11 compatibility session |
| **Display manager** | LightDM |
| **Installer** | Calamares, when available from configured repositories |
| **Boot image** | Hybrid ISO target for USB and optical media |
| **Init system** | systemd |
| **Branding** | KikiOS logo, Fastfetch profile, and desktop monitor |

### Desktop tools

- **KikiFetch** — branded system information using Fastfetch.
- **KikiMonitor** — lightweight Conky widget for system and network readings in the X11/XFCE compatibility session. The default Wayland session does not autostart Conky.
- **Gaming utilities** — Lutris, Wine, Winetricks, GameMode, MangoHud, and Mesa utilities.

## System targets

- **Architecture:** amd64 / x86_64
- **Desktop environment:** Labwc (Wayland default); KikiOS Minimal (X11 compatibility session)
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

The generated ISO and SHA-256 checksum are copied into `output/`. The filename is generated from `VERSION`, the GitHub Actions run number and rerun attempt, and the UTC build date. Example: `KikiOS-1.0.0-Build38-A1-20261204-amd64.iso`. Previous versioned ISO files are preserved; each Actions run uploads only its own ISO. Local builds use a timestamp-and-process-specific build ID. Every ISO build also writes package-version/source metadata, a Debian copyright-notice archive, and a build-info file under `output/licensing-report/` and `output/`.

**Important:** `auto/build` is an internal live-build hook. Use `build-kikios.sh` as the project entry point.

### Build with GitHub Actions

1. Open the repository's **Actions** tab.
2. Select **Build KikiOS ISO**.
3. Choose **Run workflow**.
4. After completion, download the run-specific ISO artifact and inspect its checksum and `licensing-report`. Public beta prerelease creation and SourceForge mirroring are separate opt-in actions; stable releases are not created by this workflow.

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

## Project roadmap

> **KikiOS adapts to its users, not the other way around.**  
> Our goal is to make Linux approachable for people moving from Windows, without requiring them to learn complicated system configuration just to use their PC.

The roadmap below describes planned work. Items are not considered complete until implemented and tested.

### KikiOS SharkPlay

SharkPlay is an existing proprietary GTK4 desktop companion in active development. Its current foundation includes bounded, read-only Windows executable discovery, explicit game-profile selection, read-only hardware/tool detection, deterministic launch planning, and per-game Wine prefixes. Users explicitly start games through Wine; GameMode is optional and MangoHud remains off by default.

The current build does **not** silently install packages, download runners, apply Winetricks verbs, force DXVK/VKD3D, modify system settings, or edit existing Wine prefixes. Its starter compatibility catalog is not a list of verified game tests; game-specific recommendations must remain marked unverified until tested and documented. See [the SharkPlay product notes](products/game-assistant/README.md) for current boundaries and development commands.

### Current Wayland desktop

The default LightDM session is **KikiOS Wayland**, built around the Labwc compositor and Waybar. The Midnight Indigo interface provides two live layouts: Dock (top bar plus a floating bottom dock) and Panel (one bottom panel). Press **Super+L** or click the layout pill to switch between them. Fuzzel opens with **Super+Space**, Foot with **Super+Enter**, Thunar with **Super+E**, the browser with **Super+B**, SharkPlay with **Super+G**, and the power menu with **Super+Escape**.

The session includes XWayland for applications that still need X11. A separate **KikiOS Minimal** X11 compatibility session remains selectable in LightDM. The XFCE panel/Docklike files are compatibility configuration, not the default Wayland desktop. KikiMonitor currently autostarts only in the XFCE session; it is not automatically shown in the default Wayland session.

See the [Wayland desktop guide](docs/KIKIOS-WAYLAND-DESKTOP.md), [XFCE compatibility notes](docs/XFCE-DESKTOP.md), and [desktop structure diagram](docs/KIKIOS-DESKTOP-STRUCTURE.svg). CI checks source configuration and ISO payload paths; visual behavior, hardware acceleration, and RAM use still require a booted ISO test.


### KikiOS Prism Edition

**KikiOS Prism Edition** is the planned desktop experience and control ecosystem for KikiOS — not a Minecraft launcher. Its identity is built around the idea:

> **A different kind of Linux experience.**

Prism is planned as a cohesive KikiOS control ecosystem that can sit alongside the current Labwc Wayland desktop, with a central **Kiki Control Center** and a consistent visual language. It should make common system tasks approachable for beginners while keeping advanced controls available.

#### Kiki Control Center

The planned Control Center brings eight areas together:

1. **Overview** — a clear starting page for system status and shortcuts to common actions.
2. **Appearance Studio** — manage themes, wallpapers, transparency, accent colors, and desktop appearance.
3. **Hardware Center** — inspect CPU, GPU, RAM, storage, drivers, and relevant hardware information.
4. **Gaming Center** — access gaming configuration for Lutris, Wine, GameMode, MangoHud, Vulkan, and GPU compatibility.
5. **Software Center** — provide a friendly way to discover and manage software through the system's package management.
6. **Maintenance Center** — manage cache cleanup, storage checks, system updates, and routine maintenance.
7. **KikiFetch** — view and control the KikiOS system information utility.
8. **KikiMonitor** — configure and control the desktop system-monitor widget.

#### Prism visual identity

Prism will use its own design system rather than copying the interface of Windows, macOS, or another Linux distribution.

Initial visual direction:

- **Midnight Graphite** — base background: `#10131C`
- **Ultraviolet** — primary accent: `#795CFF`
- **Aurora Teal** — secondary accent: `#39D6C5`
- **Coral** — highlight accent: `#FF6B88`
- Consistent GTK2/GTK3 styling, terminal palette, typography, icons, and desktop details.
- An original Wayland/X11-compatible desktop layout and workflow that remain lightweight and customizable.

#### Prism release path

Prism is a planned project and will be delivered in stages:

1. **Beta 1 — First Beta Test** — publish the first test build of KikiOS Prism Edition for initial hands-on evaluation. Focus on the core visual identity, the first available Kiki Control Center features, basic usability, and collecting tester feedback. This is an early testing milestone, not a stable release.
2. **Beta Validation** — review tester feedback and test usability, hardware reporting, settings behavior, and reliability across supported systems; fix the issues found before moving forward.
3. **Release Candidate (RC)** — stabilize the experience, resolve regressions, and prepare release documentation.
4. **Stable 1.0** — publish the first complete Prism desktop experience after validation and testing.

The Prism Edition and its Control Center are roadmap goals; they are not claimed to be present in the current ISO until implemented and verified.

### Desktop development principles

KikiOS keeps its current Labwc Wayland desktop lightweight while retaining an X11 compatibility session and selected XFCE tools. The goal is not to imitate Windows, macOS, or another Linux distribution, but to make a desktop that feels unmistakably like KikiOS.

Planned design direction:

- **Distinctive desktop layout** — keep the original Waybar Dock/Panel layouts, application launcher, workspace flow, and window arrangement.
- **KikiOS visual language** — establish consistent colors, typography, icon treatment, wallpaper, and UI details.
- **Purpose-built utilities** — integrate KikiFetch, KikiMonitor, SharkPlay, and other KikiOS tools into a coherent desktop experience.
- **Beginner-friendly navigation** — make common tasks easy to discover while retaining access to compatible X11 and XFCE tools.
- **Lightweight by design** — prefer native Labwc/Wayland and GTK components, with XWayland for compatibility, and avoid unnecessary background services.
- **User choice** — preserve access to standard X11/XFCE compatibility tools and allow users to customize their desktop.

The final layout and artwork will be designed specifically for KikiOS rather than copying another operating system's interface.

### Development milestones

1. **Foundation** — complete and validate the first bootable KikiOS ISO.
2. **SharkPlay hardening** — improve the existing GTK4 GUI, scanner, hardware reporting, and launch diagnostics.
3. **Game-management integration** — evaluate optional Lutris integration without copying or embedding third-party source code.
4. **Compatibility profiles** — validate game settings on documented hardware and runner versions before marking them tested.
5. **Diagnostics and repair** — add clear compatibility reports and guided recovery.
6. **KikiOS Prism Beta** — build the Prism visual foundation and initial Kiki Control Center pages.
7. **Prism validation and RC** — test the desktop experience, hardware tools, settings, and reliability; resolve regressions.
8. **Prism Stable 1.0 and ISO integration** — release the complete Prism experience and package it into a tested KikiOS ISO.

These milestones are goals, not delivery guarantees. Features will be marked complete after practical testing.

---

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

KikiMonitor uses Conky and starts automatically only in the X11/XFCE compatibility session (the autostart entry is limited to `OnlyShowIn=XFCE`). It is not started by the default Wayland session. The compact Midnight Indigo monitor displays:

- CPU usage bar
- RAM usage bar
- Root filesystem usage
- Uptime and default gateway interface

The widget refreshes every 2.5 seconds. It does not currently display network transfer rates, temperature, or GPU telemetry; those readings are intentionally not polled in the background.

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

The KikiOS project-authored build scripts, configuration, and related source code are released under the **GNU General Public License v3.0 only (GPL-3.0-only)**. See [LICENSE](LICENSE) for the complete license text.

KikiOS includes or builds upon third-party projects and packages. Those components remain under their respective licenses and copyrights; this repository's license does not replace them. KikiOS branding assets are project identity materials and should not be assumed to be third-party software. See [BRANDING.md](BRANDING.md) for the separate artwork and identity-use policy.

KikiOS plans to follow an **open-core** model: the base system and selected utilities remain open source, while future standalone products such as KikiOS SharkPlay and Prism components may use separate proprietary licenses. This plan does not change the license of existing files or grant proprietary status to anything that has not been separately licensed. See [OPEN_CORE.md](OPEN_CORE.md) for the planned boundaries and release requirements, and [docs/LICENSING.md](docs/LICENSING.md) for the third-party distribution checklist.

KikiOS is an independent project and is **not affiliated with or endorsed by the Debian project**. Debian and the Debian logo are trademarks of Software in the Public Interest, Inc.

---

<div align="center">
  <sub>Made for curious desktop users • KikiOS Project</sub>
</div>
