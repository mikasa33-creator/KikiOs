# KikiOS Game Assistant

A lightweight GTK4 desktop assistant for setting up Windows games on KikiOS.

## MVP scope
- Select a Windows executable or game folder and scan for .exe files.
- Show executable candidates without claiming filenames prove game identity.
- Report CPU, memory, GPU, graphics driver, Vulkan, Wine, and Lutris availability.
- Keep scanning local and read-only. This MVP does not install packages, download components, or change Lutris/Wine settings.

## Development
On Debian 13, install python3, python3-gi, gir1.2-gtk-4.0, pciutils, mesa-utils, and vulkan-tools.
Run from this directory with: PYTHONPATH=src python3 -m kiki_game_assistant

## Safety and design
- No root privileges, automatic downloads, or package installation.
- Folder scans do not follow symbolic links and are capped.
- An .exe candidate is not proof of game identity; compatibility requires later profile data.


## Maintainer documentation

- [Development and test workflow](DEVELOPMENT.md)
- [Lutris integration contract](LUTRIS-INTEGRATION.md)
- [Third-party license audit](THIRD-PARTY-LICENSES.md)

Before adding Lutris automation, follow the integration contract and run the static license-boundary tests.

## Licensing
This is a separate proprietary product prototype, not part of the GPL-3.0-only KikiOS core. See LICENSE for evaluation terms.