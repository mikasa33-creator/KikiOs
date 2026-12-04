# KikiOS third-party licensing and distribution checklist

This register describes the current project boundaries. It is not a substitute for the copyright and license notices shipped by upstream projects.

## First-party components

| Component | Current terms | Distribution rule |
| --- | --- | --- |
| KikiOS Core, build scripts, and system configuration | GPL-3.0-only | Preserve GPL notices and provide corresponding source when distributing covered binaries. |
| KikiOS original wallpapers and decorative artwork | CC BY 4.0, subject to per-file notices | Attribution is required; third-party artwork is excluded from this grant. |
| KikiOS name and official logo | Project identity policy in `BRANDING.md` | Not granted under GPL or CC BY 4.0; do not imply endorsement of derivatives. |
| SharkPlay application and first-party profiles | Proprietary License with official KikiOS ISO redistribution permission | May be bundled only in official KikiOS ISO images distributed by the project and its authorized mirrors. No standalone redistribution or modified-copy redistribution is granted. |
| Prism and future standalone products | Not yet released/licensed | Do not describe planned components as already proprietary or released. |

## Third-party software included in the ISO

KikiOS uses Debian packages and upstream tools such as XFCE, Calamares, Wine, Lutris, GameMode, MangoHud, Mesa, Fastfetch, Conky, and related libraries. Their licenses remain independent of the KikiOS GPL license.

Every successful local or Actions ISO build now runs `scripts/generate-iso-package-inventory.sh` against the exact output ISO and writes `output/licensing-report/`. To regenerate it manually, run the same script with the ISO path and a destination directory.

Before any public release:

1. Review the generated inventory for the exact candidate ISO. It records installed package names, versions, source package names, architectures, whether the package copyright file exists, and the license declarations found in its `License:` fields.
2. Preserve the generated `packages.tsv`, `copyright-notices.tar.gz`, and `INVENTORY-README.txt` alongside the ISO checksum and build metadata.
3. Treat the inventory as evidence, **not** as an automated license verdict: read each Debian copyright file and identify the applicable license and obligations.
4. Review redistribution conditions for non-free firmware, codecs, fonts, icon themes, and other non-software assets separately.
5. Confirm package-specific source-offer or attribution obligations and document the source corresponding to the exact candidate build.
6. Check every bundled application, library, plugin, font, icon, wallpaper, and logo; do not infer a license from its file extension or repository location.
7. Record exceptions and remove any asset whose redistribution terms cannot be established.

## SharkPlay ISO packaging permission

SharkPlay remains proprietary. Its component license now expressly permits the KikiOS Project and authorized mirrors to distribute the unmodified component only as part of official KikiOS ISO images. The recipient may install and run the bundled component for personal use; the license does not grant standalone redistribution, resale, sublicensing, or redistribution of modified copies.

The exact line `KIKIOS-ISO-REDISTRIBUTION: ALLOWED` in the component license is a build-gate attestation that must remain consistent with the actual license text. It does not grant permission by itself and does not override third-party dependency or asset licenses. Do not bundle external game files, runner downloads, or proprietary assets unless their owners' terms independently allow it.

## Candidate-build evidence

For each candidate ISO, keep the generated inventory and notice archive even during internal testing. A missing per-package copyright path is a manual review item; it is not proof that the package is unlicensed. The generator does not inspect every non-package asset and does not assign SPDX identifiers.

## Release evidence

For each ISO release, retain:

- ISO SHA-256 checksum and exact build identifier.
- Debian package inventory and corresponding copyright/NOTICE material.
- Version of this licensing register used for the release.
- A record of proprietary components intentionally included and the license permission covering their redistribution.

This document is an engineering compliance checklist, not legal advice. Obtain qualified legal review before commercial distribution or when combining proprietary components with copyleft libraries.
