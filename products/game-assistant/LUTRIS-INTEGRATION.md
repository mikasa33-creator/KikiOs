# Lutris Integration Contract

**Applies to:** KikiOS Game Assistant  
**Architecture:** Proprietary application controlling independently installed tools  
**Status:** Required engineering boundary for all future Lutris integration

## 1. Purpose

Game Assistant must remain a separately licensed application. Lutris remains an independent GPL-3.0-or-later program. This contract defines the engineering boundary before any game registration, prefix management, or configuration-writing feature is implemented.

A process boundary is a useful design choice, not an automatic legal conclusion. Review the actual communication and data exchanged before release.

## 2. Allowed integration approach

- Detect Lutris availability and version by invoking its executable as a child process.
- Launch documented Lutris CLI commands as a separate process.
- Use documented and stable user-facing interfaces.
- Read or write configuration only where the format and behavior are documented or verified as supported for the target Lutris version.
- Exchange simple user-level values such as paths, identifiers, and exit statuses.
- Keep Lutris optional; Game Assistant must still open and provide non-Lutris features when Lutris is absent.

## 3. Prohibited implementation patterns

Do not:

- Import `lutris` or any Lutris internal Python package/module.
- Vendor, copy, translate, or adapt Lutris source code into Game Assistant.
- Link Lutris implementation code into the application.
- Bundle Lutris internal Python modules as Game Assistant dependencies.
- Depend on private classes, internal database models, or undocumented implementation details.
- Create a tightly coupled private protocol that mirrors Lutris internal data structures or control flow.
- silently overwrite Lutris configuration, game entries, prefixes, or user data.

## 4. Process execution requirements

All future Lutris process calls must go through one small adapter module (planned: `kiki_game_assistant/backends/lutris_cli.py`).

The adapter must:

- Use argument arrays with `subprocess.run` or `subprocess.Popen`; never build shell command strings from user input.
- Avoid `shell=True`.
- Apply finite timeouts to commands that are expected to finish.
- Capture and report exit status and useful diagnostic output.
- Never run commands with root privileges.
- Never install, remove, or update packages automatically.
- Validate executable paths and user-selected paths.
- Keep operations read-only by default.
- Require explicit user confirmation before any future operation that changes a game entry, prefix, or configuration.
- Make backups before supported configuration changes and provide a recovery path.
- Handle missing Lutris, unsupported versions, cancellation, and command failures without crashing the GUI.

The current MVP may continue checking `lutris --version` in its hardware diagnostics. New backend operations should move into the dedicated adapter.

## 5. Configuration-file policy

Before touching a Lutris configuration file:

1. Identify the exact file and format for the supported Lutris version.
2. Verify that the format is documented or explicitly supported by upstream.
3. Do not assume undocumented schema stability.
4. Preserve unknown fields and user-managed content.
5. Validate the proposed change before writing.
6. Create a recoverable backup.
7. Write atomically where practical.
8. Show the user what will change and request confirmation.
9. Re-read and verify the result.
10. Document compatibility by Lutris version.

If these requirements cannot be met, use the supported Lutris CLI or ask the user to perform the operation in Lutris itself.

## 6. Packaging and redistribution

Preferred initial distribution: Game Assistant does not bundle Lutris. The user installs Lutris separately using their operating system's package manager or another official distribution method.

If a KikiOS ISO or installer later includes Lutris:

- Treat Lutris as a separate third-party package.
- Preserve its copyright and license notices.
- Include or provide corresponding source and other materials required by the GPL for the exact way it is conveyed.
- Audit all package dependencies and notices in the actual image.
- Do not claim the Game Assistant proprietary license applies to Lutris.

## 7. Required tests before backend release

- [ ] Static boundary test rejects imports from Lutris internal modules.
- [ ] All new Lutris process calls are centralized in the adapter.
- [ ] No shell command construction from untrusted input.
- [ ] Missing Lutris is handled gracefully.
- [ ] Timeouts and non-zero exit statuses are handled.
- [ ] No silent configuration writes.
- [ ] User confirmation and backup/recovery are tested for every write operation.
- [ ] Supported Lutris versions and interfaces are documented.
- [ ] Third-party audit and release SBOM are updated.

## 8. Upstream references

- Lutris source and license: https://github.com/lutris/lutris
- GNU GPL FAQ: https://www.gnu.org/licenses/gpl-faq.html
- GNU GPL v3: https://www.gnu.org/licenses/gpl-3.0.html

This document is an engineering policy, not legal advice. Reassess the architecture if integration becomes more intimate than ordinary external process invocation.
