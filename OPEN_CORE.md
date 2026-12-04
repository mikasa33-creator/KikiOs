# KikiOS Open-Core Development and Licensing Plan

KikiOS intends to use an **open-core** development model: the operating-system foundation and selected community utilities remain open source, while selected first-party desktop experiences and advanced tools may be distributed as separate proprietary products.

This document describes the intended direction. It does not retroactively change the license of existing files, and it does not mean that planned proprietary components have already been implemented or released.

## 1. Licensing model

| Project area | Intended licensing |
| --- | --- |
| KikiOS base, build scripts, system configuration | GPL-3.0-only |
| KikiFetch and KikiMonitor | Keep under their existing file-level license; do not assume a license change |
| KikiOS SharkPlay (future standalone application) | Proprietary, under a separate EULA |
| SharkPlay compatibility profiles/database (first-party content) | Proprietary terms, with third-party data and attribution handled separately |
| SharkPlay advanced automation or recommendation engine | Proprietary, if implemented as a separately licensed component |
| KikiOS Prism desktop experience and Kiki Control Center (future components) | May be proprietary, under separate component-specific terms |
| Original decorative artwork and wallpapers | CC BY 4.0 as described in [BRANDING.md](BRANDING.md) |
| KikiOS name and official logo | Governed by [BRANDING.md](BRANDING.md), not by software licenses |

The table is a project plan, not a blanket license grant. Each released component must include a clear license or EULA notice in its own directory and distribution package.

## 2. Keep proprietary components technically separate

To preserve the open-source licensing of KikiOS Core:

- Keep GPL-licensed core code and proprietary application code in clearly separated directories and packages.
- Prefer documented process boundaries and standard interfaces (for example, command-line invocation, D-Bus, or documented local APIs) when a proprietary app controls open-source tools.
- Do not copy GPL code into a proprietary component.
- Review dependencies, plugins, linked libraries, generated code, and bundled assets before distribution. A separate process is not an automatic guarantee that every combination is legally independent.
- Keep notices and source-offer obligations for GPL components intact when distributing them.

For SharkPlay, the intended design is a proprietary user interface and first-party orchestration layer that invokes compatible tools such as Lutris and Wine through their supported interfaces. Those upstream tools remain under their own licenses.

## 3. Proprietary component release requirements

Before publishing a proprietary component:

1. Add a component-specific `LICENSE` or `EULA.md` stating who owns the component and what users may do.
2. Add copyright and third-party notices.
3. Audit every dependency and bundled asset, including its license and redistribution conditions.
4. Keep proprietary source and build artifacts out of GPL-covered directories unless their licensing has been reviewed.
5. Clearly label the component as proprietary in its documentation and release package.
6. Do not describe third-party software, game assets, or compatibility information as KikiOS-owned.

A proprietary license should define permissions for installation, use, copying, modification, redistribution, updates, and any paid features. Do not use a generic EULA without reviewing it for the actual distribution model.

## 4. What this plan does not do

- It does not make existing GPL-licensed code proprietary.
- It does not override GPL rights already granted for published versions.
- It does not change the licenses of Debian, XFCE, Lutris, Wine, or any other third-party project.
- It does not grant exclusive ownership of game titles, game files, trademarks, or third-party compatibility tools.
- It does not establish a registered trademark for KikiOS.

## 5. Current SharkPlay redistribution restriction

The current `products/game-assistant/LICENSE` is a **Proprietary Evaluation License**. It permits local personal evaluation and testing, but expressly prohibits redistribution of the application or modified copies without prior written permission. Therefore:

- Do not bundle SharkPlay source or binaries into public KikiOS ISO images, GitHub Releases, or mirrors under the current license.
- The standard ISO build skips SharkPlay unless its component license is deliberately replaced with terms that explicitly permit the intended ISO redistribution.
- The staging script requires the exact marker `KIKIOS-ISO-REDISTRIBUTION: ALLOWED` in the component license. Adding that marker is a maintainer attestation and must only happen after the license text actually grants the required redistribution rights.
- This marker does not override third-party licenses or authorize bundling external game files, runner downloads, or proprietary assets.
- Keep SharkPlay available as a separate evaluation product until its redistribution and commercial EULA terms are reviewed.

The restriction is intentional: a public ISO build must not silently distribute a component whose own license forbids redistribution.

## 6. Legal review

This is a project-planning document, not legal advice. Before distributing a proprietary component that interacts with or bundles GPL software, review the actual architecture and dependencies with a qualified software-licensing professional.
