# Build notes

1. Build on Debian 13 (Trixie), amd64.
2. Install dependencies with `sudo ./scripts/install-build-deps.sh`.
3. Run `sudo ./build-kikios.sh`.
4. Locate the generated ISO in `output/` (the exact filename is determined by live-build).
5. Verify ISO metadata with `./scripts/test-iso.sh path/to/image.iso`.
6. Boot in a virtual machine before writing to USB or installing.

## Troubleshooting
- If a package is unavailable, check its name with `apt-cache policy PACKAGE` on Trixie and adjust the package list.
- If a build fails after changing distribution or architecture settings, run `sudo ./auto/clean` and rebuild.
- Keep build logs (`build.log`) when reporting errors.
- Do not test an unverified ISO on your main computer first.

## Current scope
This starter focuses on an amd64 live image. A polished first release still needs:
- Original KikiOS wallpaper and logo assets.
- A tested LightDM greeter theme.
- Calamares branding and partitioning defaults.
- Installer end-to-end testing on UEFI and BIOS.
- Hardware testing on representative older and newer PCs.
- Release checksums and versioned release notes.
