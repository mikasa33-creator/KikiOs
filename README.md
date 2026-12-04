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
- [Open-core licensing plan](OPEN_CORE.md)
- [Third-party licensing checklist](docs/LICENSING.md)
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

A lightweight desktop application with its own beginner-friendly GUI that manages Lutris in the background. The aim is to make Windows game setup feel simple and familiar.

Planned capabilities:

- **Game scanner** — select a game folder or scan a Windows `.exe` to identify a game.
- **Hardware detection** — check the GPU, graphics driver, Vulkan support, and relevant system capabilities.
- **Automatic game profiles** — select per-game Wine and graphics settings using compatibility profiles and detected hardware.
- **Dependency management** — identify and install required compatibility components from trusted sources, with user confirmation.
- **Lutris integration** — create and manage game entries and configurations without requiring users to navigate Lutris settings manually.
- **Separate game prefixes** — keep each game's Windows environment isolated.
- **Repair and diagnostics** — explain common launch problems and help restore a working configuration.
- **Advanced mode** — let experienced users inspect and adjust detailed settings when needed.

The application is planned to use a lightweight native Linux GUI and Lutris as its game-management backend. Scanning an executable alone cannot reliably reveal every game requirement, so automatic setup will combine executable detection, known game profiles, and hardware checks. Unknown games should receive a safe baseline configuration rather than guessed dependencies.

### Open Canvas desktop prototype

The first KikiOS Open Canvas prototype is now included in the XFCE session. It replaces the conventional always-visible desktop workflow with an information-first canvas:

- **Identity Marker** — KikiOS identity and Open Canvas mode in the upper-left.
- **Time Signal** — live date and time in the upper-right.
- **System Signal** — on-demand session readings for CPU, memory, thermal sensor, and network throughput.
- **Quick Access** — direct routes to Files, Terminal, Web, Gaming, and Settings.
- **Canvas Area** — a spacious, low-distraction workspace.
- **Command Hub** — contextual routes to display, appearance, keyboard, and power settings.

The prototype uses GTK4 on the existing XFCE/X11 session, applies Arc Dark and Papirus Dark defaults, and keeps the XFCE panel auto-hidden rather than adding a separate dock or background service. System readings refresh only while the canvas is open. This is an initial implementation and still requires live ISO testing across different screen sizes and hardware.

### KikiOS Prism Edition

**KikiOS Prism Edition** is the planned desktop experience and control ecosystem for KikiOS — not a Minecraft launcher. Its identity is built around the idea:

> **A different kind of Linux experience.**

Prism is intended to turn the standard XFCE foundation into a cohesive KikiOS environment, with a central **Kiki Control Center** and a consistent visual language. It should make common system tasks approachable for beginners while keeping advanced controls available.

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
- An original XFCE layout and workflow that remain lightweight and customizable.

#### Prism release path

Prism is a planned project and will be delivered in stages:

1. **Beta 1 — First Beta Test** — publish the first test build of KikiOS Prism Edition for initial hands-on evaluation. Focus on the core visual identity, the first available Kiki Control Center features, basic usability, and collecting tester feedback. This is an early testing milestone, not a stable release.
2. **Beta Validation** — review tester feedback and test usability, hardware reporting, settings behavior, and reliability across supported systems; fix the issues found before moving forward.
3. **Release Candidate (RC)** — stabilize the experience, resolve regressions, and prepare release documentation.
4. **Stable 1.0** — publish the first complete Prism desktop experience after validation and testing.

The Prism Edition and its Control Center are roadmap goals; they are not claimed to be present in the current ISO until implemented and verified.

### Original XFCE desktop experience

KikiOS will keep XFCE as its lightweight desktop foundation while developing an original visual identity and workflow. The goal is not to imitate Windows, macOS, or another Linux distribution, but to make a desktop that feels unmistakably like KikiOS.

Planned design direction:

- **Distinctive desktop layout** — develop an original panel, application launcher, workspace flow, and window arrangement.
- **KikiOS visual language** — establish consistent colors, typography, icon treatment, wallpaper, and UI details.
- **Purpose-built utilities** — integrate KikiFetch, KikiMonitor, SharkPlay, and other KikiOS tools into a coherent desktop experience.
- **Beginner-friendly navigation** — make common tasks easy to discover without hiding advanced XFCE controls.
- **Lightweight by design** — prefer native XFCE/GTK components and avoid heavyweight shell replacements or unnecessary background services.
- **User choice** — preserve access to standard XFCE settings and allow users to customize their desktop.

The final layout and artwork will be designed specifically for KikiOS rather than copying another operating system's interface.

### Development milestones

1. **Foundation** — complete and validate the first bootable KikiOS ISO.
2. **SharkPlay prototype** — build the GUI, executable/folder scanner, and hardware detection.
3. **Lutris automation** — add game registration, isolated prefixes, and per-game configuration.
4. **Compatibility profiles** — introduce a maintainable database of tested game settings.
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

The KikiOS project-authored build scripts, configuration, and related source code are released under the **GNU General Public License v3.0 only (GPL-3.0-only)**. See [LICENSE](LICENSE) for the complete license text.

KikiOS includes or builds upon third-party projects and packages. Those components remain under their respective licenses and copyrights; this repository's license does not replace them. KikiOS branding assets are project identity materials and should not be assumed to be third-party software. See [BRANDING.md](BRANDING.md) for the separate artwork and identity-use policy.

KikiOS plans to follow an **open-core** model: the base system and selected utilities remain open source, while future standalone products such as KikiOS SharkPlay and Prism components may use separate proprietary licenses. This plan does not change the license of existing files or grant proprietary status to anything that has not been separately licensed. See [OPEN_CORE.md](OPEN_CORE.md) for the planned boundaries and release requirements, and [docs/LICENSING.md](docs/LICENSING.md) for the third-party distribution checklist.

KikiOS is an independent project and is **not affiliated with or endorsed by the Debian project**. Debian and the Debian logo are trademarks of Software in the Public Interest, Inc.

---

<div align="center">
  <sub>Made for curious desktop users • KikiOS Project</sub>
</div>
