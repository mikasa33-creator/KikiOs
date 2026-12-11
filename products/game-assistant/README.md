# KikiOS SharkPlay

A proprietary GTK4 gaming companion for KikiOS, branded around the Tiger Shark Cyan identity.

## Current automation foundation
- Discover Windows executable candidates with bounded, read-only scans.
- Let the user explicitly choose a game profile; executable names are never treated as proof of identity.
- Build a deterministic compatibility plan from the selected profile and read-only hardware/tool detection.
- Launch a user-selected Windows executable through Wine using a dedicated per-game prefix under the user's data directory.
- Optionally request GameMode for that launch when `gamemoderun` is installed.
- Keep MangoHud optional and off by default.
- Never install packages, download runners, install Winetricks verbs, force DXVK/VKD3D, edit system settings, or alter existing Wine prefixes.

## Compatibility catalog
The starter catalog is stored at `data/game-profiles/profiles.json`. It contains 10 initial entries:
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

These entries are not claims that the games have been tested. The catalog currently has no game-specific Winetricks verbs marked verified. Bayonetta lists `wmp11` and `quartz` only as user-reported candidates; SharkPlay never installs candidate verbs. Add a verified verb only after documenting the exact game build, runner/version, prefix architecture, and tested environment, with evidence in `sources` and `tested_environment`.

## Automation boundaries
- All SharkPlay first-party application code, automation logic, and first-party profile data stay inside this proprietary product directory.
- SharkPlay calls external tools as separate processes through their documented command interfaces; it does not copy or embed their source code.
- Wine launch is an explicit user action. It creates or reuses only the matching SharkPlay prefix under `$XDG_DATA_HOME/kikios/sharkplay/prefixes/` (or `~/.local/share` when unset).
- No root privileges, package installation, network downloads, system-wide tuning, CPU/GPU overclocking, or automatic changes to Lutris configuration.
- GameMode is requested with its supported `gamemoderun` wrapper when available. It is not required; the game can launch without it.
- Vulkan detection is informational. Vulkan availability alone is not proof that a game should use DXVK or VKD3D.
- MangoHud is detected but not enabled automatically.
- Game identity must be selected explicitly until reliable metadata-based identification exists.
- Folder scans are bounded and do not follow symbolic links. Symbolic-link executable files are rejected.
- A game executable is user-selected input; SharkPlay invokes it without a shell and without elevated privileges.

## Development
On Debian 13, install the GTK4/Python runtime dependencies described in the KikiOS package list.
Run from this directory with: `PYTHONPATH=src python3 -m kiki_game_assistant`

Run tests with:
```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Licensing
SharkPlay is a separate proprietary product, not part of the GPL-3.0-only KikiOS core. The current `LICENSE` explicitly permits the unmodified SharkPlay component to be packaged and distributed only as part of official KikiOS ISO images and authorized project mirrors. Recipients may install and run the bundled component for personal use and evaluation; the license does not permit separate redistribution, modified copies, sublicensing, or resale. The staging script checks the `KIKIOS-ISO-REDISTRIBUTION: ALLOWED` marker before copying the product into the ISO. Keep SharkPlay's first-party code and profiles in this directory; do not relicense it as GPL or copy GPL-covered code into it. Third-party tools and libraries retain their own licenses. See the repository's `OPEN_CORE.md` and this directory's `LICENSE`.
