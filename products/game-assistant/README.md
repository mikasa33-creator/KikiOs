# KikiOS Game Assistant

A lightweight GTK4 desktop assistant for setting up Windows games on KikiOS.

## MVP scope
- Select a Windows executable or game folder and scan for .exe files.
- Show executable candidates without claiming filenames prove game identity.
- Report CPU, memory, GPU, graphics driver, Vulkan, Wine, and Lutris availability.
- Keep scanning local and read-only. Lutris library listing and Wine prefix discovery are also read-only; the MVP does not install packages, download components, create prefixes, or change Lutris/Wine settings.

## Included in KikiOS

The KikiOS ISO build stages this component into `/opt/kikios-game-assistant`, installs a launcher at `/usr/local/bin/kiki-game-assistant`, and adds an XFCE application-menu entry. The ISO package list includes the GTK4 introspection runtime required by the app. The source is copied from this directory during `build-kikios.sh`; the temporary staging directory is cleaned when the build script exits.

This integration does not install Lutris Python modules into the app or change the separate licensing boundary.

## Development
On Debian 13, install python3, python3-gi, gir1.2-gtk-4.0, pciutils, mesa-utils, and vulkan-tools.
Run from this directory with: PYTHONPATH=src python3 -m kiki_game_assistant

## Safety and design
- No root privileges, automatic downloads, or package installation.
- Folder scans do not follow symbolic links and are capped.
- An .exe candidate is not proof of game identity; compatibility requires later profile data.
- Lutris integration is isolated in a subprocess adapter; the GUI does not import Lutris implementation modules.
- Wine prefix discovery checks common locations without modifying prefix contents.


## Maintainer documentation

- [Development and test workflow](DEVELOPMENT.md)
- [Lutris integration contract](LUTRIS-INTEGRATION.md)
- [Third-party license audit](THIRD-PARTY-LICENSES.md)

Before adding Lutris automation, follow the integration contract and run the unit and static license-boundary tests. GitHub Actions runs these checks for this component.

## Licensing
This is a separate proprietary product prototype, not part of the GPL-3.0-only KikiOS core. See LICENSE for evaluation terms.