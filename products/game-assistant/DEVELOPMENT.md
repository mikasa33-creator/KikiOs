# Game Assistant Development Notes

## License boundary

Before implementing integrations, read:

- [Third-party software audit](THIRD-PARTY-LICENSES.md)
- [Lutris integration contract](LUTRIS-INTEGRATION.md)
- [Component evaluation license](LICENSE)

Game Assistant is a separately licensed prototype. The KikiOS Core and third-party components retain their own licenses.

## Run the current MVP

From this directory on Debian 13:

```bash
PYTHONPATH=src python3 -m kiki_game_assistant
```

Install the system packages documented in [README.md](README.md). The current application scans selected paths, reads the installed Lutris game list through its CLI, and looks for Wine prefixes in common locations. Lutris library and prefix views are read-only; they do not install games, create prefixes, or edit configuration.

## Run tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 -m compileall -q src tests
```

GitHub Actions also runs compilation and unit tests for changes under this component. Tests use temporary directories and mocked subprocess calls; they do not replace testing on the target Debian/KikiOS image with real Lutris, Wine, GPU drivers, and Vulkan hardware.

The static boundary tests reject imports from Lutris implementation modules and a vendored Lutris Python package. They do not prove legal compliance or inspect binary dependencies in a release image.

## Lutris adapter

All Lutris subprocess calls are centralized in `src/kiki_game_assistant/backends/lutris_cli.py`. The adapter uses argument arrays, finite timeouts, captures diagnostics, and does not use a shell or elevated privileges. It currently exposes version detection and a read-only installed-game listing using documented CLI options.

## Wine prefix discovery

`src/kiki_game_assistant/backends/wine_prefixes.py` checks a bounded set of conventional locations and recognizes prefixes by their registry files. It does not recurse deeply, create prefixes, or modify their contents.

## Future write operations

Keep operations read-only until the UI has explicit confirmation, backup, validation, and recovery behavior for each supported operation. Follow [LUTRIS-INTEGRATION.md](LUTRIS-INTEGRATION.md) before adding game registration, install, removal, or prefix modification.
