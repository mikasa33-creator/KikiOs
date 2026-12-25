# Changelog

All notable changes to KikiOS are documented here.

This changelog tracks project changes by release and development milestone. Features marked as pending validation have been added to the build configuration but have not yet been confirmed in a completed ISO test.

## [Unreleased]

### Improved
- Replace the LightDM login handoff with greetd + tuigreet and enable the greetd service in the live image.
- Remove the Xorg/XFCE desktop packages and X11 session entry; keep XWayland only for legacy application compatibility.
- Document the Wayland-only login flow and add ISO checks for the greetd payload, systemd enablement, and absence of the old Xorg/LightDM stack.
- Restrict tag-triggered releases to `vX.Y.Z-beta.N` and make manual prerelease publishing opt-in by default.
- Extended ISO validation to inspect the live SquashFS filesystem and require the KikiOS wallpaper, logo, greetd login configuration, Labwc/Waybar desktop assets, Plymouth theme, Calamares launcher/configuration, and staged SharkPlay entry points.
- Updated project documentation to remove the retired Open Canvas prototype description and align KikiMonitor and SharkPlay details with the current source and license terms.

### Added
- Added a reproducible package inventory for candidate ISO files, including package versions, source package names, and preserved Debian copyright notices.
- Added CI coverage for package inventory parsing and ISO volume identity generation.

### Changed
- ISO volume IDs now retain a build-specific suffix and a short identity hash within the 32-character limit.
- GitHub Release creation and SourceForge mirroring are disabled by default; the workflow only permits opt-in beta prereleases, never stable releases.

### Fixed
- Removed stale SharkPlay files from reused build workspaces whenever the current license does not permit redistribution.

### Fixed
- Explicitly enabled both Syslinux (BIOS) and GRUB EFI bootloaders for amd64 hybrid ISO builds.
- Added ISO validation that fails the build if either the BIOS or UEFI El Torito boot entry is missing.

### Added
- Added a custom KikiOS Plymouth boot splash with a dark background, cyan shark-fin artwork on both sides, and a swimming-style animation.
- Added an original KikiOS shark wallpaper for the XFCE desktop.
- Added Brave Browser installation through the official Brave APT repository.
- Set Brave as the default browser for new user profiles.
- Added KikiOS wallpaper and browser defaults to the XFCE user configuration.

### Changed
- Replaced Firefox ESR in the desktop package selection with Brave Browser.
- Updated the boot configuration to enable the quiet splash screen.

### Validation
- The Plymouth splash, Brave installation, and wallpaper configuration have been committed to the repository.
- These additions still require a successful ISO build and boot test before they can be considered fully verified.

## [0.1.0-beta.1] - 2026-12-03

### Added
- Published the first public KikiOS beta test release.
- Provided a Debian 13 (Trixie)-based live desktop with XFCE.
- Included the initial KikiOS desktop configuration and project utilities.

### Notes
- This is an early beta release intended for testing and feedback, not a stable release.
