# KikiOS SharkPlay

A lightweight GTK4 gaming companion for KikiOS, branded around the Tiger Shark Cyan identity.

## MVP scope
- Select a Windows executable or game folder and scan for .exe files.
- Browse a bundled, offline JSON compatibility catalog.
- Keep verified Winetricks verbs separate from unverified candidates.
- Report CPU, memory, GPU, graphics driver, Vulkan, Wine, and Lutris availability.
- Keep scanning and profile browsing local and read-only. This MVP does not install packages, download components, or change Lutris/Wine settings.

## Game compatibility catalog
The starter catalog is stored at `data/game-profiles/profiles.json`. It includes 10 initial game entries:
- Bayonetta
- The Elder Scrolls V: Skyrim (2011)
- The Elder Scrolls V: Skyrim Special Edition
- Grand Theft Auto IV
- Grand Theft Auto V (Legacy)
- Fallout 3
- Fallout: New Vegas
- The Witcher 3: Wild Hunt
- Portal 2
- Left 4 Dead 2

**Important:** these are catalog entries, not claims that every game has been tested. No game-specific Winetricks verb is marked verified in this starter database. Bayonetta lists `wmp11` and `quartz` only as user-reported candidates that still require independent validation. SharkPlay must never auto-install candidate verbs.

Each profile records runner support, Winetricks verification status, graphics guidance, confidence, notes, and sources. Add a verb to `verified` only after testing it against a documented game build, runner/version, prefix architecture, and environment. Record evidence in `sources` and `tested_environment`.

## Development
On Debian 13, install python3, python3-gi, gir1.2-gtk-4.0, pciutils, mesa-utils, and vulkan-tools.
Run from this directory with: `PYTHONPATH=src python3 -m kiki_game_assistant`

## Safety and design
- No root privileges, automatic downloads, package installation, or prefix modifications.
- Folder scans do not follow symbolic links and are capped.
- An .exe candidate is not proof of game identity; profiles must be selected or matched explicitly.
- The profile manager uses exact normalized names, IDs, and aliases; it does not guess fuzzy game matches.
- Verified verbs and unverified candidates are displayed separately.

## Licensing
This is a separate proprietary product prototype, not part of the GPL-3.0-only KikiOS core. See LICENSE for evaluation terms.
