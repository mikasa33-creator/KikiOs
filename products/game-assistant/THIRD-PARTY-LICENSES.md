# Third-Party Software and License Audit

**Component:** KikiOS Game Assistant  
**Audit snapshot:** 2026-12-03  
**Scope:** `products/game-assistant` at the `game-assistant/mvp-foundation` branch  
**Status:** Preliminary development audit — not a legal opinion and not release clearance.

This file records third-party software that the current source tree uses or detects, explains the intended process boundary for external tools, and lists checks required before distributing a build.

## 1. What was inspected

The audit inspected the Game Assistant README, `pyproject.toml`, desktop entry, and current Python modules.

Observed facts:

- The application is Python and uses `gi.repository.Gtk` and `gi.repository.Gio` through PyGObject.
- The UI uses GTK 4.
- The application currently imports no Lutris, Wine, GTK, or other third-party Python modules directly, except the GTK/Gio bindings provided by PyGObject.
- The MVP is read-only. It scans selected files/folders and checks whether system tools are present.
- Hardware checks invoke external commands using Python's `subprocess`; current checks include `lspci`, `glxinfo`, `vulkaninfo`, `wine --version`, and `lutris --version`.
- The current `pyproject.toml` declares no Python package dependencies. GTK/PyGObject and diagnostic utilities are documented as operating-system packages.
- The current MVP does not bundle Lutris, Wine, DXVK, VKD3D, game files, or third-party Python source.

This is a source-tree review, not a scan of a built installer, ISO, container, or every transitive operating-system package.

## 2. Current dependency inventory

| Component | How it is used | Upstream license / notes | Current distribution status |
| --- | --- | --- | --- |
| Python 3 | Runtime and Python standard library | Python Software Foundation License; standard-library modules are not separately vendored by this project | System runtime; not bundled by this Python source package |
| PyGObject (`python3-gi`) | Python bindings used to access GTK/Gio | LGPL-2.1-or-later in upstream PyGObject; verify the exact installed package's copyright file | System package; not vendored |
| GTK 4 (`gir1.2-gtk-4.0`) | GUI toolkit | LGPL-2.1-or-later; verify the exact Debian package metadata/notices | System package; not vendored |
| GLib / GIO | Core facilities and Gio APIs used through PyGObject | LGPL-2.1-or-later; verify exact package metadata/notices | GTK/GNOME system dependency; not vendored |
| pciutils (`lspci`) | Optional GPU identification command | Upstream package is GPL-2.0-or-later; check the exact package and included utilities | Optional system utility; not bundled |
| mesa-utils (`glxinfo`) | Optional OpenGL information command | Mesa project components use multiple licenses; inspect the exact binary/package copyright notices | Optional system utility; not bundled |
| vulkan-tools (`vulkaninfo`) | Optional Vulkan information command | Vulkan Tools uses Apache-2.0; inspect the exact package notices and bundled components | Optional system utility; not bundled |
| Wine | Detected by running `wine --version` | Wine has its own licensing notices; do not assume every file/component has one uniform license | Optional external system software; not bundled |
| Lutris | Detected by running `lutris --version` | GPL-3.0-or-later in the upstream project; retain its own license and notices if redistributed | Optional external system software; not bundled |

**Important:** package versions and package-level copyright metadata depend on the target Debian release and enabled repositories. Before shipping, record the exact package versions and inspect their installed `/usr/share/doc/<package>/copyright` files (or equivalent upstream notices). The table is a starting inventory, not a substitute for that release-specific check.

## 3. Lutris integration boundary

The intended architecture is a proprietary Game Assistant application controlling separately installed tools. The current MVP only checks Lutris availability/version; it does not yet create Lutris entries or edit Lutris configuration.

For future integration, keep these rules:

1. Launch Lutris as a separate process through its documented command-line interface or another documented external interface.
2. Do not import Lutris Python modules, copy its source, link its code into this application, or package its internal modules as part of Game Assistant.
3. Prefer simple command-line arguments and documented, stable file formats. Do not exchange complex private/internal data structures or create intimate in-process control flows.
4. Treat configuration-file access as an integration contract: use documented formats, preserve user data, and avoid relying on undocumented internal implementation details.
5. If Lutris is ever bundled or redistributed with KikiOS, include the exact Lutris license text, copyright notices, corresponding source/source-offer information as applicable, and all other GPL compliance materials required for that distribution.
6. Re-audit any plugin, embedded runtime, shared library, Python module, or code copied from Lutris before adding it.

A separate process and CLI are useful indicators of separate programs, but they are not an automatic legal safe harbour. The GNU GPL FAQ says the assessment depends on both the communication mechanism and the nature/semantics of the information exchanged; sufficiently intimate communication can affect the analysis.

## 4. Proprietary application boundary

The Game Assistant source is marked proprietary by its component-specific `LICENSE` and `pyproject.toml`. This audit does not change that license and does not change the GPL-3.0-only license of the KikiOS core.

Keep the following separate:

- Game Assistant's own source, UI, and first-party orchestration code.
- The KikiOS Core, which remains under its own GPL-3.0-only terms.
- External programs such as Lutris and Wine, which retain their own licenses.
- Operating-system libraries and utilities installed from Debian repositories.

Do not describe the whole operating-system image as proprietary merely because it contains a proprietary component. Likewise, do not apply the Game Assistant EULA to third-party software.

## 5. Release checklist

Do not mark a public or commercial build as license-cleared until all applicable items are complete:

- [ ] Generate a complete software bill of materials (SBOM) from the actual release artifact, including transitive and system dependencies.
- [ ] Record exact versions, origins, and licenses for all bundled packages and assets.
- [ ] Review Debian package copyright files and upstream license texts for the exact release versions.
- [ ] Confirm that no Lutris source, Python modules, plugins, or other GPL-covered code has been copied or imported into Game Assistant.
- [ ] Review the actual Lutris communication protocol and configuration access after backend features are implemented.
- [ ] If Lutris, Wine, or any other third-party package is redistributed, complete its applicable source, notice, and license obligations.
- [ ] Include a final third-party notices bundle in the installer/ISO if required by the packages actually shipped.
- [ ] Re-run the audit whenever dependencies, packaging, backend integration, or distribution contents change.
- [ ] Obtain qualified software-license review before commercial distribution if the architecture or bundled components raise uncertainty.

## 6. Engineering guardrails added

The branch now includes:

- `LUTRIS-INTEGRATION.md`: required process-boundary, subprocess, configuration-safety, and packaging rules.
- `tests/test_license_boundary.py`: standard-library static checks that reject imports from Lutris implementation modules and a vendored Lutris Python package.
- `DEVELOPMENT.md`: instructions for running the application and boundary tests.

Run the guardrail tests from the Game Assistant directory:

```bash
python3 -m unittest discover -s tests -v
```

These tests are narrow static checks. They do not inspect binary linkage, package contents, runtime communication semantics, or a built KikiOS ISO, and they do not establish legal compliance.

## 7. References

- GNU GPL FAQ — separate programs, process communication, plugins, and mere aggregation: https://www.gnu.org/licenses/gpl-faq.html
- GNU GPL v3 text: https://www.gnu.org/licenses/gpl-3.0.html
- PyGObject project: https://gitlab.gnome.org/GNOME/pygobject
- GTK project: https://www.gtk.org/
- Lutris source repository and license: https://github.com/lutris/lutris
- Wine project: https://www.winehq.org/

---

This document is maintained as a practical engineering inventory. It is not legal advice, does not guarantee that a particular distribution is compliant, and must be updated against the exact release artifact.
